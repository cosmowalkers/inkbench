#!/usr/bin/env python3
"""Static integrity validator for the InkBench skill repository."""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "skills"
EVALS_DIR = ROOT / "evals"

EXPECTED_USER_INVOKED = {
    "setup-inkbench",
    "writing-brief",
    "writing-materials",
    "writing-structure",
    "writing-format",
    "writing-visual-brief",
}

EXPECTED_MODEL_INVOKED = {
    "writing-core",
    "ask-inkbench",
    "writing-professional",
    "writing-communication",
    "writing-editorial",
    "writing-marketing",
    "writing-product",
    "writing-review",
}

EXPECTED_CORE_BUNDLE = {
    "writing-core",
    "setup-inkbench",
    "ask-inkbench",
    "writing-materials",
    "writing-structure",
    "writing-professional",
    "writing-editorial",
    "writing-product",
    "writing-review",
}

REQUIRED_LINKAGES = {
    "setup-inkbench": ["preferences.md"],
    "writing-review": ["human-editing.md", "technical-style.md"],
    "writing-editorial": ["narrative-materials.md"],
    "writing-materials": ["narrative-materials.md"],
    "writing-professional": [
        "technical-style.md",
        "references/prd-and-rfc.md",
        "references/ops-and-api.md",
        "references/reports-and-minutes.md",
    ],
    "writing-product": ["technical-style.md"],
    "writing-marketing": ["references/channel-playbooks.md"],
}

SKIP_DIR_NAMES = {".git", "writing-artifacts", "__pycache__"}

REQUIRED_BODY_SECTIONS = {
    "writing-core": ("## 核心词汇", "## 不可突破的硬护栏"),
    "ask-inkbench": ("## 路由判断维度", "## 完成门禁"),
    "setup-inkbench": ("## 反模式", "## 完成门禁"),
    "writing-brief": ("## 反模式", "## 完成门禁"),
    "writing-materials": ("## 反模式", "## 完成门禁"),
    "writing-structure": ("## 反模式", "## 完成门禁"),
    "writing-professional": ("## 反模式", "## 完成门禁"),
    "writing-communication": ("## 正反例对照", "## 完成门禁"),
    "writing-editorial": ("## 反模式", "## 完成门禁"),
    "writing-marketing": ("## 反模式", "## 完成门禁"),
    "writing-product": ("## 反模式", "## 完成门禁"),
    "writing-review": ("## 反模式", "## 完成门禁"),
    "writing-format": ("## 反模式", "## 完成门禁"),
    "writing-visual-brief": ("## 反模式", "## 完成门禁"),
}

USER_DESCRIPTION_BANNED_PATTERNS = ("目标混杂", "约束不清", "不确定该用哪个")
ALLOWED_EVAL_MODES = {"route", "explicit", "natural", "adversarial"}
ALLOWED_STAGES = {"brief", "materials", "structure", "content", "visual-brief", "review", "format"}
REVIEW_GATE_SKILLS = {
    "writing-professional",
    "writing-editorial",
    "writing-marketing",
    "writing-product",
    "writing-communication",
    "writing-format",
}
STALE_REVIEW_PHRASES = (
    "不要预读 `writing-review`",
    "不要预读或联动加载 `writing-review`",
    "必要时再进 `writing-review`",
    "建议过 `writing-review`",
    "建议交给 `writing-review`",
    "建议另行审校",
    "必要时再审校",
    "必要时再 review",
    "另行审校",
    "说明跳过原因",
)
CONTENT_REVIEW_EVAL_SKILLS = {
    "writing-professional",
    "writing-editorial",
    "writing-marketing",
    "writing-product",
    "writing-communication",
}
NON_DRAFTING_SKILLS = {
    "writing-core",
    "ask-inkbench",
    "setup-inkbench",
    "writing-brief",
    "writing-materials",
    "writing-structure",
    "writing-format",
    "writing-visual-brief",
    "writing-review",
}
BALANCED_PAIRS = (
    ("(", ")"),
    ("（", "）"),
    ("「", "」"),
    ("『", "』"),
    ("《", "》"),
    ("“", "”"),
)
TRAILING_INCOMPLETE_CHARS = (",", "，", ":", "：", "(", "（", "、", ";", "；", "-", "/", "与", "和", "或", "及", "的", "在")


def parse_frontmatter(text: str) -> dict[str, str] | None:
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", text, re.DOTALL)
    if not match:
        return None
    data: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip().strip('"').strip("'")
    return data


