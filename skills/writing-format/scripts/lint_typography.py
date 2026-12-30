#!/usr/bin/env python3
"""Zero-dependency Chinese typography linter (盘古之白 / 标点 / 错词 / 数字单位).

Companion to writing-core/references/typography.md. Only touches visible prose:
frontmatter, fenced/inline code, URLs and link targets are masked. Deterministic
issues are fixable with --fix (preview with --diff); context-dependent issues are
warnings. --keep TEXT skips lines containing a project-specific term.
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

CJK = r"\u4e00-\u9fff"
SUPPORTED = {".md", ".markdown", ".txt", ".text"}
PLACEHOLDER = "\x00"  # non-space mask char so spacing checks don't see artificial spaces

TYPOS = {
    "阀值": "阈值", "布署": "部署", "反回": "返回", "回朔": "回溯",
    "做为": "作为", "embeding": "embedding", "提示工程学": "提示工程",
}
CASE_WORDS = {
    "javascript": "JavaScript", "typescript": "TypeScript", "nodejs": "Node.js",
    "github": "GitHub", "gitlab": "GitLab", "postgresql": "PostgreSQL",
    "python": "Python", "yaml": "YAML", "json": "JSON", "http": "HTTP",
    "jwt": "JWT",
}
UNIT_RE = re.compile(rf"(?<=[0-9])(GB|MB|KB|TB|ms|px)(?![A-Za-z])")


def mask_code(text: str) -> str:
    """Replace code/frontmatter/URLs/link-targets with spaces, preserving offsets/newlines."""
    def blank(m: re.Match) -> str:
        return re.sub(r"[^\n]", PLACEHOLDER, m.group(0))
    # frontmatter
    text = re.sub(r"\A---\r?\n.*?\r?\n---\r?\n?", blank, text, flags=re.DOTALL)
    # fenced code
    text = re.sub(r"^ {0,3}(`{3,}|~{3,}).*?^\s*\1\s*$", blank, text, flags=re.DOTALL | re.MULTILINE)
    # inline code
    text = re.sub(r"(`+)(?!`)(?:(?!\1).)*?\1", blank, text)
    # markdown link/image targets [text](target) -> mask target only
    text = re.sub(r"\]\([^)]*\)", lambda m: "](" + re.sub(r"[^\n]", PLACEHOLDER, m.group(0)[2:]), text)
    # bare URLs
    text = re.sub(r"https?://\S+", blank, text)
    # HTML tags
    text = re.sub(r"<[^>\n]+>", blank, text)
    return text


def _line_of(text: str, idx: int) -> int:
    return text.count("\n", 0, idx) + 1


def find_issues(original: str) -> list[dict]:
    masked = mask_code(original)
    issues: list[dict] = []

    def add(start: int, end: int, replacement: str | None, message: str, fixable: bool) -> None:
        issues.append({
            "line": _line_of(original, start),
            "start": start, "end": end,
            "replacement": replacement, "message": message, "fixable": fixable,
        })

    # 盘古之白：中文与英文/数字之间缺空格
    for m in re.finditer(rf"[{CJK}][A-Za-z0-9]", masked):
        add(m.start() + 1, m.start() + 1, " ", "中文与英文/数字之间缺半角空格", True)
    for m in re.finditer(rf"[A-Za-z0-9][{CJK}]", masked):
        add(m.start() + 1, m.start() + 1, " ", "英文/数字与中文之间缺半角空格", True)
    # 全角标点前后多余空格（不含行尾显式换行）
    for m in re.finditer(rf"[ \t]+([，。、；：？！）》」』])", masked):
        add(m.start(), m.end(), m.group(1), "全角标点前多余空格", True)
    for m in re.finditer(rf"([（《「『])[ \t]+", masked):
        add(m.start(), m.end(), m.group(1), "全角标点后多余空格", True)
    # 中文之间误用半角标点
    for m in re.finditer(rf"[{CJK}],[{CJK}]", masked):
        add(m.start(), m.end(), m.group(0)[0] + "，" + m.group(0)[2], "中文之间误用半角逗号", True)
    for m in re.finditer(rf"[{CJK}];[{CJK}]", masked):
        add(m.start(), m.end(), m.group(0)[0] + "；" + m.group(0)[2], "中文之间误用半角分号", True)
    for m in re.finditer(rf"[{CJK}]\?[{CJK}]", masked):
        add(m.start(), m.end(), m.group(0)[0] + "？" + m.group(0)[2], "中文之间误用半角问号", True)
    for m in re.finditer(rf"[{CJK}]![{CJK}]", masked):
        add(m.start(), m.end(), m.group(0)[0] + "！" + m.group(0)[2], "中文之间误用半角叹号", True)
    # 省略号 / 破折号形式
    for m in re.finditer(r"\.\.\.", masked):
        add(m.start(), m.end(), "……", "省略号应为 ……", True)
    for m in re.finditer(rf"[{CJK}]--[{CJK}]", masked):
        add(m.start(), m.end(), m.group(0)[0] + "——" + m.group(0)[3], "破折号应为 ——", True)
    # 正文数字范围统一用半角 ~，不用全角 ～
    for m in re.finditer(r"(?<=[0-9])～(?=[0-9])", masked):
        add(m.start(), m.end(), "~", "数字范围应使用半角 ~", True)
    # 高频错词
    for wrong, right in TYPOS.items():
        for m in re.finditer(re.escape(wrong), masked):
            add(m.start(), m.end(), right, f"错词 {wrong} → {right}", True)
    # 数字与单位之间缺空格（warning，不自动改）
    for m in UNIT_RE.finditer(masked):
        add(m.start(), m.end(), None, f"数字与单位 {m.group(1)} 之间建议留半角空格", False)
    # 术语大小写（warning，语境相关）
    for wrong, right in CASE_WORDS.items():
        for m in re.finditer(rf"(?<![A-Za-z.]){re.escape(wrong)}(?![A-Za-z])", masked):
            add(m.start(), m.end(), None, f"术语大小写建议 {wrong} → {right}（语境确认）", False)

    issues.sort(key=lambda x: x["start"])
    return issues


def apply_fixes(original: str, issues: list[dict], keep: list[str]) -> str:
    lines = original.splitlines(keepends=True)
    # compute line start offsets
    offsets = [0]
    for ln in lines:
        offsets.append(offsets[-1] + len(ln))
    kept_lines = set()
    for term in keep:
        for i, ln in enumerate(lines):
            if term in ln:
                kept_lines.add(i)
    edits = []
    for it in issues:
        if not it["fixable"] or it["replacement"] is None:
            continue
        line_idx = it["line"] - 1
        if line_idx in kept_lines:
            continue
        edits.append((it["start"], it["end"], it["replacement"]))
    # apply descending, skip overlaps
    result = original
    last_start = len(original) + 1
    for start, end, repl in sorted(edits, key=lambda e: e[0], reverse=True):
        if end > last_start:
            continue
        result = result[:start] + repl + result[end:]
        last_start = start
    return result


def lint_file(path: Path, keep: list[str]) -> tuple[list[dict], str]:
    original = path.read_text(encoding="utf-8-sig")
    issues = find_issues(original)
    if keep:
        lines = original.splitlines()
        issues = [it for it in issues if not any(t in lines[it["line"] - 1] for t in keep)]
    fixed = apply_fixes(original, issues, keep)
    return issues, fixed


def main() -> int:
    parser = argparse.ArgumentParser(description="中文排版校验（盘古之白/标点/错词/数字单位）。")
    parser.add_argument("targets", nargs="+", help=".md / .txt 文件或目录")
    parser.add_argument("--typography", action="store_true", help="兼容别名：本脚本默认即排版检查")
    parser.add_argument("--fix", action="store_true", help="修复确定项（写回文件）")
    parser.add_argument("--diff", action="store_true", help="与 --fix 一起预览差异，不写回")
    parser.add_argument("--keep", action="append", default=[], metavar="TEXT", help="跳过含该专名的行（可重复）")
    parser.add_argument("--json", action="store_true", help="JSON 输出")
    args = parser.parse_args()

    paths: list[Path] = []
    for raw in args.targets:
        p = Path(raw)
        if p.is_dir():
            paths.extend(sorted(
                x for x in p.rglob("*") if x.is_file() and x.suffix.lower() in SUPPORTED
                and not any(part in {".git", "node_modules", "writing-artifacts", "__pycache__"} for part in x.parts)
            ))
        elif p.is_file():
            paths.append(p)
        else:
            print(f"错误：文件不存在 -> {p}", file=sys.stderr)
            return 2
    if not paths:
        print("错误：没有可校验目标", file=sys.stderr)
        return 2

    total_issues = 0
    total_remaining = 0
    json_results = []
    for path in paths:
        try:
            issues, fixed = lint_file(path, args.keep)
        except (OSError, UnicodeDecodeError) as exc:
            print(f"错误：无法读取 {path}（{exc}）", file=sys.stderr)
            return 2
        total_issues += len(issues)
        if args.fix and not args.diff:
            total_remaining += sum(1 for it in issues if not it["fixable"])
        else:
            total_remaining += len(issues)
        original = path.read_text(encoding="utf-8-sig")
        if args.json:
            json_results.append({"file": str(path), "issues": [
                {k: v for k, v in it.items() if k not in ("start", "end", "replacement")} for it in issues
            ]})
        else:
            if issues:
                print(f"[{'FIX' if args.fix and not args.diff else 'WARN'}] {path}")
                for it in issues:
                    tag = "fixable" if it["fixable"] else "warning"
                    print(f"  L{it['line']} [{tag}]: {it['message']}")
            if args.fix or args.diff:
                if fixed != original:
                    if args.diff:
                        sys.stdout.writelines(difflib.unified_diff(
                            original.splitlines(keepends=True), fixed.splitlines(keepends=True),
                            fromfile=str(path), tofile=str(path) + " (fixed)",
                        ))
                    elif args.fix:
                        path.write_text(fixed, encoding="utf-8")
                        print(f"  已修复确定项 -> {path}")
                elif args.fix:
                    print(f"[OK] {path}（无可自动修复项）")
            elif not issues:
                print(f"[OK] {path}")

    if args.json:
        import json
        print(json.dumps({"total_issues": total_issues, "results": json_results}, ensure_ascii=False, indent=2))
    return 1 if total_remaining else 0


if __name__ == "__main__":
    raise SystemExit(main())
