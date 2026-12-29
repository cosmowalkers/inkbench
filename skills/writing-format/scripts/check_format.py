#!/usr/bin/env python3
"""Zero-dependency format validator for writing-format outputs (Markdown & single-file HTML)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SUPPORTED_SUFFIXES = {".md", ".markdown", ".html", ".htm"}
RESOURCE_ATTRS = ("src", "srcset", "data", "data-src", "data-original", "poster", "xlink:href")
ALLOWED_URL_PREFIXES = ("data:", "#")
EXCLUDE_DIR_NAMES = {".git", ".hg", ".svn", "node_modules", "writing-artifacts", "__pycache__", ".venv"}
LINK_RESOURCE_RELS = {
    "stylesheet",
    "preload",
    "prefetch",
    "modulepreload",
    "icon",
    "shortcut",
    "apple-touch-icon",
    "manifest",
    "mask-icon",
}


def strip_frontmatter(text: str) -> tuple[str, int]:
    """Strip leading YAML frontmatter only when block looks like valid YAML key-value pairs."""
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", text, flags=re.DOTALL)
    if not match:
        return text, 0
    block_lines = [
        ln for ln in match.group(1).splitlines() if ln.strip() and not ln.lstrip().startswith("#")
    ]
    if not block_lines or not any(re.match(r"^[A-Za-z0-9_.-]+\s*:", ln) for ln in block_lines):
        return text, 0
    consumed = match.group(0)
    return text[match.end() :], consumed.count("\n")


def strip_inline_code(line: str) -> str:
    """Remove CommonMark inline backtick spans (supports multi-backtick wrappers)."""
    return re.sub(r"(`+)(?!`)(?:(?!\1).)*?\1", "", line)


def _mask_preserving_newlines(pattern: str, text: str) -> str:
    return re.sub(
        pattern,
        lambda m: re.sub(r"[^\n]", " ", m.group(0)),
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )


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
            if prev_heading == 0 and level > 1:
                warnings.append(f"L{idx}: 首个标题为 H{level}，建议从 H1 开始")
            if prev_heading > 0 and level > prev_heading + 1:
                errors.append(f"L{idx}: 标题层级跳级（从 H{prev_heading} 直接跳到 H{level}）")
            prev_heading = level

        cleaned = strip_inline_code(line)
        if re.search(r"\[[^\]]*\]\(\s*\)", cleaned):
            errors.append(f"L{idx}: 存在空链接目标 []()")
        if re.search(r"\[[^\]]*\]\(\s*<\s*>\s*\)", cleaned):
            errors.append(f"L{idx}: 存在空链接目标 [](<>)")
        if re.search(r"\[[^\]]*\]\[\s*\]", cleaned):
            errors.append(f"L{idx}: 存在空引用链接 [][]")
        ref_def = re.match(r"^ {0,3}\[([^\]]+)\]:\s*(.*)$", line)
        if ref_def and ref_def.group(2).strip() in ("", "<>"):
            errors.append(f"L{idx}: 引用链接定义为空 [{ref_def.group(1)}]:")

    if in_fence:
        errors.append(f"L{fence_start}: 代码块围栏未闭合")

    return errors, warnings


def _mask_js(script: str) -> str:
    """Mask JS comments and string/template contents while preserving offsets and newlines."""
    chars = list(script)
    result = chars.copy()
    length = len(chars)

    def mask(start: int, end: int) -> None:
        for pos in range(start, end):
            if result[pos] != "\n":
                result[pos] = " "

    idx = 0
    while idx < length:
        ch = chars[idx]
        nxt = chars[idx + 1] if idx + 1 < length else ""
        if ch == "/" and nxt == "/":
            end = idx + 2
            while end < length and chars[end] not in "\r\n":
                end += 1
            mask(idx, end)
            idx = end
        elif ch == "/" and nxt == "*":
            end = idx + 2
            while end + 1 < length and not (chars[end] == "*" and chars[end + 1] == "/"):
                end += 1
            end = min(length, end + 2)
            mask(idx, end)
            idx = end
        elif ch in ("'", '"', "`"):
            quote = ch
            end = idx + 1
            while end < length:
                if chars[end] == "\\":
                    end += 2
                    continue
                if chars[end] == quote:
                    break
                end += 1
            end = min(length, end + 1)
            mask(idx, end)
            idx = end
        else:
            idx += 1
    return "".join(result)


def _mask_tag_bodies(text: str) -> str:
    def replace(match: re.Match) -> str:
        body = re.sub(r"[^\n]", " ", match.group(2))
        return match.group(1) + body + match.group(3)

    text = re.sub(r"(<script\b[^>]*>)(.*?)(</script>)", replace, text, flags=re.IGNORECASE | re.DOTALL)
    return re.sub(
        r"(<style\b[^>]*>)(.*?)(</style>)", replace, text, flags=re.IGNORECASE | re.DOTALL
    )


def _match_brace(js: str, start: int) -> int | None:
    """`start` is just after an opening '{'; return index just after the matching '}'."""
    depth = 1
    idx = start
    while idx < len(js) and depth > 0:
        ch = js[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        idx += 1
    return idx if depth == 0 else None


def _try_catch_ranges(js: str) -> list[tuple[int, int]]:
    """Protected ranges cover try, catch AND finally bodies (a fallback call in catch is legal)."""
    ranges: list[tuple[int, int]] = []
    for match in re.finditer(r"\btry\s*\{", js):
        start = match.end()
        end = _match_brace(js, start)
        if end is None:
            continue
        ranges.append((start, end - 1))
        idx = end
        m = re.match(r"\s*catch\s*(?:\([^)]*\))?\s*\{", js[idx:])
        if m:
            cstart = idx + m.end()
            cend = _match_brace(js, cstart)
            if cend is not None:
                ranges.append((cstart, cend - 1))
                idx = cend
        m = re.match(r"\s*finally\s*\{", js[idx:])
        if m:
            fstart = idx + m.end()
            fend = _match_brace(js, fstart)
            if fend is not None:
                ranges.append((fstart, fend - 1))
    return ranges


def _url_is_self_contained(value: str) -> bool:
    value = value.strip()
    if not value:
        return True
    low = value.lower()
    return low.startswith(ALLOWED_URL_PREFIXES) or low.startswith("about:")


def _check_css_urls(css: str, errors: list[str], line_base: int) -> None:
    seen: set[tuple[int, str]] = set()

    def add(idx: int, message: str) -> None:
        line_no = line_base + css.count("\n", 0, idx)
        key = (line_no, message)
        if key not in seen:
            seen.add(key)
            errors.append(f"L{line_no}: {message}")

    for match in re.finditer(r"@import\s+(?:url\()?\s*['\"]?([^'\")\s;]+)", css, flags=re.IGNORECASE):
        value = match.group(1)
        if not _url_is_self_contained(value):
            add(match.start(), f"存在外部/相对 CSS @import 依赖：{value}")
    for match in re.finditer(r"url\(\s*(['\"]?)([^'\")]+)\1\s*\)", css, flags=re.IGNORECASE):
        value = match.group(2).strip()
        if value and not _url_is_self_contained(value):
            add(match.start(), f"存在外部/相对 CSS url() 资源依赖：{value}")


def _iter_attrs(attr_text: str) -> list[tuple[str, str, int]]:
    attrs: list[tuple[str, str, int]] = []
    for match in re.finditer(
        r"([A-Za-z_:][-A-Za-z0-9_:.]*)\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))",
        attr_text,
    ):
        value = match.group(2) if match.group(2) is not None else (
            match.group(3) if match.group(3) is not None else match.group(4)
        )
        attrs.append((match.group(1).lower(), value or "", match.start()))
    return attrs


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

    seen: set[tuple[int, str]] = set()

    def add_error(idx: int, message: str) -> None:
        line_no = live.count("\n", 0, idx) + 1
        key = (line_no, message)
        if key not in seen:
            seen.add(key)
            errors.append(f"L{line_no}: {message}")

    # Inspect resource-loading tags/attributes (external CDN and relative local files both break single-file)
    live_tags = _mask_tag_bodies(live)
    for tag_match in re.finditer(r"<([A-Za-z][\w:-]*)\b((?:[^>\"']|\"[^\"]*\"|'[^']*')*)>", live_tags):
        tag = tag_match.group(1).lower()
        attr_text = tag_match.group(2)
        attrs = _iter_attrs(attr_text)
        attr_map = {name: (value, pos) for name, value, pos in attrs}
        # Inline style url() must be checked on EVERY tag, not only resource tags.
        if "style" in attr_map:
            style_value, style_pos = attr_map["style"]
            for url_match in re.finditer(
                r"url\(\s*(['\"]?)([^'\")]+)\1\s*\)", style_value, flags=re.IGNORECASE
            ):
                resource = url_match.group(2).strip()
                if resource and not _url_is_self_contained(resource):
                    add_error(
                        tag_match.start(2) + style_pos,
                        f"存在外部/相对内联样式资源依赖：{resource}",
                    )
        if tag == "link":
            rel = attr_map.get("rel", ("", 0))[0].lower().split()
            if "href" in attr_map and (not rel or any(r in LINK_RESOURCE_RELS for r in rel)):
                value, pos = attr_map["href"]
                if not _url_is_self_contained(value):
                    add_error(
                        tag_match.start(2) + pos,
                        f"存在外部/相对 CSS/字体资源链接（<link href={value!r}>，违反单文件零外部依赖约束）",
                    )
            continue
        if tag == "base":
            if "href" in attr_map and not _url_is_self_contained(attr_map["href"][0]):
                add_error(tag_match.start(2), "存在 <base href> 外部路径依赖")
            continue
        if tag in {
            "script",
            "img",
            "source",
            "iframe",
            "video",
            "audio",
            "embed",
            "track",
            "input",
            "object",
            "image",
            "use",
            "feimage",
        }:
            href_attr = ("href",) if tag in {"script", "image", "use", "feimage"} else ()
            for attr in RESOURCE_ATTRS + href_attr:
                if attr not in attr_map:
                    continue
                value, pos = attr_map[attr]
                if attr == "srcset":
                    if value.strip().lower().startswith("data:"):
                        continue
                    candidates = [part.strip().split()[0] for part in value.split(",") if part.strip()]
                    bad = [item for item in candidates if not _url_is_self_contained(item)]
                    if bad:
                        add_error(
                            tag_match.start(2) + pos,
                            f"存在外部/相对资源引用（<{tag} srcset={bad[0]!r}>，违反单文件零外部依赖约束）",
                        )
                elif value and not _url_is_self_contained(value):
                    add_error(
                        tag_match.start(2) + pos,
                        f"存在外部/相对资源引用（<{tag} {attr}={value!r}>，违反单文件零外部依赖约束）",
                    )

    # Inspect <style> blocks for @import / url() dependencies
    for style_match in re.finditer(r"<style\b[^>]*>(.*?)</style>", live, flags=re.IGNORECASE | re.DOTALL):
        _check_css_urls(
            style_match.group(1),
            errors,
            line_base=live.count("\n", 0, style_match.start(1)) + 1,
        )

    # CSS custom properties and theme adaptation
    if not re.search(r"--[a-zA-Z0-9_-]+\s*:", live):
        warnings.append("未检测到 CSS 自定义语义变量（--var:）")
    if "prefers-color-scheme" not in live and "data-theme" not in live:
        warnings.append("未检测到深浅主题适配（prefers-color-scheme 或 data-theme）")

    # Minimum font size on explicit px declarations
    for fs_match in re.finditer(r"font-size\s*:\s*([0-9]+(?:\.[0-9]+)?)px", live, flags=re.IGNORECASE):
        if float(fs_match.group(1)) < 12:
            line_no = live.count("\n", 0, fs_match.start()) + 1
            warnings.append(f"L{line_no}: 存在小于 12px 的字号声明（{fs_match.group(0)}）")
    # font shorthand (font: ... <size>px ...) and relative/absolute units (heuristic, 16px base / 1pt=4/3px)
    for fs_match in re.finditer(r"\bfont\s*:\s*[^;{}]*?([0-9]+(?:\.[0-9]+)?)px", live, flags=re.IGNORECASE):
        if float(fs_match.group(1)) < 12:
            line_no = live.count("\n", 0, fs_match.start()) + 1
            warnings.append(f"L{line_no}: font 简写含小于 12px 的字号（{fs_match.group(1)}px）")
    for fs_match in re.finditer(r"font-size\s*:\s*([0-9]+(?:\.[0-9]+)?)pt\b", live, flags=re.IGNORECASE):
        if float(fs_match.group(1)) * 4 / 3 < 12:
            line_no = live.count("\n", 0, fs_match.start()) + 1
            warnings.append(f"L{line_no}: 存在小于 12px（约 9pt）的字号声明（{fs_match.group(0)}）")
    for fs_match in re.finditer(r"font-size\s*:\s*([0-9]+(?:\.[0-9]+)?)(rem|em)\b", live, flags=re.IGNORECASE):
        if float(fs_match.group(1)) * 16 < 12:
            line_no = live.count("\n", 0, fs_match.start()) + 1
            warnings.append(f"L{line_no}: 字号 {fs_match.group(1)}{fs_match.group(2)} 按 16px 基准小于 12px（需人工确认基准）")

    # Inspect localStorage usage strictly inside <script> blocks (comments stripped, brace-aware try/catch)
    scripts = re.finditer(r"<script\b[^>]*>(.*?)</script>", live, flags=re.IGNORECASE | re.DOTALL)
    for script_match in scripts:
        js = _mask_js(script_match.group(1))
        if "localStorage" not in js:
            continue
        ranges = _try_catch_ranges(js)
        for match in re.finditer(r"localStorage", js):
            if not any(start <= match.start() < end for start, end in ranges):
                line_no = live.count("\n", 0, script_match.start(1) + match.start()) + 1
                errors.append(f"L{line_no}: localStorage 调用未包裹在 try {{ ... }} catch 降级块中")
                break

    return errors, warnings


def _run_checker(path: Path, strict: bool) -> dict:
    text = path.read_text(encoding="utf-8-sig")
    suffix = path.suffix.lower()
    if suffix in {".md", ".markdown"}:
        errors, warnings = check_markdown(text)
    else:
        errors, warnings = check_html(text)
    ok = len(errors) == 0 and (not strict or len(warnings) == 0)
    return {
        "file": str(path),
        "type": suffix.lstrip("."),
        "ok": ok,
        "strict": strict,
        "errors": errors,
        "warnings": warnings,
    }


def collect_targets(raw_paths: list[str]) -> tuple[list[Path], list[str]]:
    targets: list[Path] = []
    problems: list[str] = []
    for raw in raw_paths:
        path = Path(raw)
        if path.is_dir():
            found = sorted(
                p for p in path.rglob("*")
                if p.is_file() and p.suffix.lower() in SUPPORTED_SUFFIXES
                and not any(part in EXCLUDE_DIR_NAMES for part in p.parts)
            )
            if not found:
                problems.append(f"目录中没有可校验的 Markdown/HTML 文件 -> {path}")
            targets.extend(found)
        elif path.is_file():
            if path.suffix.lower() not in SUPPORTED_SUFFIXES:
                problems.append(f"暂不支持的文件类型 {path.suffix}（支持 .md / .html）-> {path}")
            else:
                targets.append(path)
        else:
            problems.append(f"文件或目录不存在 -> {path}")
    deduped: list[Path] = []
    seen: set[Path] = set()
    for item in targets:
        resolved = item.resolve()
        if resolved not in seen:
            seen.add(resolved)
            deduped.append(item)
    return deduped, problems


def main() -> int:
    parser = argparse.ArgumentParser(
        description="校验 writing-format 生成的 Markdown 或单文件 HTML 产物。"
    )
    parser.add_argument("targets", nargs="+", help="待校验的 .md / .html 文件或目录路径")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出结果")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="严格模式：任何 warning 也视为失败（返回非 0 退出码）",
    )
    args = parser.parse_args()

    targets, problems = collect_targets(args.targets)
    if problems:
        for problem in problems:
            print(f"错误：{problem}", file=sys.stderr)
        return 2
    if not targets:
        print("错误：没有可校验的目标文件", file=sys.stderr)
        return 2

    results: list[dict] = []
    for path in targets:
        try:
            results.append(_run_checker(path, args.strict))
        except (OSError, UnicodeDecodeError) as exc:
            print(f"错误：无法读取 {path}（{exc}）", file=sys.stderr)
            return 2

    single = len(results) == 1 and len(args.targets) == 1 and Path(args.targets[0]).is_file()
    if single:
        result = results[0]
        result["problems"] = problems
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            status = "PASS" if result["ok"] else "FAIL"
            print(f"[{status}] {result['file']}")
            for err in result["errors"]:
                print(f"  ERROR: {err}")
            for warn in result["warnings"]:
                print(f"  WARN:  {warn}")
            if result["ok"] and not result["errors"] and not result["warnings"]:
                print("  无格式与约束问题。")
            elif result["ok"] and args.strict:
                print("  无错误。")
        return 0 if result["ok"] else 1

    aggregate_ok = all(r["ok"] for r in results)
    payload = {
        "ok": aggregate_ok,
        "strict": args.strict,
        "problems": problems,
        "results": results,
        "errors": [f"{r['file']}: {e}" for r in results for e in r["errors"]],
        "warnings": [f"{r['file']}: {w}" for r in results for w in r["warnings"]],
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for result in results:
            status = "PASS" if result["ok"] else "FAIL"
            print(f"[{status}] {result['file']}")
            for err in result["errors"]:
                print(f"  ERROR: {err}")
            for warn in result["warnings"]:
                print(f"  WARN:  {warn}")
        for problem in problems:
            print(f"  WARN:  {problem}")
    return 0 if aggregate_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