def parse_openai_yaml(text: str) -> tuple[dict[str, dict[str, str]], list[str]]:
    """Stdlib-only line/indentation state-machine parser for agents/openai.yaml."""
    sections: dict[str, dict[str, str]] = {}
    errors: list[str] = []
    current_section: str | None = None
    child_indent: int | None = None

    def parse_scalar(raw: str, line_no: int) -> str:
        val = raw.strip()
        if not val:
            errors.append(f"L{line_no}: YAML 值不能为空")
            return ""
        if val[0] in ('"', "'"):
            quote = val[0]
            out: list[str] = []
            escaped = False
            closed_at: int | None = None
            for idx in range(1, len(val)):
                ch = val[idx]
                if escaped:
                    out.append(ch)
                    escaped = False
                    continue
                if ch == "\\" and quote == '"':
                    escaped = True
                    continue
                if ch == quote:
                    closed_at = idx
                    break
                out.append(ch)
            if closed_at is None:
                errors.append(f"L{line_no}: YAML 字符串引号未闭合")
                return val[1:]
            trailing = val[closed_at + 1 :].strip()
            if trailing and not trailing.startswith("#"):
                errors.append(f"L{line_no}: 引号结束后存在非法字符 {trailing!r}")
            return "".join(out)
        # Unquoted scalar: strip trailing comment if preceded by whitespace
        comment_idx = val.find(" #")
        if comment_idx != -1:
            val = val[:comment_idx].rstrip()
        return val

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        if "\t" in raw_line[: len(raw_line) - len(raw_line.lstrip(" \t"))]:
            errors.append(f"L{line_no}: YAML 缩进不得使用 Tab")
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        stripped = raw_line.strip()
        if indent == 0:
            sec_match = re.match(r"^([A-Za-z0-9_]+):\s*(?:#.*)?$", stripped)
            if not sec_match:
                errors.append(f"L{line_no}: 顶层 YAML 必须为区块键（如 interface: / policy:），收到 {stripped!r}")
                current_section = None
                continue
            sec_name = sec_match.group(1)
            if sec_name in sections:
                errors.append(f"L{line_no}: 顶层区块 {sec_name!r} 重复")
                current_section = sec_name
                continue
            sections[sec_name] = {}
            current_section = sec_name
            child_indent = None
        else:
            if current_section is None:
                errors.append(f"L{line_no}: 缺少顶层区块声明")
                continue
            if child_indent is None:
                child_indent = indent
            elif indent != child_indent:
                errors.append(f"L{line_no}: 缩进不一致（期望 {child_indent} 空格，实际 {indent} 空格）")
                continue
            kv_match = re.match(r"^([A-Za-z0-9_]+):(.*)$", stripped)
            if not kv_match:
                errors.append(f"L{line_no}: 非法键值对 {stripped!r}")
                continue
            key, raw_val = kv_match.group(1), kv_match.group(2)
            if key in sections[current_section]:
                errors.append(f"L{line_no}: 区块 {current_section!r} 内键 {key!r} 重复")
                continue
            sections[current_section][key] = parse_scalar(raw_val, line_no)

    return sections, errors


def _has_balanced_delimiters(text: str) -> list[str]:
    issues: list[str] = []
    for open_ch, close_ch in BALANCED_PAIRS:
        if text.count(open_ch) != text.count(close_ch):
            issues.append(f"括号或引号不成对 {open_ch}{close_ch}")
    if text.count('"') % 2 != 0:
        issues.append('双引号 " 未成对闭合')
    return issues


def validate_openai_yaml(skill_dir: Path, errors: list[str]) -> None:
    yaml_path = skill_dir / "agents" / "openai.yaml"
    rel = f"{skill_dir.name}/agents/openai.yaml"
    if not yaml_path.is_file():
        errors.append(f"{rel}: 缺少 agents/openai.yaml")
        return
    parsed, parse_errs = parse_openai_yaml(yaml_path.read_text(encoding="utf-8"))
    for err in parse_errs:
        errors.append(f"{rel}: {err}")
    interface = parsed.get("interface")
    if not interface:
        errors.append(f"{rel}: 缺少 interface 区块")
        return

    display_name = interface.get("display_name", "").strip()
    if not display_name:
        errors.append(f"{rel}: interface.display_name 不能为空")

    short_desc = interface.get("short_description", "").strip()
    if not short_desc:
        errors.append(f"{rel}: interface.short_description 不能为空")
    else:
        for bal_err in _has_balanced_delimiters(short_desc):
            errors.append(f"{rel}: interface.short_description {bal_err}")
        if short_desc.endswith(TRAILING_INCOMPLETE_CHARS):
            errors.append(f"{rel}: interface.short_description 疑似截断（结尾为 {short_desc[-1]!r}）")

    default_prompt = interface.get("default_prompt", "").strip()
    if not default_prompt:
        errors.append(f"{rel}: interface.default_prompt 不能为空")
    elif skill_dir.name in NON_DRAFTING_SKILLS and "先锁事实边界再成稿" in default_prompt:
        errors.append(
            f"{rel}: 非成稿/阶段/审校/路由 Skill 的 interface.default_prompt 不得包含「先锁事实边界再成稿」"
        )

    policy = parsed.get("policy", {})
    allow_implicit = policy.get("allow_implicit_invocation")
    if skill_dir.name in EXPECTED_USER_INVOKED:
        if (allow_implicit or "").lower() != "false":
            errors.append(f"{rel}: user-invoked Skill 必须设置 policy.allow_implicit_invocation: false")
    elif skill_dir.name in EXPECTED_MODEL_INVOKED and allow_implicit is not None:
        errors.append(f"{rel}: model-invoked Skill 不应设置 policy.allow_implicit_invocation")


