param(
  [ValidateSet('all', 'core')]
  [string]$Bundle = 'all',

  [string[]]$Target = @('auto'),

  [ValidateSet('copy', 'symlink')]
  [string]$Mode = 'copy',

  [switch]$CleanLegacy,
  [switch]$List,
  [switch]$Uninstall,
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
  $HomeDir = if ($env:USERPROFILE) { $env:USERPROFILE } else { $HOME }
  switch ($Name) {
    'claude'      { return Join-Path (Join-Path $HomeDir '.claude') 'skills' }
    'codex'       { return Join-Path (Join-Path $HomeDir '.codex') 'skills' }
    'cursor'      { return Join-Path (Join-Path $HomeDir '.cursor') 'skills' }
    'agents'      { return Join-Path (Join-Path $HomeDir '.agents') 'skills' }
    'antigravity' { return Join-Path (Join-Path (Join-Path $HomeDir '.gemini') 'config') 'skills' }
    'openclaw'    { return Join-Path (Join-Path $HomeDir '.openclaw') 'skills' }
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
  return ($fm -match '(?m)^\s*package:\s*["'']?inkbench["'']?\s*$')
}

function Test-InkBenchSymlink([System.IO.FileSystemInfo]$Item) {
  $target = $Item.Target
  if ($target -is [array]) { $target = $target[0] }
  if (-not $target) { return $false }
  if (-not [System.IO.Path]::IsPathRooted($target)) {
    $target = [System.IO.Path]::GetFullPath((Join-Path (Split-Path -Parent $Item.FullName) $target))
  }
  $skillsPrefix = $SkillsDir.TrimEnd('\', '/') + [System.IO.Path]::DirectorySeparatorChar
  if ($target.StartsWith($skillsPrefix, [System.StringComparison]::OrdinalIgnoreCase)) { return $true }
  if ((Test-Path -LiteralPath $target -PathType Container) -and (Test-InkBenchSkillDir $target)) { return $true }
  return $false
}

function Backup-ForeignPath([string]$Path) {
  $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
  if ($null -eq $item) { return }
  $isReparse = (($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0)
  if ($isReparse) {
    if (Test-InkBenchSymlink $item) { return }
  } elseif ($item.PSIsContainer -and (Test-InkBenchSkillDir $Path)) {
    return
  }
  $backup = "$Path.bak.$(Get-Date -Format 'yyyyMMddHHmmssfff')"
  Move-Item -LiteralPath $Path -Destination $backup -Force
  Write-Warning "Existing non-InkBench path backed up to: $backup"
}

if ($List) {
  $AllSkills = Get-ChildItem -Directory $SkillsDir |
    Where-Object { Test-Path (Join-Path $_.FullName 'SKILL.md') } |
    ForEach-Object { $_.Name } |
    Sort-Object
  Write-Host 'InkBench available skills:'
  Write-Host "  all ($($AllSkills.Count)): $($AllSkills -join ' ')"
  Write-Host "  core ($($CoreSkills.Count)): $($CoreSkills -join ' ')"
  exit 0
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

$HomeDir = if ($env:USERPROFILE) { $env:USERPROFILE } else { $HOME }
$ResolvedTargets = @()
if ($NormalizedTargets -contains 'all') {
  $ResolvedTargets = @('claude', 'codex', 'cursor', 'agents', 'antigravity', 'openclaw')
} elseif ($NormalizedTargets -contains 'auto') {
  if (Test-Path (Join-Path $HomeDir '.claude'))        { $ResolvedTargets += 'claude' }
  if (Test-Path (Join-Path $HomeDir '.codex'))         { $ResolvedTargets += 'codex' }
  if (Test-Path (Join-Path $HomeDir '.cursor'))        { $ResolvedTargets += 'cursor' }
  if (Test-Path (Join-Path $HomeDir '.agents'))        { $ResolvedTargets += 'agents' }
  if (Test-Path (Join-Path (Join-Path $HomeDir '.gemini') 'config')) { $ResolvedTargets += 'antigravity' }
  if (Test-Path (Join-Path $HomeDir '.openclaw'))      { $ResolvedTargets += 'openclaw' }
  if ($ResolvedTargets.Count -eq 0) { $ResolvedTargets = @('claude', 'codex') }
} else {
  $ResolvedTargets = $NormalizedTargets
}

# Pre-validate all targets before mutating disk
$TargetMap = @()
foreach ($t in $ResolvedTargets) {
  $TargetMap += [PSCustomObject]@{ Name = $t; Dir = (Resolve-TargetDir $t) }
}

if ($Uninstall) {
  if ($PSBoundParameters.ContainsKey('Bundle')) {
    Write-Warning "-Uninstall removes all InkBench skills in targeted client directories; -Bundle '$Bundle' is ignored."
  }
  Write-Host "InkBench uninstall plan: Targets=$($ResolvedTargets -join ',')"
  foreach ($entry in $TargetMap) {
    $DestRoot = $entry.Dir
    Write-Host "-> Target [$($entry.Name)]: $DestRoot"
    if (-not (Test-Path -LiteralPath $DestRoot)) {
      Write-Host '  [skip] Directory does not exist.'
      continue
    }
    foreach ($item in (Get-ChildItem -LiteralPath $DestRoot -Force)) {
      if ($item.Name -eq '.inkbench-install.json') { continue }
      $isReparse = (($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0)
      if ($isReparse) {
        if (Test-InkBenchSymlink $item) {
          if ($DryRun) {
            Write-Host "  [dry-run] Remove symlink $($item.FullName)"
          } else {
            Remove-PathSafely -Path $item.FullName -SymlinkOnly | Out-Null
            Write-Host "  [remove] symlink $($item.FullName)"
          }
        } else {
          Write-Host "  [keep] Preserved non-InkBench symlink $($item.FullName)"
        }
      } elseif ($item.PSIsContainer) {
        if (Test-InkBenchSkillDir $item.FullName) {
          if ($DryRun) {
            Write-Host "  [dry-run] Remove dir $($item.FullName)"
          } else {
            Remove-PathSafely -Path $item.FullName | Out-Null
            Write-Host "  [remove] dir $($item.FullName)"
          }
        } else {
          Write-Host "  [keep] Preserved non-InkBench dir $($item.FullName)"
        }
      }
    }
    $MarkerPath = Join-Path $DestRoot '.inkbench-install.json'
    if (Test-Path -LiteralPath $MarkerPath) {
      if ($DryRun) {
        Write-Host "  [dry-run] Remove $MarkerPath"
      } else {
        Remove-Item -LiteralPath $MarkerPath -Force
        Write-Host "  [remove] $MarkerPath"
      }
    }
    if ($CleanLegacy) {
      foreach ($legacy in @('ask-cool-writing', 'pyramid-doc')) {
        $LegacyPath = Join-Path $DestRoot $legacy
        $legacyItem = Get-Item -LiteralPath $LegacyPath -Force -ErrorAction SilentlyContinue
        $isLegacyReparse = ($null -ne $legacyItem) -and (($legacyItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0)
        if ($isLegacyReparse) {
          if ($DryRun) {
            Write-Host "  [dry-run] Remove legacy symlink $LegacyPath"
          } else {
            Remove-PathSafely -Path $LegacyPath -SymlinkOnly | Out-Null
            Write-Host "  [clean] Removed legacy symlink $LegacyPath"
          }
        }
      }
    }
  }
  if ($DryRun) {
    Write-Host 'Done (dry-run, no files modified).'
  } else {
    Write-Host 'InkBench uninstalled (non-InkBench directories preserved).'
  }
  exit 0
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
