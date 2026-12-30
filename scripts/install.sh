#!/usr/bin/env bash
set -euo pipefail

# InkBench cross-client installer (macOS / Linux)
# Zero external dependencies; auto-discovers skills under skills/.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
SKILLS_DIR="${ROOT_DIR}/skills"

BUNDLE="all"
BUNDLE_EXPLICIT=0
TARGETS="auto"
MODE="copy"
DRY_RUN=0
CLEAN_LEGACY=0
LIST_ONLY=0
UNINSTALL=0

CORE_SKILLS=(
  writing-core
  setup-inkbench
  ask-inkbench
  writing-materials
  writing-structure
  writing-professional
  writing-editorial
  writing-product
  writing-review
)

usage() {
  cat <<'EOF'
InkBench 跨客户端安装脚本（macOS / Linux）

用法：
  ./scripts/install.sh [选项]

选项：
  --bundle <all|core>       选择安装全量 14 个 Skill（默认）或核心 9 个 Skill
  --target <list>           目标客户端，逗号分隔：
                            auto（默认：自动探测已安装客户端，若无则默认 claude,codex）
                            claude | codex | cursor | agents | antigravity | openclaw | all
  --mode <copy|symlink>     安装方式：copy（默认，离线复制到客户端）或 symlink（软链，改完即生效）
  --clean-legacy            清理目标目录下已下线的旧软链（ask-cool-writing / pyramid-doc）
  --list                    列出全量（14）与核心（9）Skill 清单后退出
  --uninstall               安全卸载目标客户端下带 InkBench 指纹的 Skill 与安装标记（保留第三方目录）
  --dry-run                 仅打印计划执行的操作，不改动文件系统
  -h, --help                显示帮助
EOF
}