def validate_wordlist_sync(errors: list[str]) -> None:
    human_editing = SKILLS_DIR / "writing-core" / "references" / "human-editing.md"
    check_prose = SKILLS_DIR / "writing-review" / "scripts" / "check_prose.py"
    if not human_editing.is_file() or not check_prose.is_file():
        errors.append("缺少 human-editing.md 或 check_prose.py，无法校验两档词表同步")
        return

    doc_text = human_editing.read_text(encoding="utf-8")
    doc_hard: list[str] = []
    doc_context: list[str] = []
    for line in doc_text.splitlines():
        if line.startswith("- **硬禁黑话**"):
            doc_hard = re.findall(r"`([^`]+)`", line)
        elif line.startswith("- **语境词**"):
            doc_context = re.findall(r"`([^`]+)`", line)

    if not doc_hard:
        errors.append("human-editing.md: 未找到「硬禁黑话」词表")
    if not doc_context:
        errors.append("human-editing.md: 未找到「语境词」词表")

    try:
        tree = ast.parse(check_prose.read_text(encoding="utf-8"), filename=str(check_prose))
    except SyntaxError as exc:
        errors.append(f"check_prose.py 语法错误 -> {exc}")
        return

    script_lists: dict[str, list[str]] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in {"HARD_JARGON", "CONTEXT_WORDS"}:
                try:
                    value = ast.literal_eval(node.value)
                except (ValueError, SyntaxError):
                    value = None
                if isinstance(value, list) and all(isinstance(item, str) for item in value):
                    script_lists[name] = value

    script_hard = script_lists.get("HARD_JARGON", [])
    script_context = script_lists.get("CONTEXT_WORDS", [])
    if not script_hard:
        errors.append("check_prose.py: 未解析到 HARD_JARGON 列表")
    if not script_context:
        errors.append("check_prose.py: 未解析到 CONTEXT_WORDS 列表")

    if doc_hard and script_hard:
        if len(doc_hard) != len(set(doc_hard)):
            errors.append("human-editing.md: 硬禁黑话存在重复词")
        if len(script_hard) != len(set(script_hard)):
            errors.append("check_prose.py: HARD_JARGON 存在重复词")
        missing_in_script = sorted(set(doc_hard) - set(script_hard))
        extra_in_script = sorted(set(script_hard) - set(doc_hard))
        if missing_in_script or extra_in_script:
            errors.append(
                f"硬禁黑话词表未同步：check_prose.py 缺少 {missing_in_script}，多余 {extra_in_script}"
            )

    if doc_context and script_context:
        if len(doc_context) != len(set(doc_context)):
            errors.append("human-editing.md: 语境词存在重复词")
        if len(script_context) != len(set(script_context)):
            errors.append("check_prose.py: CONTEXT_WORDS 存在重复词")
        missing_ctx = sorted(set(doc_context) - set(script_context))
        extra_ctx = sorted(set(script_context) - set(doc_context))
        if missing_ctx or extra_ctx:
            errors.append(
                f"语境词词表未同步：check_prose.py 缺少 {missing_ctx}，多余 {extra_ctx}"
            )


def strip_code_blocks(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.DOTALL)


def strip_inline_code(text: str) -> str:
    return re.sub(r"(`+)(?!`)(?:(?!\1).)*?\1", "", text)


