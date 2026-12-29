param(
  [ValidateSet('all', 'core')]
  [string]$Bundle = 'all',

  [string[]]$Target = @('auto'),

  [ValidateSet('copy', 'symlink')]
  [string]$Mode = 'copy',

  [switch]$CleanLegacy,
  [switch]$DryRun
)

$ErrorActionPreference = 'Stop'

$RootDir = Split-Path -Parent $PSScriptRoot
$SkillsDir = Join-Path $RootDir 'skills'

$CoreSkills = @(
  'writing-core',
  'setup-inkbench',
  'ask-inkbench',
  'writing-materials',
  'writing-structure',
  'writing-professional',
  'writing-editorial',
  'writing-product',
  'writing-review'
)

function Resolve-TargetDir([string]$Name) {
  switch ($Name) {
    'claude'      { return Join-Path $env:USERPROFILE '.claude\skills' }
    'codex'       { return Join-Path $env:USERPROFILE '.codex\skills' }
    'cursor'      { return Join-Path $env:USERPROFILE '.cursor\skills' }
    'agents'      { return Join-Path $env:USERPROFILE '.agents\skills' }
    'antigravity' { return Join-Path $env:USERPROFILE '.gemini\config\skills' }
    'openclaw'    { return Join-Path $env:USERPROFILE '.openclaw\skills' }
    default       { throw "Unsupported target client: $Name" }
  }
}

