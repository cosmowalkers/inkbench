#!/usr/bin/env python3
"""Automated regression tests for InkBench scripts (validate_skills, check_format, install.sh)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "scripts" / "validate_skills.py"
CHECKER = ROOT / "skills" / "writing-format" / "scripts" / "check_format.py"
INSTALLER_SH = ROOT / "scripts" / "install.sh"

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


class TestCheckFormat(unittest.TestCase):
    def _run_checker(self, path: Path) -> tuple[int, dict]:
        r = subprocess.run(
            [sys.executable, str(CHECKER), "--json", str(path)],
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
                "# Title\n\n### Skipped H2\n\nBare []() link.\n\n```python\nunclosed\n",
                encoding="utf-8",
            )
            rc, data = self._run_checker(p)
            self.assertEqual(rc, 1, data)
            joined = "\n".join(data["errors"])
            self.assertIn("跳级", joined)
            self.assertIn("空链接", joined)
            self.assertIn("未闭合", joined)

    def test_html_external_deps_and_warnings(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.html"
            p.write_text(
                "<!DOCTYPE html><html><head>\n"
                '<link rel="stylesheet" href="//cdn.example.com/a.css">\n'
                '<style>@import "https://cdn.example.com/b.css";'
                "@font-face { src: url(https://cdn.example.com/f.woff2); }</style>\n"
                "</head><body><!-- try { comment } -->"
                "<script>function retry(){ localStorage.getItem('x'); }</script>"
                "</body></html>\n",
                encoding="utf-8",
            )
            rc, data = self._run_checker(p)
            self.assertEqual(rc, 1, data)
            self.assertEqual(len(data["errors"]), 4, data["errors"])
            self.assertTrue(any("CSS 自定义语义变量" in w for w in data["warnings"]))
            self.assertTrue(any("localStorage" in w for w in data["warnings"]))

    def test_html_clean_and_code_examples_pass(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ok.html"
            p.write_text(
                "<!DOCTYPE html><html><head>"
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                "<style>:root { --bg: #fff; --fg: #111; }</style></head>"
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

            # Now switch to symlink mode: real directories must be replaced cleanly, not nested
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