def validate_manifests_and_installers(skill_names: set[str], errors: list[str]) -> None:
    expected_full_paths = {f"./skills/{name}" for name in skill_names}
    expected_core_paths = {f"./skills/{name}" for name in EXPECTED_CORE_BUNDLE}
    versions: dict[str, str] = {}

    # 0. Guard against conflicting .claude-plugin/plugin.json when marketplace uses strict: false + source: "./"
    conflicting_plugin = ROOT / ".claude-plugin" / "plugin.json"
    if conflicting_plugin.exists():
        errors.append(
            ".claude-plugin/plugin.json 不应与 strict: false + source: './' 的 marketplace.json 共存（会导致 Claude Code 清单冲突）"
        )

    # 1. .claude-plugin/marketplace.json
    mp_path = ROOT / ".claude-plugin" / "marketplace.json"
    if not mp_path.is_file():
        errors.append("缺少 .claude-plugin/marketplace.json")
    else:
        try:
            mp = json.loads(mp_path.read_text(encoding="utf-8"))
            if mp.get("metadata", {}).get("version"):
                versions["marketplace.metadata"] = mp["metadata"]["version"]
            plugins = {p["name"]: p for p in mp.get("plugins", []) if "name" in p}
            if "inkbench" not in plugins:
                errors.append("marketplace.json 缺少 inkbench 插件定义")
            else:
                versions["marketplace.inkbench"] = plugins["inkbench"].get("version", "")
                listed = set(plugins["inkbench"].get("skills", []))
                if listed != expected_full_paths:
                    errors.append(
                        f"marketplace.json inkbench skills 不一致：缺少 {sorted(expected_full_paths - listed)}，多余 {sorted(listed - expected_full_paths)}"
                    )
            if "inkbench-core" not in plugins:
                errors.append("marketplace.json 缺少 inkbench-core 子包定义")
            else:
                versions["marketplace.inkbench-core"] = plugins["inkbench-core"].get("version", "")
                listed_core = set(plugins["inkbench-core"].get("skills", []))
                if listed_core != expected_core_paths:
                    errors.append(
                        f"marketplace.json inkbench-core skills 不一致：缺少 {sorted(expected_core_paths - listed_core)}，多余 {sorted(listed_core - expected_core_paths)}"
                    )
        except json.JSONDecodeError as exc:
            errors.append(f".claude-plugin/marketplace.json JSON 解析失败 -> {exc}")

    # 2. .github/plugin.json
    gh_path = ROOT / ".github" / "plugin.json"
    if not gh_path.is_file():
        errors.append("缺少 .github/plugin.json")
    else:
        try:
            gh = json.loads(gh_path.read_text(encoding="utf-8"))
            versions["github.plugin"] = gh.get("version", "")
            expected_gh = {f"skills/{name}" for name in skill_names}
            listed_gh = set(gh.get("skills", []))
            if listed_gh != expected_gh:
                errors.append(
                    f".github/plugin.json skills 不一致：缺少 {sorted(expected_gh - listed_gh)}，多余 {sorted(listed_gh - expected_gh)}"
                )
        except json.JSONDecodeError as exc:
            errors.append(f".github/plugin.json JSON 解析失败 -> {exc}")

    # 2b. .codex-plugin/plugin.json
    codex_path = ROOT / ".codex-plugin" / "plugin.json"
    if not codex_path.is_file():
        errors.append("缺少 .codex-plugin/plugin.json")
    else:
        try:
            codex = json.loads(codex_path.read_text(encoding="utf-8"))
            versions["codex.plugin"] = codex.get("version", "")
            if not isinstance(codex.get("skills"), str) or codex.get("skills") != "./skills/":
                errors.append(".codex-plugin/plugin.json: skills 必须为目录字符串 './skills/'")
            elif not (ROOT / codex["skills"]).resolve().is_dir():
                errors.append(f".codex-plugin/plugin.json: skills 指向目录不存在 -> {codex['skills']}")
            if not isinstance(codex.get("hooks"), dict):
                errors.append(".codex-plugin/plugin.json: 缺少 hooks 对象")
            iface = codex.get("interface")
            if not isinstance(iface, dict):
                errors.append(".codex-plugin/plugin.json: 缺少 interface 对象")
            else:
                for key in ("displayName", "shortDescription", "defaultPrompt"):
                    if not iface.get(key):
                        errors.append(f".codex-plugin/plugin.json: interface 缺少 {key}")
                for asset_key in ("logo", "icon", "screenshots"):
                    val = iface.get(asset_key)
                    if isinstance(val, str) and val.startswith(("./", "../")) and not (ROOT / val).exists():
                        errors.append(f".codex-plugin/plugin.json: interface.{asset_key} 引用不存在文件 -> {val}")
        except json.JSONDecodeError as exc:
            errors.append(f".codex-plugin/plugin.json JSON 解析失败 -> {exc}")

    # 2c. .cursor-plugin/plugin.json
    cursor_path = ROOT / ".cursor-plugin" / "plugin.json"
    if not cursor_path.is_file():
        errors.append("缺少 .cursor-plugin/plugin.json")
    else:
        try:
            cursor = json.loads(cursor_path.read_text(encoding="utf-8"))
            versions["cursor.plugin"] = cursor.get("version", "")
            if not isinstance(cursor.get("skills"), str) or cursor.get("skills") != "./skills/":
                errors.append(".cursor-plugin/plugin.json: skills 必须为目录字符串 './skills/'")
            elif not (ROOT / cursor["skills"]).resolve().is_dir():
                errors.append(f".cursor-plugin/plugin.json: skills 指向目录不存在 -> {cursor['skills']}")
            for key in ("name", "displayName", "description", "author", "license"):
                if not cursor.get(key):
                    errors.append(f".cursor-plugin/plugin.json: 缺少 {key}")
        except json.JSONDecodeError as exc:
            errors.append(f".cursor-plugin/plugin.json JSON 解析失败 -> {exc}")

    # 2d. .antigravity-plugin/plugin.json
    agy_path = ROOT / ".antigravity-plugin" / "plugin.json"
    if not agy_path.is_file():
        errors.append("缺少 .antigravity-plugin/plugin.json")
    else:
        try:
            agy = json.loads(agy_path.read_text(encoding="utf-8"))
            versions["antigravity.plugin"] = agy.get("version", "")
            if "skills" in agy:
                errors.append(".antigravity-plugin/plugin.json: 不应包含 skills 字段")
            if "logo" in agy:
                logo_val = agy.get("logo")
                if not isinstance(logo_val, str) or not (ROOT / logo_val).exists():
                    errors.append(f".antigravity-plugin/plugin.json: logo 引用不存在文件 -> {logo_val}")
            for key in ("name", "displayName", "description", "suggestedPrompts", "category"):
                if not agy.get(key):
                    errors.append(f".antigravity-plugin/plugin.json: 缺少 {key}")
        except json.JSONDecodeError as exc:
            errors.append(f".antigravity-plugin/plugin.json JSON 解析失败 -> {exc}")

    # Version consistency across manifests
    non_empty_versions = {v for v in versions.values() if v}
    if len(non_empty_versions) != 1 or any(not v for v in versions.values()):
        errors.append(f"插件清单版本号不一致或缺失：{versions}")

    # 3. Sync check for CORE_SKILLS in install.sh & $CoreSkills in install.ps1
    sh_path = ROOT / "scripts" / "install.sh"
    if sh_path.is_file():
        sh_text = sh_path.read_text(encoding="utf-8")
        m_sh = re.search(r"CORE_SKILLS=\((.*?)\)", sh_text, flags=re.DOTALL)
        if not m_sh:
            errors.append("scripts/install.sh 缺少 CORE_SKILLS 定义")
        else:
            sh_core = set(re.findall(r"[a-z0-9-]+", m_sh.group(1)))
            if sh_core != EXPECTED_CORE_BUNDLE:
                errors.append(
                    f"scripts/install.sh CORE_SKILLS 不一致：缺少 {sorted(EXPECTED_CORE_BUNDLE - sh_core)}，多余 {sorted(sh_core - EXPECTED_CORE_BUNDLE)}"
                )
    else:
        errors.append("缺少 scripts/install.sh")

    ps1_path = ROOT / "scripts" / "install.ps1"
    if ps1_path.is_file():
        ps1_text = ps1_path.read_text(encoding="utf-8")
        m_ps1 = re.search(r"\$CoreSkills\s*=\s*@\((.*?)\)", ps1_text, flags=re.DOTALL)
        if not m_ps1:
            errors.append("scripts/install.ps1 缺少 $CoreSkills 定义")
        else:
            ps1_core = set(re.findall(r"'([a-z0-9-]+)'", m_ps1.group(1)))
            if ps1_core != EXPECTED_CORE_BUNDLE:
                errors.append(
                    f"scripts/install.ps1 $CoreSkills 不一致：缺少 {sorted(EXPECTED_CORE_BUNDLE - ps1_core)}，多余 {sorted(ps1_core - EXPECTED_CORE_BUNDLE)}"
                )
    else:
        errors.append("缺少 scripts/install.ps1")