require_value() {
  local flag="$1"
  if [[ $# -lt 2 || -z "${2:-}" || "${2:-}" == --* ]]; then
    echo "错误：选项 ${flag} 缺少有效参数值" >&2
    exit 2
  fi
}

trim_spaces() {
  local value="$1"
  value="${value#"${value%%[![:space:]]*}"}"
  value="${value%"${value##*[![:space:]]}"}"
  printf '%s' "$value"
}

is_inkbench_skill_dir() {
  local dir="$1"
  [[ -f "${dir}/SKILL.md" ]] || return 1
  local base name fm
  base="$(basename "$dir")"
  # Only trust the YAML frontmatter (lines between the first pair of ---), never the body.
  fm="$(sed -n '2,/^---[[:space:]]*$/p' "${dir}/SKILL.md" | tr -d '\r' | sed '$d')"
  name="$(printf '%s\n' "$fm" | sed -n 's/^name:[[:space:]]*//p' | head -n 1 | tr -d '"'"'"'')"
  [[ "$name" == "$base" ]] || return 1
  # Positive package fingerprint; a foreign same-name skill that merely mentions
  # writing-core in its body must NOT be treated as ours.
  printf '%s\n' "$fm" | grep -qE '^[[:space:]]*package:[[:space:]]*["'\'']?inkbench["'\'']?[[:space:]]*$' || return 1
  return 0
}

is_inkbench_symlink() {
  local link="$1"
  [[ -L "$link" ]] || return 1
  local link_target
  link_target="$(readlink "$link")"
  if [[ "$link_target" != /* ]]; then
    link_target="$(cd "$(dirname "$link")" && pwd)/${link_target}"
  fi
  if [[ "$link_target" == "${SKILLS_DIR}/"* ]]; then
    return 0
  fi
  if [[ -d "$link_target" ]] && is_inkbench_skill_dir "$link_target"; then
    return 0
  fi
  return 1
}

# Replace an existing InkBench install safely; back up foreign same-name paths instead of deleting them.
remove_existing_dst() {
  local dst="$1"
  if [[ ! -e "$dst" && ! -L "$dst" ]]; then
    return 0
  fi
  if [[ -L "$dst" ]]; then
    if is_inkbench_symlink "$dst"; then
      rm -f "$dst"
      return 0
    fi
    local backup="${dst}.bak.$(date +%Y%m%d%H%M%S).$$"
    mv "$dst" "$backup"
    echo "  [backup] 目标已存在非 InkBench 软链，已备份到 ${backup}" >&2
    return 0
  fi
  if [[ -d "$dst" ]] && is_inkbench_skill_dir "$dst"; then
    rm -rf "$dst"
    return 0
  fi
  local backup="${dst}.bak.$(date +%Y%m%d%H%M%S).$$"
  mv "$dst" "$backup"
  echo "  [backup] 目标已存在非 InkBench 内容，已备份到 ${backup}" >&2
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --bundle)
      require_value "$@"
      BUNDLE="$2"
      BUNDLE_EXPLICIT=1
      shift 2
      ;;
    --target)
      require_value "$@"
      TARGETS="$2"
      shift 2
      ;;
    --mode)
      require_value "$@"
      MODE="$2"
      shift 2
      ;;
    --clean-legacy)
      CLEAN_LEGACY=1
      shift
      ;;
    --list)
      LIST_ONLY=1
      shift
      ;;
    --uninstall)
      UNINSTALL=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "错误：未知参数 $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ $LIST_ONLY -eq 1 ]]; then
  ALL_SKILLS=()
  for dir in "${SKILLS_DIR}"/*; do
    [[ -d "$dir" && -f "${dir}/SKILL.md" ]] && ALL_SKILLS+=("$(basename "$dir")")
  done
  echo "InkBench 可用 Skill 清单："
  echo "  all (${#ALL_SKILLS[@]}): ${ALL_SKILLS[*]}"
  echo "  core (${#CORE_SKILLS[@]}): ${CORE_SKILLS[*]}"
  exit 0
fi

if [[ "$BUNDLE" != "all" && "$BUNDLE" != "core" ]]; then
  echo "错误：--bundle 仅支持 all 或 core（收到：$BUNDLE）" >&2
  exit 2
fi

if [[ "$MODE" != "symlink" && "$MODE" != "copy" ]]; then
  echo "错误：--mode 仅支持 symlink 或 copy（收到：$MODE）" >&2
  exit 2
fi

resolve_target_dir() {
  case "$1" in
    claude) echo "${HOME}/.claude/skills" ;;
    codex) echo "${HOME}/.codex/skills" ;;
    cursor) echo "${HOME}/.cursor/skills" ;;
    agents) echo "${HOME}/.agents/skills" ;;
    antigravity) echo "${HOME}/.gemini/config/skills" ;;
    openclaw) echo "${HOME}/.openclaw/skills" ;;
    *)
      echo "错误：不支持的客户端目标 '$1'" >&2
      exit 2
      ;;
  esac
}

SELECTED_TARGETS=()
if [[ "$TARGETS" == "all" ]]; then
  SELECTED_TARGETS=(claude codex cursor agents antigravity openclaw)
elif [[ "$TARGETS" == "auto" ]]; then
  [[ -d "${HOME}/.claude" ]] && SELECTED_TARGETS+=(claude)
  [[ -d "${HOME}/.codex" ]] && SELECTED_TARGETS+=(codex)
  [[ -d "${HOME}/.cursor" ]] && SELECTED_TARGETS+=(cursor)
  [[ -d "${HOME}/.agents" ]] && SELECTED_TARGETS+=(agents)
  [[ -d "${HOME}/.gemini/config" ]] && SELECTED_TARGETS+=(antigravity)
  [[ -d "${HOME}/.openclaw" ]] && SELECTED_TARGETS+=(openclaw)
  if [[ ${#SELECTED_TARGETS[@]} -eq 0 ]]; then
    SELECTED_TARGETS=(claude codex)
  fi
else
  IFS=',' read -r -a RAW_TARGETS <<< "$TARGETS"
  for item in "${RAW_TARGETS[@]}"; do
    trimmed="$(trim_spaces "$item")"
    [[ -n "$trimmed" ]] && SELECTED_TARGETS+=("$trimmed")
  done
fi

if [[ ${#SELECTED_TARGETS[@]} -eq 0 ]]; then
  echo "错误：--target 未解析出任何有效客户端目标" >&2
  exit 2
fi

# Pre-validate all targets before touching the filesystem to avoid partial installs
RESOLVED_DIRS=()
for target in "${SELECTED_TARGETS[@]}"; do
  RESOLVED_DIRS+=("$(resolve_target_dir "$target")")
done

if [[ $UNINSTALL -eq 1 ]]; then
  if [[ $BUNDLE_EXPLICIT -eq 1 ]]; then
    echo "警告：--uninstall 将移除目标客户端下的全部 InkBench Skill，已忽略 --bundle ${BUNDLE}" >&2
  fi
  echo "InkBench 卸载计划：targets=${SELECTED_TARGETS[*]}"
  for idx in "${!SELECTED_TARGETS[@]}"; do
    target="${SELECTED_TARGETS[$idx]}"
    dest_root="${RESOLVED_DIRS[$idx]}"
    echo "→ 目标 [${target}]：${dest_root}"
    if [[ ! -d "$dest_root" ]]; then
      echo "  [skip] 目录不存在，跳过。"
      continue
    fi
    for entry in "${dest_root}"/*; do
      [[ -e "$entry" || -L "$entry" ]] || continue
      if [[ -L "$entry" ]]; then
        if is_inkbench_symlink "$entry"; then
          if [[ $DRY_RUN -eq 1 ]]; then
            echo "  [dry-run] rm symlink ${entry}"
          else
            rm -f "$entry"
            echo "  [remove] symlink ${entry}"
          fi
        else
          echo "  [keep] 保留非 InkBench 软链 ${entry}"
        fi
      elif [[ -d "$entry" ]]; then
        if is_inkbench_skill_dir "$entry"; then
          if [[ $DRY_RUN -eq 1 ]]; then
            echo "  [dry-run] rm dir ${entry}"
          else
            rm -rf "$entry"
            echo "  [remove] dir ${entry}"
          fi
        else
          echo "  [keep] 保留非 InkBench 目录 ${entry}"
        fi
      fi
    done
    marker_file="${dest_root}/.inkbench-install.json"
    if [[ -e "$marker_file" || -L "$marker_file" ]]; then
      if [[ $DRY_RUN -eq 1 ]]; then
        echo "  [dry-run] rm ${marker_file}"
      else
        rm -f "$marker_file"
        echo "  [remove] ${marker_file}"
      fi
    fi
    if [[ $CLEAN_LEGACY -eq 1 ]]; then
      for legacy in ask-cool-writing pyramid-doc; do
        legacy_path="${dest_root}/${legacy}"
        if [[ -L "$legacy_path" ]]; then
          if [[ $DRY_RUN -eq 1 ]]; then
            echo "  [dry-run] rm legacy symlink ${legacy_path}"
          else
            rm -f "$legacy_path"
            echo "  [clean] 已移除旧软链 ${legacy_path}"
          fi
        fi
      done
    fi
  done
  if [[ $DRY_RUN -eq 1 ]]; then
    echo "完成（dry-run，未改动文件）。"
  else
    echo "卸载完成（已保留非 InkBench 目录）。"
  fi
  exit 0
fi

SELECTED_SKILLS=()
if [[ "$BUNDLE" == "core" ]]; then
  SELECTED_SKILLS=("${CORE_SKILLS[@]}")
else
  for dir in "${SKILLS_DIR}"/*; do
    [[ -d "$dir" && -f "${dir}/SKILL.md" ]] && SELECTED_SKILLS+=("$(basename "$dir")")
  done
fi

for skill in "${SELECTED_SKILLS[@]}"; do
  if [[ ! -f "${SKILLS_DIR}/${skill}/SKILL.md" ]]; then
    echo "错误：缺少源 Skill ${SKILLS_DIR}/${skill}/SKILL.md" >&2
    exit 1
  fi
done

echo "InkBench 安装计划：bundle=${BUNDLE} (${#SELECTED_SKILLS[@]} skills), mode=${MODE}, targets=${SELECTED_TARGETS[*]}"

for idx in "${!SELECTED_TARGETS[@]}"; do
  target="${SELECTED_TARGETS[$idx]}"
  dest_root="${RESOLVED_DIRS[$idx]}"
  echo "→ 目标 [${target}]：${dest_root}"

  if [[ $DRY_RUN -eq 0 ]]; then
    mkdir -p "$dest_root"
    printf '{"package":"inkbench","bundle":"%s","mode":"%s","source":"%s","installed_at":"%s"}\n' \
      "$BUNDLE" "$MODE" "$SKILLS_DIR" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
      > "${dest_root}/.inkbench-install.json"
  fi

  if [[ $CLEAN_LEGACY -eq 1 ]]; then
    for legacy in ask-cool-writing pyramid-doc; do
      legacy_path="${dest_root}/${legacy}"
      if [[ -L "$legacy_path" ]]; then
        if [[ $DRY_RUN -eq 1 ]]; then
          echo "  [dry-run] rm legacy symlink ${legacy_path}"
        else
          rm -f "$legacy_path"
          echo "  [clean] 已移除旧软链 ${legacy_path}"
        fi
      fi
    done
  fi

  for skill in "${SELECTED_SKILLS[@]}"; do
    src="${SKILLS_DIR}/${skill}"
    dst="${dest_root}/${skill}"
    if [[ $DRY_RUN -eq 1 ]]; then
      echo "  [dry-run] ${MODE} ${src} -> ${dst}"
    elif [[ "$MODE" == "symlink" ]]; then
      # Avoid nested symlink inside an existing non-symlink directory (e.g. switching from copy -> symlink)
      if [[ -e "$dst" || -L "$dst" ]]; then
        remove_existing_dst "$dst"
      fi
      ln -sfn "$src" "$dst"
    else
      remove_existing_dst "$dst"
      cp -R "$src" "$dst"
    fi
  done
done

if [[ $DRY_RUN -eq 1 ]]; then
  echo "完成（dry-run，未写入文件）。"
else
  echo "安装完成。下一步可在任意支持的客户端中运行 setup-inkbench 初始化个人文风与术语配置。"
fi
