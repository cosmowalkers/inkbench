#!/usr/bin/env python3
"""Zero-dependency Chinese prose shape checker for the writing-review delivery gate.

Detects model-style "plastic" prose shapes. It only reports shape; it cannot judge
whether a piece has a real human voice. Context-dependent hits are WARNINGs that a
human must judge against the material and speaking position; near-universal slop
moves are ERRORs. `--strict` turns warnings into failures (mirrors check_format.py).

Design borrowed from the "ban the rhetorical move, not the literal string" principle:
patterns target moves (翻案腔 / 名词化 / 套话开头收尾 / 洞察路标), and a two-tier word
list separates hard jargon from context-dependent terms. Tech/professional prose may
legitimately hit some warnings (e.g. 破折号、技术链路、控制闭环); those stay warnings.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SUPPORTED_SUFFIXES = {".md", ".markdown", ".txt", ".text"}

# --- ERROR: near-universal plastic moves -------------------------------------

# 套话开头（句首）
OPENERS = [
    re.compile(r"(?:^|[。！？\n])\s*在当今[^，。！？\n]{0,16}(?:时代|社会|世界|背景|浪潮|形势|环境)"),
    re.compile(r"(?:^|[。！？\n])\s*在这个[^，。！？\n]{0,16}的(?:时代|年代)"),
    re.compile(r"(?:^|[。！？\n])\s*在[^，。！？\n]{0,16}(?:浪潮|背景|形势|大环境)下"),
    re.compile(r"(?:^|[。！？\n])\s*随着[^，。！？\n]{0,20}(?:的)?(?:不断|快速|高速|蓬勃)?发展"),
    re.compile(r"(?:^|[。！？\n])\s*众所周知"),
]
# 号召 / 升华收尾
CLOSERS = [
    re.compile(r"让我们[^。！？\n]{0,20}吧"),
    re.compile(r"拭目以待|期待更多可能|未来可期"),
    re.compile(r"标志着[^。！？\n]{0,16}(?:新时代|新篇章|新纪元)"),
    re.compile(r"奠定了坚实基础|彰显了[^。！？\n]{0,16}(?:不懈追求|持续追求|坚定决心)"),
]
# 动词名词化（把动作包装成名词短语）
NOMINALIZATIONS = [
    re.compile(r"进行(?:了|一次|一场|着)[^。，！？；、\n]{0,8}(?:调整|优化|升级|分析|讨论|沟通|梳理|复盘|迭代|探索|尝试|思考|规划|布局)"),
    re.compile(r"实现了[^。，！？；、\n]{0,14}的[^。，！？；、\n]{0,6}(?:提升|增长|突破|转变|跃升|落地)"),
    re.compile(r"完成了对[^。，！？；、\n]{0,16}的"),
    re.compile(r"起到了[^。，！？；、\n]{0,12}的作用"),
    re.compile(r"具有[^。，！？；、\n]{0,10}(?:意义|价值)"),
]
# 硬禁黑话（几乎总是给普通事情抬价，无具体业务定义时应改写）
HARD_JARGON = [
    "赋能", "抓手", "拉通", "底层逻辑", "顶层设计", "认知跃迁", "价值释放",
    "能力建设", "降本增效", "内容矩阵", "全链路", "组合拳", "打开想象空间",
    "结构性机会", "关键命题", "深层逻辑", "技术底座", "公共底座", "技术主权",
    "认知增量", "迭代闭环", "商业闭环", "价值闭环", "能力沉淀",
]

# --- WARNING: context-dependent shapes (human judges) ------------------------

# 翻案腔：先立读者并没有的误解再推翻抬价。合法纠正真实误解时保留，故为 WARNING。
REVERSAL = [
    re.compile(r"(?:并)?不是[^。！？\n]{0,90}而是"),
    re.compile(r"不(?:仅仅|仅|只|单)是[^。！？\n]{0,90}而是"),
    re.compile(r"并非[^。！？\n]{0,90}而是"),
    re.compile(r"不在于[^。！？\n]{0,90}而在于"),
    re.compile(r"与其说[^。！？\n]{0,90}(?:不如|毋宁|倒不如)"),
    re.compile(r"表面(?:上)?[^。！？\n]{0,90}(?:其实|实际|实则)"),
    re.compile(r"看似[^。！？\n]{0,90}(?:其实|实际|实则)"),
    re.compile(r"(?:总|一直|曾|都)?以为[^！？\n]{2,60}?(?:其实|才发现|才明白|才知道|后来才)"),
    re.compile(r"回头(?:看|一看)?才(?:发现|明白|知道)"),
    re.compile(r"答案(?:是否定的|恰恰相反)|恰恰相反"),
    re.compile(r"[^，。！？\n]{1,12}不重要，(?:重要|要紧)的是"),
]
# 洞察路标 / 摘要路标
SIGNPOSTS = [
    "更微妙的是", "还有一层", "只说对了一半", "值得注意的是", "需要指出的是",
    "从某种意义上说", "总而言之", "综上所述", "更深一层", "真正的问题",
]
# 语境词：本义合法（化学沉淀/排版对齐/控制闭环/技术链路），抬价时改写
CONTEXT_WORDS = [
    "沉淀", "颗粒度", "对齐", "协同", "链路", "生态位", "心智", "范式",
    "方法论", "核心变量", "打法", "想象空间", "闭环", "赛道", "势能", "兜底", "收口", "透传",
]
# 模型偏爱抒情词给抽象概念穿衣（写具体事物时是好词）
LYRICAL = [
    "安放", "抵达", "微光", "褶皱", "丰盈", "滚烫", "轻盈", "赤裸", "剥开",
]


def mask_code(text: str) -> str:
    """Mask fenced/inline code, URLs and machine literals, preserving newlines/offsets."""
    def blank(m: re.Match) -> str:
        return re.sub(r"[^\n]", " ", m.group(0))
    text = re.sub(r"```.*?```", blank, text, flags=re.DOTALL)
    text = re.sub(r"~~~.*?~~~", blank, text, flags=re.DOTALL)
    text = re.sub(r"`[^`\n]*`", blank, text)
    text = re.sub(r"https?://\S+", blank, text)
    return text


def _line_of(text: str, idx: int) -> int:
    return text.count("\n", 0, idx) + 1


def check_prose(text: str) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    # Mask frontmatter in place (preserve offsets) so reported line numbers match the source.
    body = re.sub(
        r"\A---\r?\n.*?\r?\n---\r?\n?",
        lambda m: re.sub(r"[^\n]", " ", m.group(0)),
        text,
        flags=re.DOTALL,
    )
    body = mask_code(body)
    # Mask quoted spans: words being discussed/quoted (e.g. a banned-word list or
    # dialogue) are not the author's own plastic prose.
    body = re.sub(
        r"“[^”\n]*”|「[^」\n]*」|『[^』\n]*』",
        lambda m: re.sub(r"[^\n]", " ", m.group(0)),
        body,
    )

    seen: set[tuple[str, int, str]] = set()

    def add(bucket: list[str], kind: str, idx: int, label: str, snippet: str) -> None:
        # Anchor the line at the first meaningful char, not a leading newline/punct
        # captured by the pattern (e.g. openers anchor on the preceding sentence end).
        lead = len(snippet) - len(snippet.lstrip("\n\r \t。！？；，、"))
        line = _line_of(text, idx + lead)
        key = (kind, line, label)
        if key in seen:
            return
        seen.add(key)
        bucket.append(f"L{line}: {label}（{snippet.strip()[:40]}）")

    for pat in OPENERS:
        for m in pat.finditer(body):
            add(errors, "e", m.start(), "套话开头", m.group(0))
    for pat in CLOSERS:
        for m in pat.finditer(body):
            add(errors, "e", m.start(), "号召/升华收尾", m.group(0))
    for pat in NOMINALIZATIONS:
        for m in pat.finditer(body):
            add(errors, "e", m.start(), "动词名词化", m.group(0))
    for word in HARD_JARGON:
        for m in re.finditer(re.escape(word), body):
            add(errors, "e", m.start(), "硬禁黑话", word)

    for pat in REVERSAL:
        for m in pat.finditer(body):
            add(warnings, "w", m.start(), "翻案腔（立假误解抬价；合法纠正可保留）", m.group(0))
    for word in SIGNPOSTS:
        for m in re.finditer(re.escape(word), body):
            add(warnings, "w", m.start(), "洞察/摘要路标", word)
    for word in CONTEXT_WORDS:
        for m in re.finditer(re.escape(word), body):
            add(warnings, "w", m.start(), "语境词（本义合法，抬价时改写）", word)
    for word in LYRICAL:
        for m in re.finditer(re.escape(word), body):
            add(warnings, "w", m.start(), "抒情词给抽象穿衣（写具体事物时保留）", word)
    for m in re.finditer(r"——|—|–", body):
        add(warnings, "w", m.start(), "破折号（技术/专业稿可合法使用）", m.group(0))

    return errors, warnings


def _run(path: Path, strict: bool) -> dict:
    text = path.read_text(encoding="utf-8-sig")
    errors, warnings = check_prose(text)
    ok = not errors and (not strict or not warnings)
    return {
        "file": str(path),
        "ok": ok,
        "strict": strict,
        "errors": errors,
        "warnings": warnings,
    }


def collect_targets(raw_paths: list[str]) -> tuple[list[Path], list[str]]:
    targets: list[Path] = []
    problems: list[str] = []
    exclude = {".git", "node_modules", "writing-artifacts", "__pycache__", ".venv"}
    for raw in raw_paths:
        path = Path(raw)
        if path.is_dir():
            found = sorted(
                p for p in path.rglob("*")
                if p.is_file() and p.suffix.lower() in SUPPORTED_SUFFIXES
                and not any(part in exclude for part in p.parts)
            )
            if not found:
                problems.append(f"目录中没有可校验的文本文件 -> {path}")
            targets.extend(found)
        elif path.is_file():
            if path.suffix.lower() not in SUPPORTED_SUFFIXES:
                problems.append(f"暂不支持的文件类型 {path.suffix}（支持 .md / .txt）-> {path}")
            else:
                targets.append(path)
        else:
            problems.append(f"文件或目录不存在 -> {path}")
    deduped: list[Path] = []
    seen: set[Path] = set()
    for item in targets:
        r = item.resolve()
        if r not in seen:
            seen.add(r)
            deduped.append(item)
    return deduped, problems


def main() -> int:
    parser = argparse.ArgumentParser(description="校验中文成稿的塑料味形状（只报警，不自动改文）。")
    parser.add_argument("targets", nargs="+", help="待校验的 .md / .txt 文件或目录")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出")
    parser.add_argument("--strict", action="store_true", help="严格模式：warning 也视为失败")
    args = parser.parse_args()

    targets, problems = collect_targets(args.targets)
    if problems:
        for p in problems:
            print(f"错误：{p}", file=sys.stderr)
        return 2
    if not targets:
        print("错误：没有可校验的目标文件", file=sys.stderr)
        return 2

    results = []
    for path in targets:
        try:
            results.append(_run(path, args.strict))
        except (OSError, UnicodeDecodeError) as exc:
            print(f"错误：无法读取 {path}（{exc}）", file=sys.stderr)
            return 2

    aggregate_ok = all(r["ok"] for r in results)
    if args.json:
        print(json.dumps(
            {"ok": aggregate_ok, "strict": args.strict, "results": results},
            ensure_ascii=False, indent=2,
        ))
    else:
        for r in results:
            print(f"[{'PASS' if r['ok'] else 'FAIL'}] {r['file']}")
            for e in r["errors"]:
                print(f"  ERROR: {e}")
            for w in r["warnings"]:
                print(f"  WARN:  {w}")
            if r["ok"] and not r["errors"] and not r["warnings"]:
                print("  未检测到塑料味形状。")
        print("提示：脚本只发现形状，不判断文章有没有人；WARNING 须回到材料与说话位置人工判断。")
    return 0 if aggregate_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