function Remove-PathSafely([string]$Path, [switch]$SymlinkOnly) {
  $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
  if ($null -eq $item) { return $false }

  $isReparse = (($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0)
  if ($SymlinkOnly -and -not $isReparse) { return $false }

  if ($isReparse) {
    if ($item.PSIsContainer) {
      [System.IO.Directory]::Delete($Path)
    } else {
      [System.IO.File]::Delete($Path)
    }
  } else {
    Remove-Item -LiteralPath $Path -Recurse -Force
  }
  return $true
}

function Test-InkBenchSkillDir([string]$Path) {
  $skillMd = Join-Path $Path 'SKILL.md'
  if (-not (Test-Path -LiteralPath $skillMd)) { return $false }
  $content = Get-Content -LiteralPath $skillMd -Raw -ErrorAction SilentlyContinue
  # Only trust the YAML frontmatter, never the body text.
  $fm = ''
  if ($content -match '(?s)^---\r?\n(.*?)\r?\n---') { $fm = $Matches[1] }
  $name = ''
  if ($fm -match '(?m)^name:\s*["'']?([^"''\r\n]+)') { $name = $Matches[1].Trim() }
  if ($name -ne (Split-Path -Leaf $Path)) { return $false }
  return ($fm -match '(?m)^\s*package:\s*inkbench\s*$')
}

function Backup-ForeignPath([string]$Path) {
  $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
  if ($null -eq $item) { return }
  $isReparse = (($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0)
  if ($isReparse) {
    $target = $item.Target
    if ($target -is [array]) { $target = $target[0] }
    if ($target -and (Test-Path -LiteralPath $target -PathType Container)) {
      if ((Test-InkBenchSkillDir $target) -or ($target.StartsWith($SkillsDir))) { return }
    }
  } elseif ($item.PSIsContainer -and (Test-InkBenchSkillDir $Path)) {
    return
  }
  $backup = "$Path.bak.$(Get-Date -Format 'yyyyMMddHHmmssfff')"
  Move-Item -LiteralPath $Path -Destination $backup -Force
  Write-Warning "Existing non-InkBench path backed up to: $backup"
}

# Normalize comma-separated or array -Target inputs
$NormalizedTargets = @(
  $Target |
    ForEach-Object { $_ -split ',' } |
    ForEach-Object { $_.Trim() } |
    Where-Object { $_ -ne '' }
)

if ($NormalizedTargets.Count -eq 0) {
  throw 'Target list is empty.'
}

$ResolvedTargets = @()
if ($NormalizedTargets -contains 'all') {
  $ResolvedTargets = @('claude', 'codex', 'cursor', 'agents', 'antigravity', 'openclaw')
} elseif ($NormalizedTargets -contains 'auto') {
  if (Test-Path (Join-Path $env:USERPROFILE '.claude'))        { $ResolvedTargets += 'claude' }
  if (Test-Path (Join-Path $env:USERPROFILE '.codex'))         { $ResolvedTargets += 'codex' }
  if (Test-Path (Join-Path $env:USERPROFILE '.cursor'))        { $ResolvedTargets += 'cursor' }
  if (Test-Path (Join-Path $env:USERPROFILE '.agents'))        { $ResolvedTargets += 'agents' }
  if (Test-Path (Join-Path $env:USERPROFILE '.gemini\config')) { $ResolvedTargets += 'antigravity' }
  if (Test-Path (Join-Path $env:USERPROFILE '.openclaw'))      { $ResolvedTargets += 'openclaw' }
  if ($ResolvedTargets.Count -eq 0) { $ResolvedTargets = @('claude', 'codex') }
} else {
  $ResolvedTargets = $NormalizedTargets
}

# Pre-validate all targets before mutating disk
$TargetMap = @()
foreach ($t in $ResolvedTargets) {
  $TargetMap += [PSCustomObject]@{ Name = $t; Dir = (Resolve-TargetDir $t) }
}

if ($Bundle -eq 'core') {
  $SelectedSkills = $CoreSkills
} else {
  $SelectedSkills = Get-ChildItem -Directory $SkillsDir |
    Where-Object { Test-Path (Join-Path $_.FullName 'SKILL.md') } |
    ForEach-Object { $_.Name } |
    Sort-Object
}

# Pre-validate every source skill before mutating disk (avoid partial installs).
foreach ($skill in $SelectedSkills) {
  if (-not (Test-Path -LiteralPath (Join-Path $SkillsDir (Join-Path $skill 'SKILL.md')))) {
    throw "Missing source skill: $skill"
  }
}

Write-Host "InkBench install plan: Bundle=$Bundle ($($SelectedSkills.Count) skills), Mode=$Mode, Targets=$($ResolvedTargets -join ',')"

foreach ($entry in $TargetMap) {
  $DestRoot = $entry.Dir
  Write-Host "-> Target [$($entry.Name)]: $DestRoot"
  if (-not $DryRun) {
    New-Item -ItemType Directory -Force -Path $DestRoot | Out-Null
    $marker = [ordered]@{
      package = 'inkbench'; bundle = $Bundle; mode = $Mode; source = $SkillsDir
      installed_at = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    } | ConvertTo-Json -Compress
    Set-Content -LiteralPath (Join-Path $DestRoot '.inkbench-install.json') -Value $marker -Encoding UTF8
  }

  if ($CleanLegacy) {
    foreach ($legacy in @('ask-cool-writing', 'pyramid-doc')) {
      $LegacyPath = Join-Path $DestRoot $legacy
      $legacyItem = Get-Item -LiteralPath $LegacyPath -Force -ErrorAction SilentlyContinue
      $isReparse = ($null -ne $legacyItem) -and (($legacyItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0)
      if ($isReparse) {
        if ($DryRun) {
          Write-Host "  [dry-run] Remove legacy symlink $LegacyPath"
        } else {
          Remove-PathSafely -Path $LegacyPath -SymlinkOnly | Out-Null
          Write-Host "  [clean] Removed legacy symlink $LegacyPath"
        }
      }
    }
  }

  foreach ($skill in $SelectedSkills) {
    $Src = Join-Path $SkillsDir $skill
    $Dst = Join-Path $DestRoot $skill
    if ($DryRun) {
      Write-Host "  [dry-run] $Mode $Src -> $Dst"
    } elseif ($Mode -eq 'symlink') {
      Backup-ForeignPath $Dst
      Remove-PathSafely -Path $Dst | Out-Null
      New-Item -ItemType SymbolicLink -Path $Dst -Target $Src | Out-Null
    } else {
      Backup-ForeignPath $Dst
      Remove-PathSafely -Path $Dst | Out-Null
      Copy-Item -LiteralPath $Src -Destination $Dst -Recurse -Force
    }
  }
}

if ($DryRun) {
  Write-Host 'Done (dry-run, no files modified).'
} else {
  Write-Host 'InkBench installed. Run setup-inkbench in your agent to initialize voice & preferences.'
}
