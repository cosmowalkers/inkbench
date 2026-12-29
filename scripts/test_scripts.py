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


if __name__ == "__main__":
    unittest.main(verbosity=2)