def main() -> int:
    errors: list[str] = []

    skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
    skill_names = {p.name for p in skill_dirs}

    if "references" in skill_names:
        errors.append("skills/ 下存在旧的裸 references/ 目录，应全部位于 writing-core/references/")

    expected_all = EXPECTED_USER_INVOKED | EXPECTED_MODEL_INVOKED
    missing = expected_all - skill_names
    extra = skill_names - expected_all
    if missing:
        errors.append(f"缺少预期 Skill 目录: {sorted(missing)}")
    if extra:
        errors.append(f"存在未登记 Skill 目录: {sorted(extra)}")

    referenced_targets: set[Path] = set()

    # 1. Validate SKILL.md frontmatter, invocation tiering & cross-client description guard
    for skill_dir in skill_dirs:
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"{skill_dir.name}: 缺少 SKILL.md")
            continue

        content = skill_md.read_text(encoding="utf-8")
        fm = parse_frontmatter(content)
        if not fm:
            errors.append(f"{skill_dir.name}/SKILL.md: 缺少合法 YAML frontmatter")
            continue

        if fm.get("name") != skill_dir.name:
            errors.append(
                f"{skill_dir.name}/SKILL.md: frontmatter name={fm.get('name')!r} 与目录名不一致"
            )
        desc = fm.get("description", "")
        if not desc:
            errors.append(f"{skill_dir.name}/SKILL.md: description 为空")

        if fm.get("package") != "inkbench":
            errors.append(
                f"{skill_dir.name}/SKILL.md: frontmatter 缺少 metadata.package: inkbench 包指纹"
                "（安装器据此安全识别自有副本，避免误删同名第三方目录）"
            )

        disabled = fm.get("disable-model-invocation", "").lower() == "true"
        if skill_dir.name in EXPECTED_USER_INVOKED:
            if not disabled:
                errors.append(f"{skill_dir.name}/SKILL.md: 应设置 disable-model-invocation: true")
            if not desc.startswith("仅在用户显式"):
                errors.append(
                    f"{skill_dir.name}/SKILL.md: user-invoked description 应以「仅在用户显式」开头作为跨客户端防误触双保险"
                )
            for banned in USER_DESCRIPTION_BANNED_PATTERNS:
                if banned in desc:
                    errors.append(
                        f"{skill_dir.name}/SKILL.md: user-invoked description 不应包含模型自判触发条件「{banned}」"
                    )
        if skill_dir.name in EXPECTED_MODEL_INVOKED and disabled:
            errors.append(f"{skill_dir.name}/SKILL.md: 不应设置 disable-model-invocation: true")

        for req_ref in REQUIRED_LINKAGES.get(skill_dir.name, []):
            if req_ref not in content:
                errors.append(f"{skill_dir.name}/SKILL.md: 缺少必连参考文件引用 {req_ref}")

        for section in REQUIRED_BODY_SECTIONS.get(skill_dir.name, ()):
            if section not in content:
                errors.append(f"{skill_dir.name}/SKILL.md: 缺少必要区块 {section!r}")

        if skill_dir.name == "writing-marketing":
            if "或 `不可承诺`" in content:
                errors.append(
                    "writing-marketing/SKILL.md: 不得把「不可承诺」写成五态断言之外的并列状态，应单列「不可承诺项」"
                )
            for token in ("对外成品正文", "发布前待补"):
                if token not in content:
                    errors.append(f"writing-marketing/SKILL.md: 缺少交付卫生约束 {token!r}")

        if skill_dir.name == "writing-format":
            if "--strict" not in content:
                errors.append("writing-format/SKILL.md: 应说明使用 check_format.py --strict 校验落盘产物")
            if "skills/writing-format/scripts/check_format.py" not in content:
                errors.append(
                    "writing-format/SKILL.md: 校验命令应从可执行的真实路径示例出发（skills/writing-format/scripts/check_format.py）"
                )
            if "无论最终在聊天内交付还是落盘" not in content:
                errors.append(
                    "writing-format/SKILL.md: 必须明确聊天内交付的 Markdown/HTML 也要运行 check_format.py --strict"
                )
            if "lint_typography.py" not in content:
                errors.append("writing-format/SKILL.md: 应引用 scripts/lint_typography.py 中文排版校验工具")

        if skill_dir.name == "writing-review" and "check_prose.py" not in content:
            errors.append("writing-review/SKILL.md: 应引用 scripts/check_prose.py 表达形状校验工具")

        if skill_dir.name in REVIEW_GATE_SKILLS:
            if "writing-review" not in content or "交付复审" not in content:
                errors.append(
                    f"{skill_dir.name}/SKILL.md: 内容生成/改写 Skill 必须声明 writing-review 交付复审门禁"
                )
            gate_idx = content.find("## 完成门禁")
            gate_section = content[gate_idx:] if gate_idx != -1 else ""
            if gate_idx == -1 or "writing-review" not in gate_section or "交付复审" not in gate_section:
                errors.append(
                    f"{skill_dir.name}/SKILL.md: 完成门禁区块必须包含 writing-review 交付复审检查"
                )
            for stale in STALE_REVIEW_PHRASES:
                if stale in content:
                    errors.append(
                        f"{skill_dir.name}/SKILL.md: 仍保留可跳过复审的旧表述 {stale!r}"
                    )

        if skill_dir.name in {"writing-review", "writing-core", "ask-inkbench"} and "交付复审" not in content:
            errors.append(
                f"{skill_dir.name}/SKILL.md: 必须包含交付复审（过审门禁）契约"
            )

        validate_openai_yaml(skill_dir, errors)

    # 2. Validate relative markdown links, dynamic orphan references & ban legacy paths
    for md_file in sorted(ROOT.rglob("*.md")):
        if any(part in SKIP_DIR_NAMES for part in md_file.relative_to(ROOT).parts):
            continue
        raw = md_file.read_text(encoding="utf-8")
        body = strip_inline_code(strip_code_blocks(raw))

        if "../references/" in body:
            errors.append(f"{md_file.relative_to(ROOT)}: 存在已废弃的 ../references/ 相对路径引用")

        if (
            "ask-cool-writing" in raw
            and md_file.name not in {"CHANGELOG.md", "clients.md"}
            and md_file.parent.name != "setup-inkbench"
        ):
            errors.append(f"{md_file.relative_to(ROOT)}: 仍残留旧路由名 ask-cool-writing")

        for match in re.finditer(r"\[[^\]]*\]\(([^)]*)\)", body):
            target = match.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:", "#")) or target.startswith("{"):
                continue
            target_path = target.split("#", 1)[0].strip()
            if not target_path:
                errors.append(f"{md_file.relative_to(ROOT)}: 存在空链接 []()")
                continue
            resolved = (md_file.parent / target_path).resolve()
            if not resolved.exists():
                errors.append(f"{md_file.relative_to(ROOT)}: 相对链接断链 -> {target}")
            elif md_file.name == "SKILL.md":
                referenced_targets.add(resolved)

    all_ref_files = sorted(
        p for skill_dir in skill_dirs if (skill_dir / "references").is_dir()
        for p in (skill_dir / "references").rglob("*.md")
    )
    for ref_file in all_ref_files:
        if ref_file.resolve() not in referenced_targets:
            errors.append(f"{ref_file.relative_to(ROOT)}: 孤儿参考文档，未被任何 SKILL.md 链接引用")

    # 3. Contract & terminology consistency checks
    artifact_doc = (SKILLS_DIR / "writing-core" / "references" / "artifact-contract.md").read_text(
        encoding="utf-8"
    )
    if "current_stage: professional" in artifact_doc:
        errors.append("artifact-contract.md: current_stage 仍错误使用了 professional")
    if "current_stage: content" not in artifact_doc:
        errors.append("artifact-contract.md: manifest 示例应使用 current_stage: content")
    if "package: inkbench" not in artifact_doc:
        errors.append("artifact-contract.md: manifest 示例应使用 package: inkbench")

    core_doc = (SKILLS_DIR / "writing-core" / "SKILL.md").read_text(encoding="utf-8")
    if "目标与范围边界（含非目标 / Out of Scope）" not in core_doc:
        errors.append("writing-core/SKILL.md: 核心词汇缺少「目标与范围边界（含非目标 / Out of Scope）」定义")

    prd_doc = (
        SKILLS_DIR / "writing-professional" / "references" / "prd-and-rfc.md"
    ).read_text(encoding="utf-8")
    if "非目标（Out of Scope）" not in prd_doc:
        errors.append("writing-professional/references/prd-and-rfc.md: 缺少标准术语「非目标（Out of Scope）」")

    narrative_doc = (
        SKILLS_DIR / "writing-core" / "references" / "narrative-materials.md"
    ).read_text(encoding="utf-8")
    if "材料冲突显式提示" not in narrative_doc:
        errors.append("writing-core/references/narrative-materials.md: 缺少「材料冲突显式提示」规则")

    workflow_doc = (
        SKILLS_DIR / "writing-core" / "references" / "workflow-contract.md"
    ).read_text(encoding="utf-8")
    for token in (
        "交付复审门禁（强制）",
        "修改后通过",
        "不通过",
        "未复审（用户显式豁免）",
        "未通过复审且未记录用户显式豁免前",
        "alt 文本",
    ):
        if token not in workflow_doc:
            errors.append(f"writing-core/references/workflow-contract.md: 缺少交付复审门禁契约 {token!r}")

    playbook_doc = (
        SKILLS_DIR / "writing-marketing" / "references" / "channel-playbooks.md"
    ).read_text(encoding="utf-8")
    if "缺证据标 `待核实`" in playbook_doc:
        errors.append("writing-marketing/references/channel-playbooks.md: 对外正文不得要求标注 `待核实`")
    if "发布前待补清单" not in playbook_doc:
        errors.append("writing-marketing/references/channel-playbooks.md: 缺少正文外「发布前待补清单」口径")

    conflict_doc = (
        SKILLS_DIR / "writing-core" / "references" / "conflict-resolution.md"
    ).read_text(encoding="utf-8")
    if "不得把 `待核实` 标记写进对外成品正文" not in conflict_doc:
        errors.append("writing-core/references/conflict-resolution.md: 缺少对外正文禁止保留 `待核实` 标记的规则")

    # Machine-readable stage / content_type values in skill docs
    for md_file in sorted(SKILLS_DIR.rglob("*.md")):
        for idx, line in enumerate(md_file.read_text(encoding="utf-8").splitlines(), start=1):
            match = re.match(r"^\s*(current_stage|stage|content_type):\s*[\"']?([^\s\"'#]+)", line)
            if not match:
                continue
            field, value = match.group(1), match.group(2).strip().rstrip(",")
            if value.startswith("{"):
                continue
            if field in {"current_stage", "stage"} and value not in ALLOWED_STAGES:
                errors.append(
                    f"{md_file.relative_to(ROOT)}:L{idx}: {field}={value!r} 不在允许的 stage 机器值集合"
                )
            if field == "content_type" and not re.fullmatch(r"[a-z][a-z0-9-]*", value):
                errors.append(
                    f"{md_file.relative_to(ROOT)}:L{idx}: content_type={value!r} 必须是英文小写机器值"
                )

    for md_file in sorted(SKILLS_DIR.rglob("*.md")):
        for idx, line in enumerate(md_file.read_text(encoding="utf-8").splitlines(), start=1):
            if "待确认" not in line:
                continue
            if "不用“待确认”替代" in line:
                continue
            errors.append(
                f"{md_file.relative_to(ROOT)}:L{idx}: 出现禁用漂移词「待确认」（事实缺口用「待核实」，拍板事项用「待决策项」）"
            )

    review_doc = (SKILLS_DIR / "writing-review" / "SKILL.md").read_text(encoding="utf-8")
    for token in ("保真自然化模式", "### 事实", "### 结构", "### 渠道适配", "### 表达", "### 交付"):
        if token not in review_doc:
            errors.append(f"writing-review/SKILL.md: 缺少必要契约区块或模式声明 {token!r}")

    # 4. Validate cross-client plugin manifests, installers & wordlist sync
    validate_manifests_and_installers(skill_names, errors)
    validate_wordlist_sync(errors)

    # 5. Validate eval JSON files
    eval_files = sorted(EVALS_DIR.glob("*.json"))
    total_evals = 0
    if not eval_files:
        errors.append("evals/ 下没有任何评测文件")
    seen_case_ids: set[str] = set()
    covered_skills: set[str] = set()
    negative_trigger_skills: set[str] = set()
    for eval_file in eval_files:
        try:
            payload = json.loads(eval_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{eval_file.name}: JSON 解析失败 -> {exc}")
            continue
        cases = payload.get("evals", [])
        if not cases:
            errors.append(f"{eval_file.name}: evals 列表为空")
        total_evals += len(cases)
        for case in cases:
            case_id = case.get("id")
            if not isinstance(case_id, str) or not case_id.strip():
                errors.append(f"{eval_file.name}: 存在缺少合法 id 的用例")
            elif case_id in seen_case_ids:
                errors.append(f"{eval_file.name} ({case_id}): 用例 id 重复")
            else:
                seen_case_ids.add(case_id)

            if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
                errors.append(f"{eval_file.name} ({case_id}): 缺少 prompt")
            assertions = case.get("assertions")
            if (
                not isinstance(assertions, list)
                or not assertions
                or not all(isinstance(item, str) and item.strip() for item in assertions)
            ):
                errors.append(f"{eval_file.name} ({case_id}): assertions 必须是非空字符串列表")
            else:
                eval_skill = case.get("expected_skill") or case.get("target_skill")
                if eval_skill in CONTENT_REVIEW_EVAL_SKILLS:
                    assertions_text = " ".join(assertions)
                    if "交付复审" not in assertions_text and "writing-review" not in assertions_text:
                        errors.append(
                            f"{eval_file.name} ({case_id}): 内容生成类用例断言未覆盖 writing-review 交付复审门禁"
                        )

            if "mode" in case and case["mode"] not in ALLOWED_EVAL_MODES:
                errors.append(
                    f"{eval_file.name} ({case_id}): mode={case['mode']!r} 不在允许集合 {sorted(ALLOWED_EVAL_MODES)}"
                )

            skill_name = case.get("skill_name")
            if skill_name:
                if skill_name not in skill_names:
                    errors.append(f"{eval_file.name} ({case_id}): skill_name={skill_name!r} 不存在")
                else:
                    covered_skills.add(skill_name)
            for field in ("target_skill", "expected_skill"):
                val = case.get(field)
                if val:
                    if val not in skill_names:
                        errors.append(f"{eval_file.name} ({case_id}): {field}={val!r} 不存在")
                    else:
                        covered_skills.add(val)
            for val in case.get("allowed_skills", []):
                if not isinstance(val, str) or val not in skill_names:
                    errors.append(
                        f"{eval_file.name} ({case_id}): allowed_skills 包含不存在的 {val!r}"
                    )
            must_not_trigger = case.get("must_not_trigger", [])
            if not isinstance(must_not_trigger, list):
                errors.append(f"{eval_file.name} ({case_id}): must_not_trigger 必须是列表")
                must_not_trigger = []
            for val in must_not_trigger:
                if not isinstance(val, str) or val not in skill_names:
                    errors.append(
                        f"{eval_file.name} ({case_id}): must_not_trigger 包含不存在的 Skill {val!r}"
                    )
                else:
                    negative_trigger_skills.add(val)
            for field in ("must_include", "must_include_any", "must_not_include", "expected_files", "forbidden_files"):
                if field in case and (
                    not isinstance(case[field], list)
                    or not all(isinstance(item, str) and item.strip() for item in case[field])
                ):
                    errors.append(f"{eval_file.name} ({case_id}): {field} 必须是非空字符串列表")

    expected_all = EXPECTED_USER_INVOKED | EXPECTED_MODEL_INVOKED
    uncovered = expected_all - covered_skills
    if uncovered:
        errors.append(f"评测集未覆盖以下 Skill（需至少一条 target/expected/skill_name 用例）：{sorted(uncovered)}")
    missing_negative = EXPECTED_USER_INVOKED - negative_trigger_skills
    if missing_negative:
        errors.append(f"缺少 user-invoked 零误触负向用例：{sorted(missing_negative)}")

    # Keep documented eval counts honest in README and RUBRIC
    for doc_path in (ROOT / "README.md", EVALS_DIR / "RUBRIC.md", ROOT / "CHANGELOG.md"):
        if not doc_path.is_file():
            continue
        doc_text = doc_path.read_text(encoding="utf-8")
        count_matches = re.findall(r"共\s*(\d+)\s*条用例", doc_text)
        if not count_matches:
            errors.append(f"{doc_path.relative_to(ROOT)}: 缺少“共 N 条用例”的评测数量声明")
        for count_text in count_matches:
            if int(count_text) != total_evals:
                errors.append(
                    f"{doc_path.relative_to(ROOT)}: 评测数量声明 {count_text} 与实际 {total_evals} 不一致"
                )

    readme_text = (ROOT / "README.md").read_text(encoding="utf-8")
    if f"（{len(skill_names)} 个）" not in readme_text:
        errors.append(f"README.md: Skill 数量声明应与实际 {len(skill_names)} 个一致")
    readme_en_text = (ROOT / "README.en.md").read_text(encoding="utf-8")
    if f"({len(skill_names)} Skills)" not in readme_en_text:
        errors.append(f"README.en.md: Skill 数量声明应与实际 {len(skill_names)} 个一致")
    en_count_matches = re.findall(r"(\d+)\s*cases\b", readme_en_text, flags=re.IGNORECASE)
    en_count_matches.extend(re.findall(r"(\d+)-case\b", readme_en_text, flags=re.IGNORECASE))
    if not en_count_matches:
        errors.append("README.en.md: 缺少“N cases / N-case”评测数量声明")
    for count_text in en_count_matches:
        if int(count_text) != total_evals:
            errors.append(
                f"README.en.md: 评测数量声明 {count_text} 与实际 {total_evals} 不一致"
            )

    if errors:
        print(f"[FAIL] 发现 {len(errors)} 个问题：")
        for item in errors:
            print(f"  - {item}")
        return 1

    print(
        f"[PASS] InkBench 校验通过：{len(skill_dirs)} 个 Skill"
        f"（{len(EXPECTED_MODEL_INVOKED)} model-invoked + {len(EXPECTED_USER_INVOKED)} user-invoked），"
        f"{len(all_ref_files)} 份参考文档零孤儿、零断链、插件清单/安装脚本与 {len(eval_files)} 份评测集（共 {total_evals} 例）均同步合法。"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
