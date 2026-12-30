#!/usr/bin/env python3
"""Read-only health check for InkBench installations and legacy writing routes."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "skills"
CLIENT_SKILL_DIRS = (
    ("claude", ".claude/skills"),
    ("codex", ".codex/skills"),
    ("cursor", ".cursor/skills"),
    ("antigravity", ".gemini/config/skills"),
    ("agents", ".agents/skills"),
    ("openclaw", ".openclaw/skills"),
    ("cc-switch", ".cc-switch/skills"),
)
LEGACY_ROUTE_FILES = (
    ".dsh/AGENTS.md",
    ".codex/AGENTS.md",
    ".claude/CLAUDE.md",
    ".agents/AGENTS.md",
)
LEGACY_SKILLS = (
    "shuorenhua",
    "tech-doc-style-chinese",
    "human-writing",
    "humanizer-zh",
    "pyramid-doc",
    "ask-cool-writing",
)
CORE_SKILLS = {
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
# A legacy name is only "negated" when a rejection verb directly governs it
# (e.g. 不再用 human-writing). Positive routing such as "统一改用 humanizer-zh"
# must still be flagged, so 改用/替换为/迁移为 are NOT blanket negations.
LEGACY_NEGATION_BEFORE_RE = re.compile(
    r"(不再|不要|不用|禁止|避免|别|切勿|移除|删除|卸载|停用|弃用)(使用|用|走|调用|触发|依赖)?\s*[`'\"]?\s*$"
)
INSTALL_MARKER = ".inkbench-install.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def tree_hashes(root: Path) -> dict[str, str]:
    hashes: dict[str, str] = {}
    if not root.is_dir():
        return hashes
    for path in sorted(root.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and ".git" not in path.parts:
            hashes[str(path.relative_to(root))] = sha256(path)
    return hashes


def diff_trees(source: Path, installed: Path) -> list[str]:
    src_hashes = tree_hashes(source)
    dst_hashes = tree_hashes(installed)
    problems: list[str] = []
    for rel, src_hash in src_hashes.items():
        dst_hash = dst_hashes.get(rel)
        if dst_hash is None:
            problems.append(f"缺少 {rel}")
        elif dst_hash != src_hash:
            problems.append(f"内容不同 {rel}")
    for rel in dst_hashes:
        if rel not in src_hashes:
            problems.append(f"多出 {rel}")
    return problems


def scan_installations(home: Path) -> list[dict]:
    records: list[dict] = []
    repo_skills = sorted(p for p in SKILLS_DIR.iterdir() if (p / "SKILL.md").is_file())
    all_names = {source.name for source in repo_skills}
    for client, rel in CLIENT_SKILL_DIRS:
        client_dir = home / rel
        if not client_dir.is_dir():
            continue
        present = {
            source.name
            for source in repo_skills
            if (client_dir / source.name).exists() or (client_dir / source.name).is_symlink()
        }
        if not present:
            continue
        # Prefer the installer's recorded bundle; fall back to a heuristic only when absent.
        expected = None
        marker = client_dir / INSTALL_MARKER
        if marker.is_file():
            try:
                marker_data = json.loads(marker.read_text(encoding="utf-8-sig"))
                bundle = marker_data.get("bundle") if isinstance(marker_data, dict) else None
                if bundle == "core":
                    expected = CORE_SKILLS
                elif bundle == "all":
                    expected = all_names
            except (OSError, UnicodeDecodeError, json.JSONDecodeError, AttributeError):
                expected = None
        if expected is None:
            expected = all_names if not present.issubset(CORE_SKILLS) else CORE_SKILLS
        for source in repo_skills:
            installed = client_dir / source.name
            record = {
                "client": client,
                "skill": source.name,
                "path": str(installed),
                "status": "missing" if source.name in expected else "not-installed",
                "is_symlink": installed.is_symlink(),
                "target": None,
                "diff": [],
            }
            if not installed.exists() and not installed.is_symlink():
                pass
            elif installed.is_symlink():
                target = Path(os.readlink(installed))
                if not target.is_absolute():
                    target = (installed.parent / target).resolve()
                record["target"] = str(target)
                if target.resolve() == source.resolve():
                    record["status"] = "ok"
                else:
                    diffs = diff_trees(source, target) if target.is_dir() else ["目标目录不存在"]
                    record["diff"] = diffs
                    record["status"] = "ok" if not diffs else "diff"
            elif installed.is_dir():
                diffs = diff_trees(source, installed)
                record["diff"] = diffs
                record["status"] = "ok" if not diffs else "diff"
            else:
                record["status"] = "diff"
                record["diff"] = ["目标不是目录或符号链接"]
            records.append(record)
    return records


def scan_legacy_routes(home: Path) -> list[dict]:
    candidates = [home / rel for rel in LEGACY_ROUTE_FILES]
    candidates.extend([ROOT / "AGENTS.md", ROOT / "CLAUDE.md"])
    findings: list[dict] = []
    for path in candidates:
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        matched_skills: set[str] = set()
        matched_lines: list[dict] = []
        for idx, line in enumerate(text.splitlines(), start=1):
            hits = []
            for name in LEGACY_SKILLS:
                pos = line.find(name)
                if pos == -1:
                    continue
                prefix = line[max(0, pos - 12):pos]
                if LEGACY_NEGATION_BEFORE_RE.search(prefix):
                    continue
                hits.append(name)
            if hits:
                matched_skills.update(hits)
                matched_lines.append({"line": idx, "skills": hits, "text": line.strip()[:160]})
        if matched_skills:
            findings.append(
                {"path": str(path), "skills": sorted(matched_skills), "lines": matched_lines}
            )
    return findings


def scan_legacy_residue(home: Path) -> list[dict]:
    """Report dangling legacy symlinks left in client skill dirs (broken old installs)."""
    residue: list[dict] = []
    for client, rel in CLIENT_SKILL_DIRS:
        client_dir = home / rel
        if not client_dir.is_dir():
            continue
        for name in LEGACY_SKILLS:
            path = client_dir / name
            if path.is_symlink() and not path.exists():
                residue.append({"client": client, "skill": name, "path": str(path), "target": os.readlink(path)})
    return residue


def scan_marker_issues(home: Path) -> list[dict]:
    """Report corrupt .inkbench-install.json markers or recorded mode vs disk drift."""
    issues: list[dict] = []
    repo_skills = sorted(p for p in SKILLS_DIR.iterdir() if (p / "SKILL.md").is_file())
    for client, rel in CLIENT_SKILL_DIRS:
        client_dir = home / rel
        if not client_dir.is_dir():
            continue
        marker = client_dir / INSTALL_MARKER
        if not marker.exists() and not marker.is_symlink():
            continue
        try:
            data = json.loads(marker.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            issues.append(
                {
                    "client": client,
                    "path": str(marker),
                    "kind": "corrupt_marker",
                    "detail": f".inkbench-install.json 损坏或无法解析（{exc}）",
                }
            )
            continue
        if not isinstance(data, dict):
            issues.append(
                {
                    "client": client,
                    "path": str(marker),
                    "kind": "corrupt_marker",
                    "detail": ".inkbench-install.json 顶层必须是 JSON 对象",
                }
            )
            continue

        recorded_mode = data.get("mode")
        if recorded_mode is not None and recorded_mode not in {"copy", "symlink"}:
            issues.append(
                {
                    "client": client,
                    "path": str(marker),
                    "kind": "corrupt_marker",
                    "detail": f".inkbench-install.json mode 字段无效：{recorded_mode!r}",
                }
            )
            continue

        if recorded_mode in {"copy", "symlink"}:
            drifted_skills: list[str] = []
            actual_modes: set[str] = set()
            for source in repo_skills:
                installed = client_dir / source.name
                if not installed.exists() and not installed.is_symlink():
                    continue
                actual = "symlink" if installed.is_symlink() else "copy"
                actual_modes.add(actual)
                if actual != recorded_mode:
                    drifted_skills.append(source.name)
            if drifted_skills:
                issues.append(
                    {
                        "client": client,
                        "path": str(marker),
                        "kind": "mode_drift",
                        "recorded_mode": recorded_mode,
                        "actual_modes": sorted(actual_modes),
                        "skills": drifted_skills,
                        "detail": (
                            f"安装方式漂移：记录 mode={recorded_mode!r}，"
                            f"实际为 {'/'.join(sorted(actual_modes))}（{len(drifted_skills)} 个 Skill）"
                        ),
                    }
                )
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description="InkBench 安装与旧写作路由健康检查（只读）")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="发现缺失、漂移或旧路由冲突时返回非 0 退出码（适合 CI/脚本）",
    )
    args = parser.parse_args()

    home = Path.home()
    installations = scan_installations(home)
    findings = scan_legacy_routes(home)
    residue = scan_legacy_residue(home)
    marker_issues = scan_marker_issues(home)
    installed_records = [r for r in installations if r["status"] != "missing"]
    diff_targets = {r["target"] for r in installations if r["status"] == "diff" and r["target"]}
    summary = {
        "clients_with_inkbench": sorted({r["client"] for r in installations if r["status"] != "missing"}),
        "installed_records": len(installed_records),
        "ok": sum(1 for r in installations if r["status"] == "ok"),
        "diff": sum(1 for r in installations if r["status"] == "diff"),
        "missing": sum(1 for r in installations if r["status"] == "missing"),
        "not_installed": sum(1 for r in installations if r["status"] == "not-installed"),
        "legacy_route_files": len(findings),
        "unique_diff_targets": len(diff_targets),
        "legacy_residue": len(residue),
        "marker_issues": len(marker_issues),
    }
    payload = {
        "home": str(home),
        "installations": installations,
        "legacy_routes": findings,
        "legacy_residue": residue,
        "marker_issues": marker_issues,
        "summary": summary,
    }

    has_issues = bool(summary["diff"] or summary["missing"] or findings or residue or marker_issues)

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"InkBench Doctor（只读）｜HOME={home}")
        if not installed_records:
            print("未在已支持的客户端目录中发现 InkBench 安装副本。")
        else:
            print(
                f"已发现客户端：{', '.join(summary['clients_with_inkbench'])}｜"
                f"OK={summary['ok']}，差异={summary['diff']}，缺失={summary['missing']}"
                f"，未安装（按 bundle 判定）={summary['not_installed']}"
            )
            for record in installations:
                if record["status"] in {"ok", "not-installed"}:
                    continue
                detail = f" ({'; '.join(record['diff'][:3])}{' ...' if len(record['diff']) > 3 else ''})" if record["diff"] else ""
                target = f" -> {record['target']}" if record["target"] else ""
                print(f"  [{record['status']}] {record['client']}/{record['skill']}{target}{detail}")
        if findings:
            print("\n[WARN] 检测到旧写作路由（可能截胡 InkBench 自然触发）：")
            for item in findings:
                print(f"  - {item['path']}: {', '.join(item['skills'])}")
                for line_info in item.get("lines", [])[:3]:
                    print(f"    L{line_info['line']}: {line_info['text']}")
            print("  参考 docs/clients.md 的「旧写作路由迁移」章节，由用户显式决定是否替换；本脚本不会修改任何文件。")
        else:
            print("未检测到旧写作路由冲突。")
        if residue:
            print("\n[WARN] 客户端目录存在悬空的旧写作 Skill 软链（建议清理）：")
            for item in residue:
                print(f"  - {item['client']}/{item['skill']} -> {item['target']}（目标不存在）")
        if marker_issues:
            print("\n[WARN] 安装标记（.inkbench-install.json）异常或安装方式漂移：")
            for item in marker_issues:
                print(f"  - [{item['client']}] {item['detail']} ({item['path']})")
            print("  建议重新运行 scripts/install.sh 或 install.ps1 同步安装记录（本脚本保持只读，不会修改文件）。")
        if summary["diff"] or summary["missing"]:
            print("\n提示：安装副本与仓库不一致时，请按当前托管方式重新安装或同步（例如运行 scripts/install.sh 或刷新 cc-switch 快照）。")

    if args.strict and has_issues:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
