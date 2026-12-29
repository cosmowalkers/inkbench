#!/usr/bin/env python3
"""Zero-dependency format validator for writing-format outputs (Markdown & single-file HTML)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def strip_frontmatter(text: str) -> tuple[str, int]:
    """Strip leading YAML frontmatter only when block looks like valid YAML key-value pairs."""
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", text, flags=re.DOTALL)
    if not match:
        return text, 0
    block_lines = [ln for ln in match.group(1).splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    if not block_lines or not any(re.match(r"^[A-Za-z0-9_.-]+\s*:", ln) for ln in block_lines):
        return text, 0
    consumed = match.group(0)
    return text[match.end() :], consumed.count("\n")


def strip_inline_code(line: str) -> str:
    """Remove CommonMark inline backtick spans (supports multi-backtick wrappers)."""
    return re.sub(r"(`+)(?!`)(?:(?!\1).)*?\1", "", line)


def check_markdown(text: str) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    body, line_offset = strip_frontmatter(text)
    lines = body.splitlines()
    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_start = 0
    prev_heading = 0

    for idx, line in enumerate(lines, start=line_offset + 1):
        # CommonMark: fenced code blocks allow at most 0-3 leading spaces
        fence_match = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence_match:
            marker, info = fence_match.group(1), fence_match.group(2).strip()
            if not in_fence:
                if marker[0] == "`" and "`" in info:
                    pass
                else:
                    in_fence = True
                    fence_char = marker[0]
                    fence_len = len(marker)
                    fence_start = idx
                    if not info:
                        warnings.append(f"L{idx}: 代码块未标注语言类型")
                    continue
            elif marker[0] == fence_char and len(marker) >= fence_len and not info:
                in_fence = False
                fence_char = ""
                fence_len = 0
                continue

        if in_fence:
            continue

        heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading_match:
            level = len(heading_match.group(1))
            if prev_heading > 0 and level > prev_heading + 1:
                errors.append(
                    f"L{idx}: 标题层级跳级（从 H{prev_heading} 直接跳到 H{level}）"
                )
            prev_heading = level

        cleaned = strip_inline_code(line)
        if re.search(r"\[[^\]]*\]\(\s*\)", cleaned):
            errors.append(f"L{idx}: 存在空链接目标 []()")

    if in_fence:
        errors.append(f"L{fence_start}: 代码块围栏未闭合")

    return errors, warnings


def _mask_preserving_newlines(pattern: str, text: str) -> str:
    return re.sub(
        pattern,
        lambda m: re.sub(r"[^\n]", " ", m.group(0)),
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )


def check_html(text: str) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if "<!doctype html>" not in text.lower():
        warnings.append("缺少 <!DOCTYPE html> 声明")

    # Mask HTML comments and <pre>/<code> example blocks while preserving line numbers
    live = _mask_preserving_newlines(r"<!--.*?-->", text)
    live = _mask_preserving_newlines(r"<pre\b[^>]*>.*?</pre>", live)
    live = _mask_preserving_newlines(r"<code\b[^>]*>.*?</code>", live)

    if not re.search(r'<meta[^>]+name=["\']viewport["\']', live, re.IGNORECASE):
        errors.append('缺少移动端 <meta name="viewport"> 标签')

    external_patterns = [
        (
            r'<link[^>]+href=["\'](?:https?:)?//[^"\']+["\']',
            "存在外部 CSS/字体链接",
        ),
        (
            r'<script[^>]+src=["\'](?:https?:)?//[^"\']+["\']',
            "存在外部 JS 脚本依赖",
        ),
        (
            r'@import\s+(?:url\(\s*)?["\']?(?:https?:)?//[^"\')\s]+',
            "CSS 中存在外部 @import 依赖",
        ),
        (
            r'url\(\s*["\']?(?:https?:)?//[^"\')\s]+',
            "CSS 中存在外部资源 url() 依赖",
        ),
    ]
    seen_hits: set[tuple[int, str]] = set()
    import_spans: list[tuple[int, int]] = []
    for pattern, message in external_patterns:
        for match in re.finditer(pattern, live, re.IGNORECASE):
            line_no = live[: match.start()].count("\n") + 1
            if "外部 @import" in message:
                import_spans.append((match.start(), match.end()))
            if message.startswith("CSS 中存在外部资源") and any(
                start <= match.start() < end for start, end in import_spans
            ):
                continue
            key = (line_no, message)
            if key not in seen_hits:
                seen_hits.add(key)
                errors.append(f"L{line_no}: {message}（违反单文件零外部依赖约束）")

    if not re.search(r"--[a-zA-Z0-9_-]+\s*:", live):
        warnings.append("未检测到 CSS 自定义语义变量（--var:）")

    # Inspect localStorage usage strictly inside <script> blocks (with JS comments stripped)
    scripts = re.findall(r"<script\b[^>]*>(.*?)</script>", live, flags=re.IGNORECASE | re.DOTALL)
    for script_body in scripts:
        js = re.sub(r"/\*.*?\*/", "", script_body, flags=re.DOTALL)
        js = re.sub(r"//[^\n]*", "", js)
        if "localStorage" in js and not re.search(r"\btry\s*\{", js):
            warnings.append("脚本使用了 localStorage，建议包裹在 try { ... } catch 中降级")
            break

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(
        description="校验 writing-format 生成的 Markdown 或单文件 HTML 产物。"
    )
    parser.add_argument("target", help="待校验的 .md / .html 文件路径")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出结果")
    args = parser.parse_args()

    path = Path(args.target)
    if not path.is_file():
        print(f"错误：文件不存在 -> {path}", file=sys.stderr)
        return 2

    text = path.read_text(encoding="utf-8")
    suffix = path.suffix.lower()

    if suffix in {".md", ".markdown"}:
        errors, warnings = check_markdown(text)
    elif suffix in {".html", ".htm"}:
        errors, warnings = check_html(text)
    else:
        print(f"错误：暂不支持的文件类型 {suffix}（支持 .md / .html）", file=sys.stderr)
        return 2

    result = {
        "file": str(path),
        "type": suffix.lstrip("."),
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        status = "PASS" if result["ok"] else "FAIL"
        print(f"[{status}] {path}")
        for err in errors:
            print(f"  ERROR: {err}")
        for warn in warnings:
            print(f"  WARN:  {warn}")
        if not errors and not warnings:
            print("  无格式与约束问题。")

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
