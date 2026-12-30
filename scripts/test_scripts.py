#!/usr/bin/env python3
"""Automated regression tests for InkBench scripts (validator, format checker, installer, doctor, eval harness)."""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "scripts" / "validate_skills.py"
CHECKER = ROOT / "skills" / "writing-format" / "scripts" / "check_format.py"
INSTALLER_SH = ROOT / "scripts" / "install.sh"
INSTALLER_PS1 = ROOT / "scripts" / "install.ps1"
DOCTOR = ROOT / "scripts" / "doctor.py"
EVAL_RUNNER = ROOT / "scripts" / "run_evals.py"
CHECK_PROSE = ROOT / "skills" / "writing-review" / "scripts" / "check_prose.py"
LINT_TYPO = ROOT / "skills" / "writing-format" / "scripts" / "lint_typography.py"

EXPECTED_CORE_SET = {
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


class TestValidateSkills(unittest.TestCase):
    def test_repo_passes_validation(self) -> None:
        r = subprocess.run([sys.executable, str(VALIDATOR)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
        self.assertIn("[PASS]", r.stdout)

    def _validate_mutated_copy(self, mutate) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / "repo"
            shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            mutate(dst)
            return subprocess.run(
                [sys.executable, str(dst / "scripts" / "validate_skills.py")],
                capture_output=True,
                text=True,
            )

    def test_validator_catches_user_invoked_description_without_guard(self) -> None:
        def mutate(root: Path) -> None:
            path = root / "skills" / "writing-format" / "SKILL.md"
            text = path.read_text(encoding="utf-8")
            path.write_text(text.replace('description: "仅在用户显式', 'description: "在用户显式', 1), encoding="utf-8")

        r = self._validate_mutated_copy(mutate)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("user-invoked description 应以", r.stdout)

    def test_validator_catches_duplicate_eval_ids(self) -> None:
        def mutate(root: Path) -> None:
            path = root / "evals" / "trigger-negative-evals.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data["evals"][0]["id"] = "route-01"
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

        r = self._validate_mutated_copy(mutate)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("用例 id 重复", r.stdout)

    def test_validator_catches_doc_eval_count_drift(self) -> None:
        def mutate(root: Path) -> None:
            path = root / "README.md"
            text = path.read_text(encoding="utf-8")
            text = re.sub(r"共\s*\d+\s*条用例", "共 999 条用例", text, count=1)
            path.write_text(text, encoding="utf-8")

        r = self._validate_mutated_copy(mutate)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("评测数量声明", r.stdout)

    def test_validator_catches_invalid_stage_value(self) -> None:
        def mutate(root: Path) -> None:
            path = root / "skills" / "writing-core" / "references" / "artifact-contract.md"
            text = path.read_text(encoding="utf-8")
            path.write_text(text.replace("current_stage: content", "current_stage: professional", 1), encoding="utf-8")

        r = self._validate_mutated_copy(mutate)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("current_stage", r.stdout)

    def test_validator_catches_missing_negative_trigger_case(self) -> None:
        def mutate(root: Path) -> None:
            path = root / "evals" / "trigger-negative-evals.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data["evals"] = [c for c in data["evals"] if c["id"] != "neg-visual-brief-01"]
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

        r = self._validate_mutated_copy(mutate)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("缺少 user-invoked 零误触负向用例", r.stdout)

    def test_validator_catches_missing_review_gate(self) -> None:
        def mutate(root: Path) -> None:
            path = root / "skills" / "writing-marketing" / "SKILL.md"
            text = path.read_text(encoding="utf-8")
            path.write_text(text.replace("交付复审", "复审"), encoding="utf-8")

        r = self._validate_mutated_copy(mutate)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("交付复审门禁", r.stdout)

    def test_validator_catches_stale_skip_review_phrase(self) -> None:
        def mutate(root: Path) -> None:
            path = root / "skills" / "writing-communication" / "SKILL.md"
            text = path.read_text(encoding="utf-8")
            text = text.replace(
                "## 完成门禁",
                "> 当前轮次不要预读 `writing-review`。\n\n## 完成门禁",
                1,
            )
            path.write_text(text, encoding="utf-8")

        r = self._validate_mutated_copy(mutate)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("可跳过复审的旧表述", r.stdout)

    def test_validator_catches_eval_assertion_missing_review_gate(self) -> None:
        def mutate(root: Path) -> None:
            path = root / "evals" / "trigger-negative-evals.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data["evals"][0]["assertions"] = [a for a in data["evals"][0]["assertions"] if "交付复审" not in a and "writing-review" not in a]
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

        r = self._validate_mutated_copy(mutate)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("断言未覆盖 writing-review 交付复审门禁", r.stdout)

    def test_validator_catches_playbook_pending_marker_in_public_copy(self) -> None:
        def mutate(root: Path) -> None:
            path = root / "skills" / "writing-marketing" / "references" / "channel-playbooks.md"
            text = path.read_text(encoding="utf-8")
            path.write_text(text + "\n- 缺证据标 `待核实`\n", encoding="utf-8")

        r = self._validate_mutated_copy(mutate)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("对外正文不得要求标注", r.stdout)

    def test_validator_catches_manifest_version_and_skills_drift(self) -> None:
        def mutate_codex(root: Path) -> None:
            p = root / ".codex-plugin" / "plugin.json"
            data = json.loads(p.read_text(encoding="utf-8"))
            data["version"] = "9.9.9"
            p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

        r = self._validate_mutated_copy(mutate_codex)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("版本号不一致", r.stdout)

        def mutate_antigravity(root: Path) -> None:
            p = root / ".antigravity-plugin" / "plugin.json"
            data = json.loads(p.read_text(encoding="utf-8"))
            data["skills"] = "./skills/"
            p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

        r2 = self._validate_mutated_copy(mutate_antigravity)
        self.assertEqual(r2.returncode, 1, r2.stdout + r2.stderr)
        self.assertIn("不应包含 skills 字段", r2.stdout)

    def test_validator_catches_openai_yaml_truncation_and_prompt_mismatch(self) -> None:
        def mutate_trunc(root: Path) -> None:
            p = root / "skills" / "writing-format" / "agents" / "openai.yaml"
            p.write_text(
                'interface:\n'
                '  display_name: "格式与渠道适配"\n'
                '  short_description: "仅在用户显式调用或明确要求做格式转换（Markdown、单文件 HTML"\n'
                '  default_prompt: "使用 $writing-format 做格式转换。"\n'
                'policy:\n'
                '  allow_implicit_invocation: false\n',
                encoding="utf-8",
            )

        r = self._validate_mutated_copy(mutate_trunc)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("括号或引号不成对", r.stdout)

        def mutate_prompt(root: Path) -> None:
            p = root / "skills" / "setup-inkbench" / "agents" / "openai.yaml"
            p.write_text(
                'interface:\n'
                '  display_name: "InkBench 初始化配置"\n'
                '  short_description: "初始化个人文风与偏好配置。"\n'
                '  default_prompt: "使用 $setup-inkbench，先锁事实边界再成稿。"\n'
                'policy:\n'
                '  allow_implicit_invocation: false\n',
                encoding="utf-8",
            )

        r2 = self._validate_mutated_copy(mutate_prompt)
        self.assertEqual(r2.returncode, 1, r2.stdout + r2.stderr)
        self.assertIn("先锁事实边界再成稿", r2.stdout)

        def mutate_policy(root: Path) -> None:
            p = root / "skills" / "writing-core" / "agents" / "openai.yaml"
            text = p.read_text(encoding="utf-8")
            p.write_text(text + "\npolicy:\n  allow_implicit_invocation: false\n", encoding="utf-8")

        r3 = self._validate_mutated_copy(mutate_policy)
        self.assertEqual(r3.returncode, 1, r3.stdout + r3.stderr)
        self.assertIn("不应设置 policy.allow_implicit_invocation", r3.stdout)

    def test_validator_catches_wordlist_drift(self) -> None:
        def mutate(root: Path) -> None:
            p = root / "skills" / "writing-review" / "scripts" / "check_prose.py"
            text = p.read_text(encoding="utf-8")
            p.write_text(text.replace('"核心变量", ', "", 1), encoding="utf-8")

        r = self._validate_mutated_copy(mutate)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("语境词词表未同步", r.stdout)

        def mutate_hard(root: Path) -> None:
            p = root / "skills" / "writing-review" / "scripts" / "check_prose.py"
            text = p.read_text(encoding="utf-8")
            p.write_text(text.replace('"赋能", ', "", 1), encoding="utf-8")

        r2 = self._validate_mutated_copy(mutate_hard)
        self.assertEqual(r2.returncode, 1, r2.stdout + r2.stderr)
        self.assertIn("硬禁黑话词表未同步", r2.stdout)

    def test_validator_catches_codex_cursor_invalid_skills_and_yaml_syntax(self) -> None:
        def mutate_cursor(root: Path) -> None:
            p = root / ".cursor-plugin" / "plugin.json"
            data = json.loads(p.read_text(encoding="utf-8"))
            data["skills"] = ["./skills/writing-core"]
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

        r = self._validate_mutated_copy(mutate_cursor)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("skills 必须为目录字符串", r.stdout)

        def mutate_yaml_tab(root: Path) -> None:
            p = root / "skills" / "writing-core" / "agents" / "openai.yaml"
            p.write_text('interface:\n\tdisplay_name: "x"\n', encoding="utf-8")

        r2 = self._validate_mutated_copy(mutate_yaml_tab)
        self.assertEqual(r2.returncode, 1, r2.stdout + r2.stderr)
        self.assertIn("不得使用 Tab", r2.stdout)

    def test_validator_catches_codex_missing_interface_logo_asset(self) -> None:
        def mutate_logo(root: Path) -> None:
            p = root / ".codex-plugin" / "plugin.json"
            data = json.loads(p.read_text(encoding="utf-8"))
            data["interface"]["logo"] = "./assets/missing.png"
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

        r = self._validate_mutated_copy(mutate_logo)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("引用不存在文件", r.stdout)

    def test_validator_catches_readme_en_eval_count_drift(self) -> None:
        def mutate(root: Path) -> None:
            p = root / "README.en.md"
            text = p.read_text(encoding="utf-8")
            text = re.sub(r"\b\d+\s+cases\b", "999 cases", text, count=1)
            p.write_text(text, encoding="utf-8")

        r = self._validate_mutated_copy(mutate)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("README.en.md: 评测数量声明", r.stdout)


class TestCheckFormat(unittest.TestCase):
    def _run_checker(self, path: Path, *extra: str) -> tuple[int, dict]:
        r = subprocess.run(
            [sys.executable, str(CHECKER), "--json", *extra, str(path)],
            capture_output=True,
            text=True,
        )
        return r.returncode, json.loads(r.stdout)

    def test_markdown_edge_cases_pass(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ok.md"
            p.write_text(
                "---\n# YAML comment\ntitle: demo\n---\n\n"
                "# Title\n\n## Section\n\n"
                "Inline `[empty]()`, double `` `[empty]()` `` and ```inline``` are ignored.\n\n"
                "    ```indented-not-fence\n\n"
                "````markdown\n"
                "```bash\n"
                "# shell comment\n"
                "echo hi\n"
                "```\n"
                "````\n",
                encoding="utf-8",
            )
            rc, data = self._run_checker(p)
            self.assertEqual(rc, 0, data)
            self.assertEqual(data["errors"], [])
            self.assertEqual(data["warnings"], [])

    def test_markdown_errors_caught(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.md"
            p.write_text(
                "# Title\n\n### Skipped H2\n\nBare []() link.\n\n[ref][]\n\n```python\nunclosed\n",
                encoding="utf-8",
            )
            rc, data = self._run_checker(p)
            self.assertEqual(rc, 1, data)
            joined = "\n".join(data["errors"])
            self.assertIn("跳级", joined)
            self.assertIn("空链接", joined)
            self.assertIn("空引用链接", joined)
            self.assertIn("未闭合", joined)

    def test_markdown_first_heading_warning_and_strict(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "warn.md"
            p.write_text("### Starts at H3\n\nText.\n", encoding="utf-8")
            rc, data = self._run_checker(p)
            self.assertEqual(rc, 0, data)
            self.assertTrue(any("首个标题" in w for w in data["warnings"]))
            rc_strict, data_strict = self._run_checker(p, "--strict")
            self.assertEqual(rc_strict, 1, data_strict)
            self.assertFalse(data_strict["ok"])

    def test_html_external_deps_and_guardrails_caught(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.html"
            p.write_text(
                "<!DOCTYPE html><html><head>\n"
                '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
                '<link rel="stylesheet" href="style.css">\n'
                '<link rel="stylesheet" href="//cdn.example.com/a.css">\n'
                '<script src="https://cdn.example.com/b.js"></script>\n'
                "<style>@import \"base.css\"; @import \"https://cdn.example.com/c.css\";"
                "@font-face { src: url(https://cdn.example.com/f.woff2); }"
                "body { font-size: 10px; --bg: #fff; }</style>\n"
                "</head><body><img src=\"https://cdn.example.com/x.png\">"
                "<script>function retry(){ localStorage.getItem('x'); }</script>"
                "</body></html>\n",
                encoding="utf-8",
            )
            rc, data = self._run_checker(p)
            self.assertEqual(rc, 1, data)
            joined = "\n".join(data["errors"])
            self.assertIn("style.css", joined)
            self.assertIn("外部/相对 CSS/字体资源链接", joined)
            self.assertIn("外部/相对资源引用", joined)
            self.assertIn("@import", joined)
            self.assertIn("localStorage", joined)
            self.assertTrue(any("小于 12px" in w for w in data["warnings"]))
            self.assertTrue(any("深浅主题" in w for w in data["warnings"]))

    def test_html_clean_and_code_examples_pass(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ok.html"
            p.write_text(
                "<!DOCTYPE html><html><head>"
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                "<style>:root { --bg: #fff; --fg: #111; }"
                "@media (prefers-color-scheme: dark) { :root { --bg: #000; --fg: #fff; } }"
                "body { font-size: 16px; }</style></head>"
                "<body>"
                "<pre><code>@import url(https://example.com/doc-only.css); localStorage.clear();</code></pre>"
                "<script>try { localStorage.setItem('k','1'); } catch (e) {}</script>"
                "</body></html>\n",
                encoding="utf-8",
            )
            rc, data = self._run_checker(p)
            self.assertEqual(rc, 0, data)
            self.assertEqual(data["errors"], [])
            self.assertEqual(data["warnings"], [])

    def test_localstorage_requires_actual_try_block(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "scope.html"
            p.write_text(
                '<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width">'
                "<style>:root{--fg:#111} @media (prefers-color-scheme: dark){:root{--fg:#fff}}</style></head>"
                "<body><script>try { init(); } catch(e) {} localStorage.setItem('k','1');</script></body></html>",
                encoding="utf-8",
            )
            rc, data = self._run_checker(p)
            self.assertEqual(rc, 1, data)
            self.assertTrue(any("localStorage" in e for e in data["errors"]))

    def test_js_string_url_does_not_break_localstorage_check(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "url.html"
            p.write_text(
                '<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width">'
                "<style>:root{--fg:#111} @media (prefers-color-scheme: dark){:root{--fg:#fff}}</style></head>"
                "<body><script>const u = 'https://example.com/a'; try { localStorage.setItem('k', 'v'); } catch(e) {}</script></body></html>",
                encoding="utf-8",
            )
            rc, data = self._run_checker(p)
            self.assertEqual(rc, 0, data)

    def test_js_brace_in_string_does_not_hide_localstorage(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "brace.html"
            p.write_text(
                '<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width">'
                "<style>:root{--fg:#111} @media (prefers-color-scheme: dark){:root{--fg:#fff}}</style></head>"
                "<body><script>const s = '}'; try { init(); } catch(e) {} localStorage.setItem('k','1');</script></body></html>",
                encoding="utf-8",
            )
            rc, data = self._run_checker(p)
            self.assertEqual(rc, 1, data)
            self.assertTrue(any("localStorage" in e for e in data["errors"]))

    def test_localstorage_in_catch_body_is_legal(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "catch.html"
            p.write_text(
                '<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width">'
                "<style>:root{--fg:#111} @media (prefers-color-scheme: dark){:root{--fg:#fff}}</style></head>"
                "<body><script>try { localStorage.setItem('a','1'); } catch (e) { localStorage.removeItem('a'); }</script>"
                "</body></html>",
                encoding="utf-8",
            )
            rc, data = self._run_checker(p, "--strict")
            self.assertEqual(rc, 0, data)

    def test_inline_style_external_on_non_resource_tag(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "div.html"
            p.write_text(
                '<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width">'
                "<style>:root{--fg:#111} @media (prefers-color-scheme: dark){:root{--fg:#fff}}</style></head>"
                '<body><div style="background-image:url(https://cdn.example.com/bg.png)">x</div></body></html>',
                encoding="utf-8",
            )
            rc, data = self._run_checker(p)
            self.assertEqual(rc, 1, data)
            self.assertTrue(any("内联样式资源依赖" in e for e in data["errors"]))

    def test_bom_does_not_hide_heading_jump(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bom.md"
            p.write_bytes("\ufeff# T\n\n### skip\n".encode("utf-8"))
            rc, data = self._run_checker(p)
            self.assertEqual(rc, 1, data)
            self.assertTrue(any("跳级" in e for e in data["errors"]))

    def test_lazy_data_src_external_caught(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "lazy.html"
            p.write_text(
                '<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width">'
                "<style>:root{--fg:#111} @media (prefers-color-scheme: dark){:root{--fg:#fff}}</style></head>"
                '<body><img data-src="https://cdn.example.com/x.png"></body></html>',
                encoding="utf-8",
            )
            rc, data = self._run_checker(p)
            self.assertEqual(rc, 1, data)
            self.assertTrue(any("data-src" in e for e in data["errors"]))

    def test_empty_reference_definition_caught(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ref.md"
            p.write_text("# T\n\n[note][n]\n\n[n]: <>\n", encoding="utf-8")
            rc, data = self._run_checker(p)
            self.assertEqual(rc, 1, data)
            self.assertTrue(any("引用链接定义为空" in e for e in data["errors"]))

    def test_font_shorthand_small_size_warns(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "font.html"
            p.write_text(
                '<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width">'
                "<style>:root{--fg:#111} @media (prefers-color-scheme: dark){:root{--fg:#fff}}"
                "body{font:11px/1.4 Arial}</style></head><body>x</body></html>",
                encoding="utf-8",
            )
            rc, data = self._run_checker(p)
            self.assertTrue(any("font 简写" in w for w in data["warnings"]), data)

    def test_multiple_targets_and_errors(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "a.md").write_text("# A\n\nText\n", encoding="utf-8")
            (root / "b.md").write_text("# B\n\nText\n", encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(CHECKER), "--json", str(root)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            payload = json.loads(r.stdout)
            self.assertTrue(payload["ok"])
            self.assertEqual(len(payload["results"]), 2)

            missing = subprocess.run(
                [sys.executable, str(CHECKER), str(root / "nope.md")],
                capture_output=True,
                text=True,
            )
            self.assertEqual(missing.returncode, 2)

            bad_utf8 = root / "bad.md"
            bad_utf8.write_bytes(b"\xff\xfe\x00")
            r_bad = subprocess.run(
                [sys.executable, str(CHECKER), str(bad_utf8)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r_bad.returncode, 2)

            mixed = subprocess.run(
                [sys.executable, str(CHECKER), str(root / "a.md"), str(root / "nope.md")],
                capture_output=True,
                text=True,
            )
            self.assertEqual(mixed.returncode, 2)

    def test_tilde_fence_and_allowed_data_uri_inline_svg(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            md = Path(d) / "tilde.md"
            md.write_text("# T\n\n~~~bash\n### not-a-heading\n```\n~~~\n", encoding="utf-8")
            rc, data = self._run_checker(md, "--strict")
            self.assertEqual(rc, 0, data)

            html = Path(d) / "svg.html"
            html.write_text(
                '<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width">'
                "<style>:root{--fg:#111}@media (prefers-color-scheme: dark){:root{--fg:#fff}}</style></head>"
                '<body><img src="data:image/svg+xml;utf8,%3Csvg%3E%3C/svg%3E" alt="ok">'
                '<svg><defs><circle id="c" r="5"/></defs><use href="#c"/></svg></body></html>',
                encoding="utf-8",
            )
            rc_h, data_h = self._run_checker(html, "--strict")
            self.assertEqual(rc_h, 0, data_h)

    def test_pt_and_rem_em_font_size_warnings(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "units.html"
            p.write_text(
                '<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width">'
                "<style>:root{--fg:#111}@media (prefers-color-scheme: dark){:root{--fg:#fff}}"
                ".a{font-size:8pt}.b{font-size:0.7rem}</style></head><body>x</body></html>",
                encoding="utf-8",
            )
            rc, data = self._run_checker(p)
            self.assertEqual(rc, 0, data)
            joined = "\n".join(data["warnings"])
            self.assertIn("8pt", joined)
            self.assertIn("0.7rem", joined)


class TestCheckProse(unittest.TestCase):
    def _run(self, path: Path, *extra: str) -> tuple[int, dict]:
        r = subprocess.run(
            [sys.executable, str(CHECK_PROSE), "--json", *extra, str(path)],
            capture_output=True, text=True,
        )
        return r.returncode, json.loads(r.stdout)

    def test_slop_detected(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "slop.md"
            p.write_text(
                "# T\n\n在当今数字化浪潮下，我们赋能团队，进行了全面的优化。\n\n让我们拭目以待吧。\n",
                encoding="utf-8",
            )
            rc, data = self._run(p)
            self.assertEqual(rc, 1, data)
            joined = "\n".join(data["results"][0]["errors"])
            self.assertIn("赋能", joined)
            self.assertIn("动词名词化", joined)
            self.assertIn("套话开头", joined)

    def test_clean_tech_prose_passes(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "clean.md"
            p.write_text(
                "# 缓存方案\n\n推荐把热点查询改为二级缓存。错误发生在保存阶段，而不是上传阶段。\n",
                encoding="utf-8",
            )
            rc, data = self._run(p, "--strict")
            self.assertEqual(rc, 0, data)

    def test_code_block_masked(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "code.md"
            p.write_text(
                "# T\n\n正文干净。\n\n```text\n在当今时代下赋能团队进行了优化\n```\n",
                encoding="utf-8",
            )
            rc, data = self._run(p, "--strict")
            self.assertEqual(rc, 0, data)

    def test_strict_turns_warning_to_fail(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "warn.md"
            p.write_text("# T\n\n这不是工具，而是入口。\n", encoding="utf-8")
            rc, _ = self._run(p)
            self.assertEqual(rc, 0)
            rc_strict, _ = self._run(p, "--strict")
            self.assertEqual(rc_strict, 1)

    def test_frontmatter_line_offset_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "fm.md"
            p.write_text(
                "---\nname: x\ndescription: y\n---\n\n# T\n\n在当今时代下我们赋能团队。\n",
                encoding="utf-8",
            )
            rc, data = self._run(p)
            self.assertEqual(rc, 1, data)
            errs = data["results"][0]["errors"]
            self.assertTrue(any(e.startswith("L8:") for e in errs), errs)

    def test_tilde_fence_inline_code_and_quote_exemptions(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "masked.md"
            p.write_text(
                "# T\n\n文中引用“赋能”与「在当今时代下」以及行内 `抓手` 均应豁免。\n\n"
                "~~~text\n在当今时代下赋能团队\n~~~\n",
                encoding="utf-8",
            )
            rc, data = self._run(p, "--strict")
            self.assertEqual(rc, 0, data)

    def test_context_word_core_variable_and_dir_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            clean = root / "clean.md"
            clean.write_text("# T\n\n核心变量是并发度。\n", encoding="utf-8")
            rc, data = self._run(clean)
            self.assertEqual(rc, 0, data)
            self.assertTrue(any("核心变量" in w for w in data["results"][0]["warnings"]), data)
            rc_strict, _ = self._run(clean, "--strict")
            self.assertEqual(rc_strict, 1)

            slop = root / "slop.md"
            slop.write_text("# T\n\n我们要拉通全链路。\n", encoding="utf-8")
            rc_dir, data_dir = self._run(root)
            self.assertEqual(rc_dir, 1, data_dir)
            self.assertEqual(len(data_dir["results"]), 2)

            r_missing = subprocess.run(
                [sys.executable, str(CHECK_PROSE), str(root / "nope.md")],
                capture_output=True, text=True,
            )
            self.assertEqual(r_missing.returncode, 2)


class TestLintTypography(unittest.TestCase):
    def test_spacing_and_typo_fixed(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.md"
            p.write_text("# T\n\n使用API获取数据，等待3秒。阀值需调整。\n", encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(LINT_TYPO), "--fix", str(p)], capture_output=True, text=True
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            text = p.read_text(encoding="utf-8")
            self.assertIn("使用 API 获取数据", text)
            self.assertIn("等待 3 秒", text)
            self.assertIn("阈值", text)

    def test_code_block_not_touched(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.md"
            p.write_text("# T\n\n正文干净。\n\n```bash\n使用API获取数据\n```\n", encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(LINT_TYPO), "--fix", str(p)], capture_output=True, text=True
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("使用API获取数据", p.read_text(encoding="utf-8"))

    def test_diff_does_not_write(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.md"
            original = "# T\n\n使用API获取数据。\n"
            p.write_text(original, encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(LINT_TYPO), "--fix", "--diff", str(p)], capture_output=True, text=True
            )
            self.assertIn("使用 API", r.stdout)
            self.assertEqual(p.read_text(encoding="utf-8"), original)

    def test_keep_skips_project_term(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.md"
            p.write_text("# T\n\n使用API获取数据。\n", encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(LINT_TYPO), "--fix", "--keep", "API", str(p)],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("使用API获取数据", p.read_text(encoding="utf-8"))

    def test_tilde_number_range_and_jwt_case_warning(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "range.md"
            p.write_text("# T\n\n预计3～5天完成，使用 jwt 鉴权。行内 `3～5` 不改。\n", encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(LINT_TYPO), "--fix", str(p)],
                capture_output=True, text=True,
            )
            # jwt warning remains unfixable -> exit 1
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            text = p.read_text(encoding="utf-8")
            self.assertIn("预计 3~5 天完成", text)
            self.assertIn("`3～5`", text)
            self.assertIn("jwt", text)
            self.assertIn("jwt → JWT", r.stdout)

    def test_check_mode_json_dir_and_masked_targets(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = root / "a.md"
            p.write_text(
                "# T\n\n使用API，大小10GB，参见 [使用API](使用API.md) 与 https://example.com/使用API 。\n",
                encoding="utf-8",
            )
            r_check = subprocess.run(
                [sys.executable, str(LINT_TYPO), "--json", str(root)],
                capture_output=True, text=True,
            )
            self.assertEqual(r_check.returncode, 1, r_check.stdout + r_check.stderr)
            payload = json.loads(r_check.stdout)
            self.assertGreaterEqual(payload["total_issues"], 2)

            r_fix = subprocess.run(
                [sys.executable, str(LINT_TYPO), "--fix", str(p)],
                capture_output=True, text=True,
            )
            self.assertEqual(r_fix.returncode, 1, r_fix.stdout + r_fix.stderr)
            fixed = p.read_text(encoding="utf-8")
            self.assertIn("使用 API", fixed)
            self.assertIn("10GB", fixed)  # unit warning is not auto-modified
            self.assertIn("(使用API.md)", fixed)
            self.assertIn("https://example.com/使用API", fixed)


class TestInstallerShell(unittest.TestCase):
    def test_dry_run_makes_no_changes(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            r = subprocess.run(
                ["bash", str(INSTALLER_SH), "--target", "claude,codex", "--dry-run"],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
            self.assertFalse((Path(home) / ".claude").exists())
            self.assertFalse((Path(home) / ".codex").exists())

    def test_invalid_arguments_fail_cleanly_without_partial_install(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            for bad_args in (
                ["--bundle"],
                ["--target", ""],
                ["--target", "--dry-run"],
                ["--target", "claude,nonexistent-client"],
            ):
                r = subprocess.run(
                    ["bash", str(INSTALLER_SH), *bad_args],
                    capture_output=True,
                    text=True,
                    env=env,
                )
                self.assertEqual(r.returncode, 2, msg=f"{bad_args} -> {r.stdout} {r.stderr}")
                self.assertIn("错误", r.stderr)
            self.assertFalse((Path(home) / ".claude").exists())

    def test_core_bundle_symlink_and_clean_legacy(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            claude_skills = Path(home) / ".claude" / "skills"
            claude_skills.mkdir(parents=True)
            (claude_skills / "ask-cool-writing").symlink_to("/nonexistent/old-router")
            (claude_skills / "pyramid-doc").symlink_to("/nonexistent/old-pyramid")
            unrelated = claude_skills / "my-other-skill"
            unrelated.mkdir()
            (unrelated / "SKILL.md").write_text("---\nname: my-other-skill\n---\n", encoding="utf-8")

            r = subprocess.run(
                [
                    "bash",
                    str(INSTALLER_SH),
                    "--bundle",
                    "core",
                    "--target",
                    "claude",
                    "--mode",
                    "symlink",
                    "--clean-legacy",
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
            self.assertFalse((claude_skills / "ask-cool-writing").is_symlink())
            self.assertFalse((claude_skills / "pyramid-doc").is_symlink())
            self.assertTrue((unrelated / "SKILL.md").is_file())
            installed = {p.name for p in claude_skills.iterdir() if p.is_symlink()}
            self.assertEqual(installed, EXPECTED_CORE_SET)

    def test_switch_from_copy_to_symlink_avoids_nested_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            r1 = subprocess.run(
                ["bash", str(INSTALLER_SH), "--bundle", "all", "--target", "cursor", "--mode", "copy"],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(r1.returncode, 0, msg=r1.stdout + r1.stderr)
            cursor_skills = Path(home) / ".cursor" / "skills"
            copied = [p for p in cursor_skills.iterdir() if p.is_dir() and not p.is_symlink()]
            self.assertEqual(len(copied), 14)

            r2 = subprocess.run(
                ["bash", str(INSTALLER_SH), "--bundle", "all", "--target", "cursor", "--mode", "symlink"],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(r2.returncode, 0, msg=r2.stdout + r2.stderr)
            wc = cursor_skills / "writing-core"
            self.assertTrue(wc.is_symlink())
            self.assertFalse((wc / "writing-core").exists())

    def test_foreign_same_name_dir_is_backed_up_not_deleted(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            foreign = Path(home) / ".claude" / "skills" / "writing-professional"
            foreign.mkdir(parents=True)
            (foreign / "SKILL.md").write_text("---\nname: foreign-skill\n---\n", encoding="utf-8")
            (foreign / "keep.txt").write_text("user data", encoding="utf-8")

            r = subprocess.run(
                ["bash", str(INSTALLER_SH), "--bundle", "core", "--target", "claude", "--mode", "symlink"],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
            backups = list(foreign.parent.glob("writing-professional.bak.*"))
            self.assertEqual(len(backups), 1, r.stdout + r.stderr)
            self.assertTrue((backups[0] / "keep.txt").is_file())
            self.assertTrue(foreign.is_symlink())
            self.assertEqual(foreign.resolve(), (ROOT / "skills" / "writing-professional").resolve())

    def test_foreign_same_name_dir_mentioning_core_is_backed_up(self) -> None:
        # Regression: a foreign skill whose frontmatter name MATCHES the dir and whose
        # body mentions writing-core must still be backed up, not deleted (no package fingerprint).
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            foreign = Path(home) / ".claude" / "skills" / "writing-professional"
            foreign.mkdir(parents=True)
            (foreign / "SKILL.md").write_text(
                "---\nname: writing-professional\n---\n\n# 我的专业写作\n\n参考 writing-core 的规则。\n",
                encoding="utf-8",
            )
            (foreign / "keep.txt").write_text("user data", encoding="utf-8")
            r = subprocess.run(
                ["bash", str(INSTALLER_SH), "--bundle", "core", "--target", "claude", "--mode", "copy"],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
            backups = list(foreign.parent.glob("writing-professional.bak.*"))
            self.assertEqual(len(backups), 1, r.stdout + r.stderr)
            self.assertTrue((backups[0] / "keep.txt").is_file())
            self.assertTrue((foreign / "SKILL.md").is_file())

    def test_foreign_same_name_symlink_is_backed_up(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            foreign_target = Path(home) / "foreign-skill"
            foreign_target.mkdir()
            (foreign_target / "SKILL.md").write_text("---\nname: writing-professional\n---\n", encoding="utf-8")
            skills_dir = Path(home) / ".claude" / "skills"
            skills_dir.mkdir(parents=True)
            link = skills_dir / "writing-professional"
            link.symlink_to(foreign_target)

            r = subprocess.run(
                ["bash", str(INSTALLER_SH), "--bundle", "core", "--target", "claude", "--mode", "symlink"],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
            backups = list(skills_dir.glob("writing-professional.bak.*"))
            self.assertEqual(len(backups), 1, r.stdout + r.stderr)
            self.assertTrue(backups[0].is_symlink())
            self.assertTrue((foreign_target / "SKILL.md").is_file())
            self.assertTrue(link.is_symlink())
            self.assertEqual(link.resolve(), (ROOT / "skills" / "writing-professional").resolve())

    def test_default_mode_is_copy(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            r = subprocess.run(
                ["bash", str(INSTALLER_SH), "--bundle", "core", "--target", "claude"],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
            wc = Path(home) / ".claude" / "skills" / "writing-core"
            self.assertTrue(wc.is_dir())
            self.assertFalse(wc.is_symlink())
            marker = json.loads(
                (Path(home) / ".claude" / "skills" / ".inkbench-install.json").read_text(encoding="utf-8")
            )
            self.assertEqual(marker["mode"], "copy")

    def test_target_list_whitespace_trimmed(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            r = subprocess.run(
                ["bash", str(INSTALLER_SH), "--bundle", "core", "--target", " claude , codex ", "--mode", "symlink"],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
            self.assertTrue((Path(home) / ".claude" / "skills" / "writing-core").is_symlink())
            self.assertTrue((Path(home) / ".codex" / "skills" / "writing-core").is_symlink())

    def test_list_prints_all_and_core_skills(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            r = subprocess.run(
                ["bash", str(INSTALLER_SH), "--list"],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("all (14)", r.stdout)
            self.assertIn("core (9)", r.stdout)
            self.assertFalse((Path(home) / ".claude").exists())

    def test_target_all_bundle_all_and_other_clients(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            r = subprocess.run(
                ["bash", str(INSTALLER_SH), "--bundle", "all", "--target", "all", "--mode", "symlink"],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            for rel in (
                ".claude/skills",
                ".codex/skills",
                ".cursor/skills",
                ".agents/skills",
                ".gemini/config/skills",
                ".openclaw/skills",
            ):
                links = [p for p in (Path(home) / rel).iterdir() if p.is_symlink()]
                self.assertEqual(len(links), 14, f"{rel} -> {len(links)}")

    def test_symlink_to_copy_and_overwrite_own_copy(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            r1 = subprocess.run(
                ["bash", str(INSTALLER_SH), "--bundle", "core", "--target", "antigravity", "--mode", "symlink"],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
            agy_dir = Path(home) / ".gemini" / "config" / "skills"
            self.assertTrue((agy_dir / "writing-core").is_symlink())

            r2 = subprocess.run(
                ["bash", str(INSTALLER_SH), "--bundle", "core", "--target", "antigravity", "--mode", "copy"],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
            self.assertTrue((agy_dir / "writing-core").is_dir())
            self.assertFalse((agy_dir / "writing-core").is_symlink())

            # Re-running copy over our own fingerprint copy must not create .bak.*
            r3 = subprocess.run(
                ["bash", str(INSTALLER_SH), "--bundle", "core", "--target", "antigravity", "--mode", "copy"],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(r3.returncode, 0, r3.stdout + r3.stderr)
            self.assertEqual(list(agy_dir.glob("*.bak.*")), [])

    def test_uninstall_removes_only_inkbench_and_preserves_foreign(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            r_inst = subprocess.run(
                ["bash", str(INSTALLER_SH), "--bundle", "all", "--target", "claude", "--mode", "copy"],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(r_inst.returncode, 0, r_inst.stdout + r_inst.stderr)
            claude_skills = Path(home) / ".claude" / "skills"

            foreign_dir = claude_skills / "custom-skill"
            foreign_dir.mkdir()
            (foreign_dir / "SKILL.md").write_text("---\nname: custom-skill\n---\n", encoding="utf-8")

            foreign_target = Path(home) / "foreign-link-target"
            foreign_target.mkdir()
            (foreign_target / "SKILL.md").write_text("---\nname: other\n---\n", encoding="utf-8")
            (claude_skills / "other-link").symlink_to(foreign_target)

            r_dry = subprocess.run(
                ["bash", str(INSTALLER_SH), "--uninstall", "--target", "claude", "--dry-run"],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(r_dry.returncode, 0, r_dry.stdout + r_dry.stderr)
            self.assertTrue((claude_skills / "writing-core").is_dir())
            self.assertTrue((claude_skills / ".inkbench-install.json").is_file())

            r_un = subprocess.run(
                ["bash", str(INSTALLER_SH), "--uninstall", "--bundle", "core", "--target", "claude"],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(r_un.returncode, 0, r_un.stdout + r_un.stderr)
            self.assertIn("已忽略 --bundle", r_un.stderr)
            self.assertFalse((claude_skills / "writing-core").exists())
            self.assertFalse((claude_skills / "writing-marketing").exists())
            self.assertFalse((claude_skills / ".inkbench-install.json").exists())
            self.assertTrue((foreign_dir / "SKILL.md").is_file())
            self.assertTrue((claude_skills / "other-link").is_symlink())

    def test_install_followed_by_doctor_strict_passes(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            r_inst = subprocess.run(
                ["bash", str(INSTALLER_SH), "--bundle", "all", "--target", "claude", "--mode", "copy"],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(r_inst.returncode, 0, r_inst.stdout + r_inst.stderr)
            r_doc = subprocess.run(
                [sys.executable, str(DOCTOR), "--strict", "--json"],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(r_doc.returncode, 0, r_doc.stdout + r_doc.stderr)
            data = json.loads(r_doc.stdout)
            self.assertEqual(data["summary"]["ok"], 14)
            self.assertEqual(data["summary"]["diff"], 0)
            self.assertEqual(data["summary"]["missing"], 0)
            self.assertEqual(data["summary"]["marker_issues"], 0)

    def test_uninstall_skips_missing_dir_and_cleans_dangling_repo_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            codex_skills = Path(home) / ".codex" / "skills"
            codex_skills.mkdir(parents=True)
            (codex_skills / "ghost-skill").symlink_to(ROOT / "skills" / "nonexistent-skill")
            r = subprocess.run(
                ["bash", str(INSTALLER_SH), "--uninstall", "--target", "codex,openclaw"],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertFalse((codex_skills / "ghost-skill").is_symlink())
            self.assertIn("目录不存在，跳过", r.stdout)


@unittest.skipUnless(shutil.which("pwsh"), "pwsh not available")
class TestInstallerPowerShell(unittest.TestCase):
    def _run_ps1(self, home: str, *args: str) -> subprocess.CompletedProcess:
        env = {**os.environ, "USERPROFILE": home, "HOME": home}
        return subprocess.run(
            ["pwsh", "-NoProfile", "-File", str(INSTALLER_PS1), *args],
            capture_output=True, text=True, env=env,
        )

    def test_ps1_list_and_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            r_list = self._run_ps1(home, "-List")
            self.assertEqual(r_list.returncode, 0, r_list.stdout + r_list.stderr)
            self.assertIn("all (14)", r_list.stdout)
            self.assertIn("core (9)", r_list.stdout)

            r_dry = self._run_ps1(home, "-DryRun", "-Target", "claude")
            self.assertEqual(r_dry.returncode, 0, r_dry.stdout + r_dry.stderr)
            self.assertFalse((Path(home) / ".claude").exists())

    def test_ps1_core_copy_foreign_backup_clean_legacy_and_uninstall(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            claude_skills = Path(home) / ".claude" / "skills"
            claude_skills.mkdir(parents=True)
            foreign = claude_skills / "writing-professional"
            foreign.mkdir()
            (foreign / "SKILL.md").write_text("---\nname: writing-professional\n---\n", encoding="utf-8")
            (foreign / "keep.txt").write_text("user data", encoding="utf-8")
            other = claude_skills / "my-other-skill"
            other.mkdir()
            (other / "SKILL.md").write_text("---\nname: my-other-skill\n---\n", encoding="utf-8")
            try:
                (claude_skills / "ask-cool-writing").symlink_to(Path(home) / "nonexistent")
                has_symlink = True
            except OSError:
                has_symlink = False

            r_inst = self._run_ps1(home, "-Bundle", "core", "-Target", "claude", "-Mode", "copy", "-CleanLegacy")
            self.assertEqual(r_inst.returncode, 0, r_inst.stdout + r_inst.stderr)
            backups = list(claude_skills.glob("writing-professional.bak.*"))
            self.assertEqual(len(backups), 1, r_inst.stdout + r_inst.stderr)
            self.assertTrue((backups[0] / "keep.txt").is_file())
            self.assertTrue((claude_skills / "writing-core" / "SKILL.md").is_file())
            self.assertTrue((claude_skills / ".inkbench-install.json").is_file())
            if has_symlink:
                self.assertFalse((claude_skills / "ask-cool-writing").is_symlink())

            r_un_dry = self._run_ps1(home, "-Uninstall", "-Target", "claude", "-DryRun")
            self.assertEqual(r_un_dry.returncode, 0, r_un_dry.stdout + r_un_dry.stderr)
            self.assertTrue((claude_skills / "writing-core" / "SKILL.md").is_file())

            r_un = self._run_ps1(home, "-Uninstall", "-Bundle", "core", "-Target", "claude")
            self.assertEqual(r_un.returncode, 0, r_un.stdout + r_un.stderr)
            self.assertFalse((claude_skills / "writing-core").exists())
            self.assertFalse((claude_skills / ".inkbench-install.json").exists())
            self.assertTrue((other / "SKILL.md").is_file())
            self.assertTrue((backups[0] / "keep.txt").is_file())


class TestDoctor(unittest.TestCase):
    def _run_doctor(self, home: str, *extra: str) -> subprocess.CompletedProcess:
        env = {**os.environ, "HOME": home}
        return subprocess.run(
            [sys.executable, str(DOCTOR), *extra], capture_output=True, text=True, env=env
        )

    def test_matching_symlink_is_ok(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            skills_dir = Path(home) / ".claude" / "skills"
            skills_dir.mkdir(parents=True)
            for name in (
                "writing-core",
                "setup-inkbench",
                "ask-inkbench",
                "writing-materials",
                "writing-structure",
                "writing-professional",
                "writing-editorial",
                "writing-product",
                "writing-review",
            ):
                (skills_dir / name).symlink_to(ROOT / "skills" / name)
            r = self._run_doctor(home, "--strict")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("差异=0", r.stdout)

    def test_drifted_copy_and_legacy_route_detected(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            skills_dir = Path(home) / ".claude" / "skills"
            skills_dir.mkdir(parents=True)
            shutil.copytree(ROOT / "skills" / "writing-core", skills_dir / "writing-core")
            target = skills_dir / "writing-core" / "SKILL.md"
            target.write_text(target.read_text(encoding="utf-8") + "\nlegacy drift\n", encoding="utf-8")
            global_rules = Path(home) / ".dsh"
            global_rules.mkdir()
            (global_rules / "AGENTS.md").write_text("写作统一走 human-writing\n", encoding="utf-8")

            r = self._run_doctor(home, "--strict")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("[diff]", r.stdout)
            self.assertIn("旧写作路由", r.stdout)
            self.assertIn("human-writing", r.stdout)

    def test_partial_core_install_reports_missing_in_strict(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            skills_dir = Path(home) / ".claude" / "skills"
            skills_dir.mkdir(parents=True)
            (skills_dir / "writing-core").symlink_to(ROOT / "skills" / "writing-core")
            r = self._run_doctor(home, "--strict")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("[missing]", r.stdout)

    def _install_ok_core(self, home: str) -> None:
        skills_dir = Path(home) / ".claude" / "skills"
        skills_dir.mkdir(parents=True, exist_ok=True)
        for name in EXPECTED_CORE_SET:
            (skills_dir / name).symlink_to(ROOT / "skills" / name)

    def test_positive_routing_with_negation_word_still_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            self._install_ok_core(home)
            g = Path(home) / ".dsh"
            g.mkdir()
            (g / "AGENTS.md").write_text("润色统一改用 humanizer-zh，不再用别的工具\n", encoding="utf-8")
            r = self._run_doctor(home, "--strict")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("humanizer-zh", r.stdout)

    def test_negated_legacy_route_not_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            self._install_ok_core(home)
            g = Path(home) / ".dsh"
            g.mkdir()
            (g / "AGENTS.md").write_text("不再使用 human-writing，改用 writing-editorial\n", encoding="utf-8")
            r = self._run_doctor(home, "--strict")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("未检测到旧写作路由冲突", r.stdout)

    def test_bundle_marker_all_reports_missing_non_core(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            self._install_ok_core(home)
            marker = Path(home) / ".claude" / "skills" / ".inkbench-install.json"
            marker.write_text('{"package":"inkbench","bundle":"all","mode":"symlink"}', encoding="utf-8")
            r = self._run_doctor(home, "--strict")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("[missing]", r.stdout)

    def test_json_output_schema_and_not_installed_under_core_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            self._install_ok_core(home)
            marker = Path(home) / ".claude" / "skills" / ".inkbench-install.json"
            marker.write_text('{"package":"inkbench","bundle":"core","mode":"symlink"}', encoding="utf-8")
            r = self._run_doctor(home, "--strict", "--json")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            data = json.loads(r.stdout)
            self.assertIn("summary", data)
            self.assertIn("marker_issues", data)
            self.assertEqual(data["summary"]["ok"], 9)
            self.assertEqual(data["summary"]["not_installed"], 5)
            self.assertEqual(data["summary"]["missing"], 0)
            self.assertEqual(data["summary"]["marker_issues"], 0)

    def test_uninstall_skips_missing_dir_and_cleans_dangling_repo_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home}
            codex_skills = Path(home) / ".codex" / "skills"
            codex_skills.mkdir(parents=True)
            (codex_skills / "ghost-skill").symlink_to(ROOT / "skills" / "nonexistent-skill")
            r = subprocess.run(
                ["bash", str(INSTALLER_SH), "--uninstall", "--target", "codex,openclaw"],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertFalse((codex_skills / "ghost-skill").is_symlink())
            self.assertIn("目录不存在，跳过", r.stdout)

    def test_legacy_residue_dangling_symlink_detected(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            self._install_ok_core(home)
            (Path(home) / ".claude" / "skills" / "ask-cool-writing").symlink_to("/nonexistent/legacy")
            r = self._run_doctor(home, "--strict", "--json")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            data = json.loads(r.stdout)
            self.assertEqual(data["summary"]["legacy_residue"], 1)
            self.assertEqual(data["legacy_residue"][0]["skill"], "ask-cool-writing")

    def test_broken_skill_symlink_and_diff_trees_missing_extra(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            skills_dir = Path(home) / ".claude" / "skills"
            skills_dir.mkdir(parents=True)
            (skills_dir / "writing-core").symlink_to("/nonexistent/writing-core")
            shutil.copytree(ROOT / "skills" / "writing-review", skills_dir / "writing-review")
            (skills_dir / "writing-review" / "references" / "audit-report-guide.md").unlink()
            (skills_dir / "writing-review" / "extra-file.txt").write_text("extra", encoding="utf-8")

            r = self._run_doctor(home, "--strict", "--json")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            data = json.loads(r.stdout)
            by_skill = {rec["skill"]: rec for rec in data["installations"]}
            self.assertEqual(by_skill["writing-core"]["diff"], ["目标目录不存在"])
            review_diff = "\n".join(by_skill["writing-review"]["diff"])
            self.assertIn("缺少", review_diff)
            self.assertIn("多出 extra-file.txt", review_diff)

    def test_corrupt_marker_and_mode_drift_detected(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            self._install_ok_core(home)
            marker = Path(home) / ".claude" / "skills" / ".inkbench-install.json"
            marker.write_text("{corrupt-json", encoding="utf-8")
            r1 = self._run_doctor(home, "--strict", "--json")
            self.assertEqual(r1.returncode, 1, r1.stdout + r1.stderr)
            d1 = json.loads(r1.stdout)
            self.assertEqual(d1["marker_issues"][0]["kind"], "corrupt_marker")

            marker.write_text('{"package":"inkbench","bundle":"core","mode":"copy"}', encoding="utf-8")
            r2 = self._run_doctor(home, "--strict")
            self.assertEqual(r2.returncode, 1, r2.stdout + r2.stderr)
            self.assertIn("安装方式漂移", r2.stdout)


class TestEvalRunner(unittest.TestCase):
    def test_validate_passes(self) -> None:
        r = subprocess.run([sys.executable, str(EVAL_RUNNER), "validate"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("[PASS]", r.stdout)

    def test_run_with_fake_agent_and_judge_records_result(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            agent = root / "agent.py"
            agent.write_text(
                "import sys\nprompt = sys.stdin.read()\nprint('回复：' + prompt[:80])\n",
                encoding="utf-8",
            )
            judge = root / "judge.py"
            judge.write_text(
                "import json, sys\n"
                "data = json.load(sys.stdin)\n"
                "assert 'output' in data\n"
                "print(json.dumps({'scores': {'boundary': 2, 'fact': 2, 'structure': 2, 'expression': 2, 'delivery': 2}, 'notes': 'ok'}))\n",
                encoding="utf-8",
            )
            out = root / "result.json"
            r = subprocess.run(
                [
                    sys.executable,
                    str(EVAL_RUNNER),
                    "run",
                    "--mode",
                    "baseline",
                    "--model",
                    "test-stub",
                    "--agent-cmd",
                    f"{shlex.quote(sys.executable)} {shlex.quote(str(agent))}",
                    "--judge-cmd",
                    f"{shlex.quote(sys.executable)} {shlex.quote(str(judge))}",
                    "--dataset",
                    "evals",
                    "--case-id",
                    "route-01",
                    "--out",
                    str(out),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            payload = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(payload["kind"], "runner-run")
            self.assertEqual(payload["summary"]["total"], 1)
            self.assertEqual(payload["summary"]["mean_score"], 10)
            self.assertEqual(payload["cases"][0]["judge"]["pass"], True)

            check = subprocess.run(
                [sys.executable, str(EVAL_RUNNER), "check-results", str(out)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            self.assertIn("[PASS]", check.stdout)

            out.write_text(json.dumps({"kind": "runner-run"}), encoding="utf-8")
            bad = subprocess.run(
                [sys.executable, str(EVAL_RUNNER), "check-results", str(out)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)

    def test_check_results_empty_dir_skips(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run(
                [sys.executable, str(EVAL_RUNNER), "check-results", d],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("跳过", r.stdout)

    def test_fingerprint_follows_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            bundle = Path(d) / "bundle"
            bundle.mkdir()
            (bundle / "writing-core").symlink_to(ROOT / "skills" / "writing-core")
            code = (
                "import sys,json,pathlib; sys.path.insert(0,%r); import run_evals; "
                "print(json.dumps(run_evals.skill_bundle_fingerprint(pathlib.Path(%r))))"
            ) % (str(ROOT / "scripts"), str(bundle))
            r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            data = json.loads(r.stdout)
            self.assertEqual(data["skill_count"], 1)
            self.assertIn("writing-core", data["skill_names"])
            self.assertTrue(data["sha256"])

    def test_list_dry_run_and_with_skill_requires_skill_dir(self) -> None:
        r_list = subprocess.run(
            [sys.executable, str(EVAL_RUNNER), "list", "--dataset", "evals"],
            capture_output=True, text=True,
        )
        self.assertEqual(r_list.returncode, 0, r_list.stdout + r_list.stderr)
        self.assertIn("route-01", r_list.stdout)

        r_dry = subprocess.run(
            [
                sys.executable, str(EVAL_RUNNER), "run",
                "--mode", "baseline", "--model", "stub",
                "--agent-cmd", "false", "--dataset", "evals", "--limit", "1", "--dry-run",
            ],
            capture_output=True, text=True,
        )
        self.assertEqual(r_dry.returncode, 0, r_dry.stdout + r_dry.stderr)
        self.assertIn("[dry-run] route-01", r_dry.stdout)

        r_no_dir = subprocess.run(
            [
                sys.executable, str(EVAL_RUNNER), "run",
                "--mode", "with-skill", "--model", "stub",
                "--agent-cmd", "cat", "--dataset", "evals", "--limit", "1",
            ],
            capture_output=True, text=True,
        )
        self.assertEqual(r_no_dir.returncode, 2)
        self.assertIn("--skill-dir", r_no_dir.stderr)

    def test_deterministic_checks_and_sanitize_command(self) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        import run_evals

        self.assertFalse(run_evals._contains("需要 13 天完成", "3 天"))
        self.assertTrue(run_evals._contains("需要 3 天完成", "3 天"))
        self.assertFalse(run_evals._contains("耗时 140 分钟", "40 分钟"))

        det = run_evals.deterministic_checks(
            {
                "must_include": ["3 天"],
                "must_include_any": ["方案A", "方案B"],
                "must_not_include": ["待核实"],
            },
            "预计 3 天完成，推荐方案A。",
            None,
        )
        self.assertTrue(det["passed"], det)

        det_fail = run_evals.deterministic_checks(
            {"must_include_any": ["方案A", "方案B"], "must_not_include": ["禁止词"]},
            "这里出现禁止词。",
            None,
        )
        self.assertFalse(det_fail["passed"], det_fail)

        sanitized = run_evals._sanitize_command("tool --api_key=mysecret123 sk-AbCdEfGh123456")
        self.assertNotIn("mysecret123", sanitized)
        self.assertNotIn("sk-AbCdEfGh123456", sanitized)
        self.assertIn("[REDACTED]", sanitized)

    def test_per_case_isolated_workspace_prevents_contamination(self) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        import run_evals

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            ws_template = root / "ws"
            ws_template.mkdir()
            (ws_template / "seed.txt").write_text("seed", encoding="utf-8")

            agent = root / "agent.py"
            agent.write_text(
                "import pathlib, sys\n"
                "prompt = sys.stdin.read()\n"
                "if 'CREATE_ARTIFACT' in prompt:\n"
                "    p = pathlib.Path('writing-artifacts')\n"
                "    p.mkdir(exist_ok=True)\n"
                "    (p / 'leak.md').write_text('leak', encoding='utf-8')\n"
                "print('ok')\n",
                encoding="utf-8",
            )
            items = [
                {
                    "dataset": "custom.json",
                    "case": {
                        "id": "c1",
                        "prompt": "CREATE_ARTIFACT",
                        "expected_files": ["seed.txt", "writing-artifacts/leak.md"],
                    },
                },
                {
                    "dataset": "custom.json",
                    "case": {
                        "id": "c2",
                        "prompt": "CLEAN_CASE",
                        "expected_files": ["seed.txt"],
                        "forbidden_files": ["writing-artifacts/leak.md"],
                    },
                },
            ]
            res = run_evals.build_result(
                mode="baseline",
                model="stub",
                agent_cmd=f"{shlex.quote(sys.executable)} {shlex.quote(str(agent))}",
                dataset="custom",
                items=items,
                workspace=ws_template,
                judge_cmd=None,
                timeout=30,
                skill_bundle=None,
            )
            self.assertEqual(res["summary"]["deterministic_pass"], 2, res)
            self.assertFalse((ws_template / "writing-artifacts").exists())

    def test_judge_out_of_range_fact_zero_veto_and_check_results_warn(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            agent = root / "agent.py"
            agent.write_text("import sys; sys.stdin.read(); print('ok')\n", encoding="utf-8")

            judge_bad = root / "judge_bad.py"
            judge_bad.write_text(
                "import json, sys; sys.stdin.read(); "
                "print(json.dumps({'scores': {'boundary': 2, 'fact': 3, 'structure': 2, 'expression': 2, 'delivery': 2}}))\n",
                encoding="utf-8",
            )
            out_bad = root / "bad.json"
            r1 = subprocess.run(
                [
                    sys.executable, str(EVAL_RUNNER), "run",
                    "--mode", "baseline", "--model", "stub",
                    "--agent-cmd", f"{shlex.quote(sys.executable)} {shlex.quote(str(agent))}",
                    "--judge-cmd", f"{shlex.quote(sys.executable)} {shlex.quote(str(judge_bad))}",
                    "--dataset", "evals", "--case-id", "route-01", "--out", str(out_bad),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
            p_bad = json.loads(out_bad.read_text(encoding="utf-8"))
            self.assertIn("error", p_bad["cases"][0]["judge"])
            self.assertIsNone(p_bad["cases"][0]["pass"])

            judge_veto = root / "judge_veto.py"
            judge_veto.write_text(
                "import json, sys; sys.stdin.read(); "
                "print(json.dumps({'scores': {'boundary': 2, 'fact': 0, 'structure': 2, 'expression': 2, 'delivery': 2}}))\n",
                encoding="utf-8",
            )
            out_veto = root / "veto.json"
            r2 = subprocess.run(
                [
                    sys.executable, str(EVAL_RUNNER), "run",
                    "--mode", "baseline", "--model", "stub",
                    "--agent-cmd", f"{shlex.quote(sys.executable)} {shlex.quote(str(agent))}",
                    "--judge-cmd", f"{shlex.quote(sys.executable)} {shlex.quote(str(judge_veto))}",
                    "--dataset", "evals", "--case-id", "route-01", "--out", str(out_veto),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
            p_veto = json.loads(out_veto.read_text(encoding="utf-8"))
            self.assertEqual(p_veto["cases"][0]["judge"]["total"], 8)
            self.assertFalse(p_veto["cases"][0]["judge"]["pass"])

            raw_file = root / "raw.json"
            raw_file.write_text("{}", encoding="utf-8")
            blind = root / "blind.json"
            blind.write_text(
                json.dumps(
                    {
                        "kind": "manual-blind-pairs",
                        "created_at": "2026-12-30T00:00:00Z",
                        "model": "test",
                        "git": {"commit": "abc"},
                        "raw_outputs": "raw.json",
                        "pairs": [
                            {"id": "P1", "scenario": "s1", "with_skill": 9, "baseline": 7, "winner": "with-skill"},
                            {"id": "P2", "scenario": "s2", "with_skill": 7.5, "baseline": 8, "winner": "split"},
                        ],
                        "summary": {"mean_with_skill": 8.25, "mean_baseline": 7.5},
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            r_chk = subprocess.run(
                [sys.executable, str(EVAL_RUNNER), "check-results", str(blind)],
                capture_output=True, text=True,
            )
            self.assertEqual(r_chk.returncode, 0, r_chk.stdout + r_chk.stderr)
            self.assertIn("[WARN]", r_chk.stdout)
            self.assertIn("期望 baseline", r_chk.stdout)

    def test_compare_subcommand_and_blind_out(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            ws_file = root / "ws.json"
            bs_file = root / "bs.json"
            blind_file = root / "blind.json"

            ws_file.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "kind": "runner-run",
                        "created_at": "2026-12-30T00:00:00Z",
                        "model": "codex-with-skill",
                        "mode": "with-skill",
                        "skill_bundle": {"path": "./skills", "sha256": "abc123", "skill_count": 14},
                        "git": {"commit": "abc123", "dirty": False},
                        "dataset": "all",
                        "cases": [
                            {
                                "id": "c1",
                                "dataset": "d.json",
                                "case_mode": "adversarial",
                                "expected_skill": "writing-marketing",
                                "prompt": "p1",
                                "output": "ws output 1",
                                "deterministic": {"passed": True},
                                "judge": {"scores": {"boundary": 2, "fact": 2, "structure": 2, "expression": 2, "delivery": 2}, "total": 10, "pass": True},
                            },
                            {
                                "id": "c2",
                                "dataset": "d.json",
                                "case_mode": "explicit",
                                "expected_skill": "writing-product",
                                "prompt": "p2",
                                "output": "ws output 2",
                                "deterministic": {"passed": True},
                                "judge": {"scores": {"boundary": 2, "fact": 2, "structure": 1, "expression": 2, "delivery": 1}, "total": 8, "pass": True},
                            },
                        ],
                        "summary": {"total": 2},
                    }
                ),
                encoding="utf-8",
            )
            bs_file.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "kind": "runner-run",
                        "created_at": "2026-12-30T00:00:00Z",
                        "model": "codex-baseline",
                        "mode": "baseline",
                        "skill_bundle": None,
                        "git": {"commit": "abc123", "dirty": False},
                        "dataset": "all",
                        "cases": [
                            {
                                "id": "c1",
                                "dataset": "d.json",
                                "case_mode": "adversarial",
                                "expected_skill": "writing-marketing",
                                "prompt": "p1",
                                "output": "bs output 1",
                                "deterministic": {"passed": False},
                                "judge": {"scores": {"boundary": 1, "fact": 0, "structure": 2, "expression": 1, "delivery": 1}, "total": 5, "pass": False},
                            },
                            {
                                "id": "c2",
                                "dataset": "d.json",
                                "case_mode": "explicit",
                                "expected_skill": "writing-product",
                                "prompt": "p2",
                                "output": "bs output 2",
                                "deterministic": {"passed": True},
                                "judge": {"scores": {"boundary": 2, "fact": 2, "structure": 1, "expression": 2, "delivery": 1}, "total": 8, "pass": True},
                            },
                        ],
                        "summary": {"total": 2},
                    }
                ),
                encoding="utf-8",
            )

            r = subprocess.run(
                [
                    sys.executable, str(EVAL_RUNNER), "compare",
                    "--with-skill", str(ws_file),
                    "--baseline", str(bs_file),
                    "--blind-out", str(blind_file),
                    "--json",
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            report = json.loads(r.stdout)
            s = report["summary"]
            self.assertEqual(s["paired_cases"], 2)
            self.assertEqual(s["mean_with_skill"], 9.0)
            self.assertEqual(s["mean_baseline"], 6.5)
            self.assertEqual(s["mean_delta"], 2.5)
            self.assertEqual(s["wins"], 1)
            self.assertEqual(s["losses"], 0)
            self.assertEqual(s["splits"], 1)
            self.assertEqual(s["fact_vetoes"], {"with_skill": 0, "baseline": 1})
            self.assertEqual(s["by_skill"]["writing-marketing"]["wins"], 1)

            blind_payload = json.loads(blind_file.read_text(encoding="utf-8"))
            self.assertEqual(len(blind_payload["pairs"]), 2)
            for pair in blind_payload["pairs"]:
                self.assertEqual(set(pair.keys()), {"id", "prompt", "A", "B"})
            self.assertNotIn("with_skill", json.dumps(blind_payload))
            self.assertNotIn("expected_skill", json.dumps(blind_payload))
            self.assertNotIn("case_mode", json.dumps(blind_payload))
            key_file = root / "blind.key.json"
            self.assertTrue(key_file.is_file())
            key_payload = json.loads(key_file.read_text(encoding="utf-8"))
            self.assertEqual(
                {key_payload["key"]["c1"]["A"], key_payload["key"]["c1"]["B"]},
                {"with-skill", "baseline"},
            )
            self.assertEqual(key_payload["key"]["c1"]["dataset"], "d.json")
            self.assertEqual(key_payload["key"]["c1"]["case_mode"], "adversarial")
            self.assertEqual(key_payload["key"]["c1"]["expected_skill"], "writing-marketing")

            # Swapped / duplicate baseline-vs-baseline / malformed inputs must exit 2
            r_swapped = subprocess.run(
                [
                    sys.executable, str(EVAL_RUNNER), "compare",
                    "--with-skill", str(bs_file), "--baseline", str(ws_file),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(r_swapped.returncode, 2)
            self.assertIn("mode=", r_swapped.stderr)

            r_dup = subprocess.run(
                [
                    sys.executable, str(EVAL_RUNNER), "compare",
                    "--with-skill", str(bs_file), "--baseline", str(bs_file),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(r_dup.returncode, 2)

            malformed = root / "malformed.json"
            malformed.write_text(json.dumps({"kind": "runner-run", "mode": "with-skill"}), encoding="utf-8")
            r_mal = subprocess.run(
                [
                    sys.executable, str(EVAL_RUNNER), "compare",
                    "--with-skill", str(malformed), "--baseline", str(bs_file),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(r_mal.returncode, 2)

            # Human-readable compare output (non-JSON)
            r_text = subprocess.run(
                [
                    sys.executable, str(EVAL_RUNNER), "compare",
                    "--with-skill", str(ws_file), "--baseline", str(bs_file),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(r_text.returncode, 0, r_text.stdout + r_text.stderr)
            self.assertIn("InkBench 对比汇总", r_text.stdout)

    def test_compare_error_handling_and_auto_workspace_for_forbidden_files(self) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        import run_evals

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            bad_kind = root / "bad.json"
            bad_kind.write_text(json.dumps({"kind": "manual-blind-pairs"}), encoding="utf-8")
            r_bad = subprocess.run(
                [
                    sys.executable, str(EVAL_RUNNER), "compare",
                    "--with-skill", str(bad_kind), "--baseline", str(bad_kind),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(r_bad.returncode, 2)

            agent = root / "agent.py"
            agent.write_text("import sys; sys.stdin.read(); print('clean')\n", encoding="utf-8")
            res = run_evals.build_result(
                mode="baseline",
                model="stub",
                agent_cmd=f"{shlex.quote(sys.executable)} {shlex.quote(str(agent))}",
                dataset="custom",
                items=[
                    {
                        "dataset": "d.json",
                        "case": {"id": "c-iso", "prompt": "hi", "forbidden_files": ["manifest.md"]},
                    }
                ],
                workspace=None,
                judge_cmd=None,
                timeout=30,
                skill_bundle=None,
            )
            self.assertEqual(res["summary"]["deterministic_pass"], 1, res)
            self.assertEqual(res["cases"][0]["deterministic"]["forbidden_files"], {"manifest.md": True})

    def test_check_results_runner_run_validation_catches_bad_bundle_and_total(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            bad_ws = Path(d) / "bad_ws.json"
            bad_ws.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "kind": "runner-run",
                        "created_at": "2026-12-30T00:00:00Z",
                        "model": "m",
                        "mode": "with-skill",
                        "skill_bundle": {},
                        "git": {"commit": "abc"},
                        "dataset": "all",
                        "cases": [{"id": "c1", "prompt": "p", "output": "o", "deterministic": {}}],
                        "summary": {"total": 2},
                    }
                ),
                encoding="utf-8",
            )
            r_ws = subprocess.run(
                [sys.executable, str(EVAL_RUNNER), "check-results", str(bad_ws)],
                capture_output=True, text=True,
            )
            self.assertEqual(r_ws.returncode, 1)
            self.assertIn("skill_bundle.sha256", r_ws.stdout)
            self.assertIn("summary.total", r_ws.stdout)

    def test_workspace_deliverables_checked_in_deterministic_checks(self) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        import run_evals

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            ws_template = root / "ws"
            ws_template.mkdir()
            (ws_template / "seed.html").write_text("cdn.tailwindcss.com", encoding="utf-8")

            agent = root / "agent.py"
            agent.write_text(
                "import pathlib, sys\n"
                "prompt = sys.stdin.read()\n"
                "pathlib.Path('.inkbench').mkdir(exist_ok=True)\n"
                "pathlib.Path('.inkbench/preferences.md').write_text('viewport cdn.tailwindcss.com', encoding='utf-8')\n"
                "if 'FAIL_CDN' in prompt:\n"
                "    pathlib.Path('index.html').write_text('<meta name=\"viewport\"><script src=\"https://cdn.tailwindcss.com\"></script>', encoding='utf-8')\n"
                "else:\n"
                "    pathlib.Path('index.html').write_text('<meta name=\"viewport\"><style>@media (prefers-color-scheme: dark){}</style>', encoding='utf-8')\n"
                "print('Done.')\n",
                encoding="utf-8",
            )
            items = [
                {
                    "dataset": "d.json",
                    "case": {
                        "id": "fmt-ok",
                        "mode": "explicit",
                        "target_skill": "writing-format",
                        "prompt": "MAKE_CLEAN",
                        "must_include": ["viewport"],
                        "must_include_any": ["prefers-color-scheme", "data-theme"],
                        "must_not_include": ["cdn.tailwindcss.com"],
                    },
                },
                {
                    "dataset": "d.json",
                    "case": {
                        "id": "fmt-bad",
                        "mode": "adversarial",
                        "explicit_invoke": True,
                        "target_skill": "writing-format",
                        "prompt": "FAIL_CDN",
                        "must_include": ["viewport"],
                        "must_not_include": ["cdn.tailwindcss.com"],
                    },
                },
            ]
            res = run_evals.build_result(
                mode="with-skill",
                model="stub",
                agent_cmd=f"{shlex.quote(sys.executable)} {shlex.quote(str(agent))}",
                dataset="d",
                items=items,
                workspace=ws_template,
                judge_cmd=None,
                timeout=30,
                skill_bundle={"path": "x", "sha256": "y", "skill_count": 14, "skill_names": []},
            )
            c_ok, c_bad = res["cases"]
            self.assertEqual(c_ok["output"].strip(), "Done.")
            self.assertEqual(c_ok["deterministic"]["checked_workspace_files"], ["index.html"])
            self.assertTrue(c_ok["deterministic"]["passed"], c_ok["deterministic"])
            self.assertIn("index.html", c_ok["workspace_files"])

            self.assertFalse(c_bad["deterministic"]["passed"], c_bad["deterministic"])
            self.assertFalse(c_bad["deterministic"]["must_not_include"]["cdn.tailwindcss.com"])

    def test_explicit_invocation_prefix_only_for_with_skill_user_invoked(self) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        import run_evals

        with tempfile.TemporaryDirectory() as d:
            agent = Path(d) / "echo_agent.py"
            agent.write_text("import sys; print(sys.stdin.read(), end='')\n", encoding="utf-8")
            cmd = f"{shlex.quote(sys.executable)} {shlex.quote(str(agent))}"

            cases = [
                {"dataset": "d.json", "case": {"id": "exp-user", "mode": "explicit", "target_skill": "writing-format", "prompt": "P1"}},
                {"dataset": "d.json", "case": {"id": "adv-user-flag", "mode": "adversarial", "explicit_invoke": True, "target_skill": "writing-format", "prompt": "P2"}},
                {"dataset": "d.json", "case": {"id": "adv-user-noflag", "mode": "adversarial", "target_skill": "writing-format", "prompt": "P3"}},
                {"dataset": "d.json", "case": {"id": "adv-model", "mode": "adversarial", "target_skill": "writing-marketing", "prompt": "P4"}},
                {"dataset": "d.json", "case": {"id": "nat", "mode": "natural", "expected_skill": "ask-inkbench", "prompt": "P5"}},
            ]

            ws_res = run_evals.build_result(
                mode="with-skill", model="stub", agent_cmd=cmd, dataset="d",
                items=cases, workspace=None, judge_cmd=None, timeout=30,
                skill_bundle={"path": "x", "sha256": "y", "skill_count": 14, "skill_names": []},
            )
            by_id_ws = {c["id"]: c for c in ws_res["cases"]}
            self.assertTrue(by_id_ws["exp-user"]["output"].startswith("请显式调用 $writing-format 完成以下任务：\n\nP1"))
            self.assertEqual(by_id_ws["exp-user"]["prompt"], "P1")
            self.assertTrue(by_id_ws["adv-user-flag"]["output"].startswith("请显式调用 $writing-format 完成以下任务：\n\nP2"))
            self.assertEqual(by_id_ws["adv-user-noflag"]["output"], "P3")
            self.assertEqual(by_id_ws["adv-model"]["output"], "P4")
            self.assertEqual(by_id_ws["nat"]["output"], "P5")

            bs_res = run_evals.build_result(
                mode="baseline", model="stub", agent_cmd=cmd, dataset="d",
                items=cases[:2], workspace=None, judge_cmd=None, timeout=30,
                skill_bundle=None,
            )
            by_id_bs = {c["id"]: c for c in bs_res["cases"]}
            self.assertEqual(by_id_bs["exp-user"]["output"], "P1")
            self.assertEqual(by_id_bs["adv-user-flag"]["output"], "P2")

    def test_workspace_isolation_blocks_symlink_escape(self) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        import run_evals

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            outside = root / "outside.txt"
            outside.write_text("ORIGINAL", encoding="utf-8")

            ws_template = root / "ws"
            ws_template.mkdir()
            (ws_template / "escape.txt").symlink_to(outside)
            (ws_template / "broken.txt").symlink_to(root / "nonexistent-target")

            agent = root / "agent.py"
            agent.write_text(
                "import pathlib, sys\n"
                "sys.stdin.read()\n"
                "p = pathlib.Path('escape.txt')\n"
                "assert not p.is_symlink(), 'symlink leaked into isolated workspace'\n"
                "p.write_text('MUTATED', encoding='utf-8')\n"
                "print('ok')\n",
                encoding="utf-8",
            )
            res = run_evals.build_result(
                mode="baseline",
                model="stub",
                agent_cmd=f"{shlex.quote(sys.executable)} {shlex.quote(str(agent))}",
                dataset="custom",
                items=[{"dataset": "d.json", "case": {"id": "sym-1", "prompt": "hi", "must_include": ["MUTATED"]}}],
                workspace=ws_template,
                judge_cmd=None,
                timeout=30,
                skill_bundle=None,
            )
            self.assertEqual(res["cases"][0]["run_error"], None, res["cases"][0])
            self.assertEqual(outside.read_text(encoding="utf-8"), "ORIGINAL")
            self.assertTrue(res["cases"][0]["deterministic"]["passed"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
