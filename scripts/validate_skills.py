#!/usr/bin/env python3
"""Static integrity validator for the InkBench skill repository."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "skills"
EVALS_DIR = ROOT / "evals"

EXPECTED_USER_INVOKED = {
    "setup-inkbench",
    "ask-inkbench",
    "writing-brief",
    "writing-materials",
    "writing-structure",
    "writing-format",
    "writing-visual-brief",
}

EXPECTED_MODEL_INVOKED = {
    "writing-core",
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

        disabled = fm.get("disable-model-invocation", "").lower() == "true"
        if skill_dir.name in EXPECTED_USER_INVOKED:
            if not disabled:
                errors.append(f"{skill_dir.name}/SKILL.md: 应设置 disable-model-invocation: true")
            if not desc.startswith("仅在用户显式"):
                errors.append(
                    f"{skill_dir.name}/SKILL.md: user-invoked description 应以「仅在用户显式」开头作为跨客户端防误触双保险"
                )
        if skill_dir.name in EXPECTED_MODEL_INVOKED and disabled:
            errors.append(f"{skill_dir.name}/SKILL.md: 不应设置 disable-model-invocation: true")

        for req_ref in REQUIRED_LINKAGES.get(skill_dir.name, []):
            if req_ref not in content:
                errors.append(f"{skill_dir.name}/SKILL.md: 缺少必连参考文件引用 {req_ref}")

    # 2. Validate relative markdown links, dynamic orphan references & ban legacy paths
    for md_file in sorted(ROOT.rglob("*.md")):
        if any(part in SKIP_DIR_NAMES for part in md_file.relative_to(ROOT).parts):
            continue
        raw = md_file.read_text(encoding="utf-8")
        body = strip_inline_code(strip_code_blocks(raw))

        if "../references/" in body:
            errors.append(f"{md_file.relative_to(ROOT)}: 存在已废弃的 ../references/ 相对路径引用")

        if "ask-cool-writing" in raw and md_file.name not in {"CHANGELOG.md", "clients.md"}:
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

    # 4. Validate cross-client plugin manifests & installers
    validate_manifests_and_installers(skill_names, errors)

    # 5. Validate eval JSON files
    eval_files = sorted(EVALS_DIR.glob("*.json"))
    total_evals = 0
    if not eval_files:
        errors.append("evals/ 下没有任何评测文件")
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
            for field in ("target_skill", "expected_skill"):
                val = case.get(field)
                if val and val not in skill_names:
                    errors.append(f"{eval_file.name} ({case.get('id')}): {field}={val!r} 不存在")
            for val in case.get("allowed_skills", []):
                if val not in skill_names:
                    errors.append(
                        f"{eval_file.name} ({case.get('id')}): allowed_skills 包含不存在的 {val!r}"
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
