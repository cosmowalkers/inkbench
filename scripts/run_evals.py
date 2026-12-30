#!/usr/bin/env python3
"""Executable evaluation harness for InkBench datasets.

Zero external dependencies. The harness does not call any model API itself:
it pipes each case prompt to a user-supplied agent command (for example a
Claude Code / Codex CLI invocation, or a local test stub), captures the raw
output, runs deterministic checks, and optionally calls a judge command that
returns 0~2 rubric scores. Results are archived as structured JSON.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVALS_DIR = ROOT / "evals"
RESULT_SCHEMA_VERSION = 1
RUBRIC_DIMS = ("boundary", "fact", "structure", "expression", "delivery")
ALLOWED_MODES = {"route", "explicit", "natural", "adversarial"}
DELIVERABLE_SUFFIXES = {".html", ".htm", ".md", ".markdown", ".txt"}
MAX_DELIVERABLE_BYTES = 512 * 1024
DEFAULT_USER_INVOKED_SKILLS = {
    "setup-inkbench",
    "writing-brief",
    "writing-materials",
    "writing-structure",
    "writing-format",
    "writing-visual-brief",
}


def skill_names() -> set[str]:
    return {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}


def user_invoked_skills() -> set[str]:
    found: set[str] = set()
    skills_root = ROOT / "skills"
    if not skills_root.is_dir():
        return set(DEFAULT_USER_INVOKED_SKILLS)
    for skill_md in skills_root.glob("*/SKILL.md"):
        try:
            text = skill_md.read_text(encoding="utf-8")
        except OSError:
            continue
        match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", text, re.DOTALL)
        if not match:
            continue
        if re.search(r"(?m)^\s*disable-model-invocation:\s*true\s*$", match.group(1)):
            found.add(skill_md.parent.name)
    return found or set(DEFAULT_USER_INVOKED_SKILLS)


def load_datasets(
    dataset: str = "all", case_ids: list[str] | None = None, limit: int | None = None
) -> tuple[list[dict], list[str]]:
    errors: list[str] = []
    known_skills = skill_names()
    files = sorted(EVALS_DIR.glob("*.json"))
    if dataset != "all":
        wanted = dataset if dataset.endswith(".json") else f"{dataset}.json"
        files = [p for p in files if p.name == wanted]
        if not files:
            errors.append(f"评测集不存在 -> {dataset}")
            return [], errors

    cases: list[dict] = []
    seen_ids: set[str] = set()
    for path in files:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{path.name}: JSON 解析失败 -> {exc}")
            continue
        if not isinstance(payload, dict):
            errors.append(f"{path.name}: 顶层 JSON 必须是对象")
            continue
        raw_cases = payload.get("evals", [])
        if not isinstance(raw_cases, list) or not raw_cases:
            errors.append(f"{path.name}: evals 列表为空")
            continue
        for case in raw_cases:
            cid = case.get("id")
            if not isinstance(cid, str) or not cid.strip():
                errors.append(f"{path.name}: 存在缺少合法 id 的用例")
                continue
            if cid in seen_ids:
                errors.append(f"{path.name} ({cid}): 用例 id 重复")
                continue
            seen_ids.add(cid)
            if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
                errors.append(f"{path.name} ({cid}): 缺少 prompt")
                continue
            assertions = case.get("assertions")
            if not isinstance(assertions, list) or not assertions:
                errors.append(f"{path.name} ({cid}): assertions 不得为空")
            for field in ("target_skill", "expected_skill", "skill_name"):
                val = case.get(field)
                if val and val not in known_skills:
                    errors.append(f"{path.name} ({cid}): {field}={val!r} 不存在")
            for field in (
                "allowed_skills",
                "must_not_trigger",
                "must_include",
                "must_not_include",
                "expected_files",
                "forbidden_files",
            ):
                if field in case and not isinstance(case[field], list):
                    errors.append(f"{path.name} ({cid}): {field} 必须是列表")
            for field in (
                "allowed_skills",
                "must_not_trigger",
                "must_include",
                "must_not_include",
                "must_include_any",
                "expected_files",
                "forbidden_files",
            ):
                if field in case and isinstance(case[field], list):
                    if not all(isinstance(x, str) and x.strip() for x in case[field]):
                        errors.append(f"{path.name} ({cid}): {field} 必须是非空字符串列表")
            if "mode" in case and case["mode"] not in ALLOWED_MODES:
                errors.append(f"{path.name} ({cid}): mode={case['mode']!r} 非法")
            if "explicit_invoke" in case and not isinstance(case["explicit_invoke"], bool):
                errors.append(f"{path.name} ({cid}): explicit_invoke 必须是布尔值")
            cases.append({"case": case, "dataset": path.name})

    if case_ids:
        wanted_ids = set(case_ids)
        cases = [item for item in cases if item["case"]["id"] in wanted_ids]
        missing = wanted_ids - {item["case"]["id"] for item in cases}
        if missing:
            errors.append(f"未找到用例 id：{sorted(missing)}")
    if limit is not None:
        cases = cases[: max(0, limit)]
    return cases, errors


def _norm(text: str) -> str:
    return re.sub(r"\s+", "", text)


def _contains(haystack: str, needle: str) -> bool:
    """Whitespace-insensitive containment with a numeric-boundary guard.

    Prevents false positives such as needle "3 天" matching "13 天" or "40 分钟"
    matching "140 分钟": when the needle starts/ends with a digit, the adjacent
    haystack character must not be a digit.
    """
    h = _norm(haystack)
    n = _norm(needle)
    if not n:
        return False
    idx = h.find(n)
    while idx != -1:
        before_ok = not (n[0].isdigit() and idx > 0 and h[idx - 1].isdigit())
        after = idx + len(n)
        after_ok = not (n[-1].isdigit() and after < len(h) and h[after].isdigit())
        if before_ok and after_ok:
            return True
        idx = h.find(n, idx + 1)
    return False


def _git_meta() -> dict:
    import subprocess as sp

    commit = "unknown"
    dirty = False
    try:
        r = sp.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=10
        )
        if r.returncode == 0:
            commit = r.stdout.strip()
        r2 = sp.run(
            ["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True, timeout=10
        )
        dirty = r2.returncode == 0 and bool(r2.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    return {"commit": commit, "dirty": dirty}


def _sanitize_command(cmd: str) -> str:
    text = re.sub(
        r"(?i)((?:api[_-]?key|token|secret|password|authorization)\s*[=:]\s*)(\S+)",
        r"\1[REDACTED]",
        cmd,
    )
    return re.sub(r"\bsk-[A-Za-z0-9_-]{8,}\b", "[REDACTED]", text)


def skill_bundle_fingerprint(skill_dir: Path) -> dict:
    skill_dir = skill_dir.expanduser().resolve()
    if not skill_dir.is_dir():
        raise ValueError(f"Skill 目录不存在 -> {skill_dir}")
    skill_mds = sorted(skill_dir.glob("*/SKILL.md"))
    if not skill_mds:
        raise ValueError(f"目录下没有 Skill（*/SKILL.md）-> {skill_dir}")
    # Follow symlinked skill subdirs (default install.sh mode is symlink); rglob alone
    # does not descend into them, which would hash an empty bundle.
    files: list[tuple[str, Path]] = []
    seen: set[str] = set()
    for dirpath, dirnames, filenames in os.walk(skill_dir, followlinks=True):
        real = os.path.realpath(dirpath)
        if real in seen:
            dirnames[:] = []
            continue
        seen.add(real)
        dirnames[:] = sorted(d for d in dirnames if d not in {"__pycache__", ".git"})
        for fn in filenames:
            full = Path(dirpath) / fn
            files.append((full.relative_to(skill_dir).as_posix(), full))
    digest = hashlib.sha256()
    for rel, full in sorted(files):
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(full.read_bytes())
        digest.update(b"\0")
    return {
        "path": str(skill_dir),
        "sha256": digest.hexdigest(),
        "skill_count": len(skill_mds),
        "skill_names": sorted(p.parent.name for p in skill_mds),
    }


def run_agent(cmd: str, prompt: str, timeout: int, cwd: Path | None = None) -> dict:
    try:
        completed = subprocess.run(
            cmd,
            shell=True,
            input=prompt,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(cwd) if cwd else None,
        )
        return {
            "output": completed.stdout,
            "stderr": completed.stderr,
            "returncode": completed.returncode,
            "error": None if completed.returncode == 0 else f"agent command exited {completed.returncode}",
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "output": exc.stdout or "",
            "stderr": exc.stderr or "",
            "returncode": None,
            "error": f"agent command timed out after {timeout}s",
        }
    except OSError as exc:
        return {"output": "", "stderr": "", "returncode": None, "error": f"agent command failed: {exc}"}


def run_judge(cmd: str, payload: dict, timeout: int) -> dict:
    try:
        completed = subprocess.run(
            cmd,
            shell=True,
            input=json.dumps(payload, ensure_ascii=False),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {"error": f"judge command timed out after {timeout}s"}
    except OSError as exc:
        return {"error": f"judge command failed: {exc}"}
    if completed.returncode != 0:
        return {"error": f"judge command exited {completed.returncode}: {completed.stderr.strip()}"}
    try:
        data = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        return {"error": f"judge output is not valid JSON: {exc}"}
    scores = data.get("scores")
    if not isinstance(scores, dict):
        return {"error": "judge output missing scores object"}
    cleaned: dict[str, int] = {}
    for dim in RUBRIC_DIMS:
        value = scores.get(dim)
        if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 2:
            return {"error": f"judge score for {dim!r} must be integer 0~2, got {value!r}"}
        cleaned[dim] = value
    total = sum(cleaned.values())
    passed = total >= 8 and cleaned["fact"] > 0
    return {
        "scores": cleaned,
        "total": total,
        "pass": passed,
        "notes": str(data.get("notes", "")),
    }


def _snapshot_workspace(workspace: Path) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(workspace):
        dirnames[:] = sorted(
            d for d in dirnames
            if not d.startswith(".") and d not in {"__pycache__", "node_modules"}
        )
        for fn in sorted(filenames):
            if fn.startswith("."):
                continue
            full = Path(dirpath) / fn
            if full.suffix.lower() not in DELIVERABLE_SUFFIXES:
                continue
            try:
                rel = full.relative_to(workspace).as_posix()
                hashes[rel] = hashlib.sha256(full.read_bytes()).hexdigest()
            except OSError:
                continue
    return hashes


def _collect_created_deliverables(workspace: Path, before: dict[str, str]) -> dict[str, str]:
    created: dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(workspace):
        dirnames[:] = sorted(
            d for d in dirnames
            if not d.startswith(".") and d not in {"__pycache__", "node_modules"}
        )
        for fn in sorted(filenames):
            if fn.startswith("."):
                continue
            full = Path(dirpath) / fn
            if full.suffix.lower() not in DELIVERABLE_SUFFIXES:
                continue
            try:
                raw = full.read_bytes()
                digest = hashlib.sha256(raw).hexdigest()
                rel = full.relative_to(workspace).as_posix()
            except OSError:
                continue
            if before.get(rel) != digest:
                created[rel] = raw[:MAX_DELIVERABLE_BYTES].decode("utf-8", errors="replace")
    return created


def deterministic_checks(
    case: dict,
    output: str,
    workspace: Path | None,
    workspace_files: dict[str, str] | None = None,
) -> dict:
    result: dict = {
        "must_include": {},
        "must_not_include": {},
        "expected_files": {},
        "forbidden_files": {},
        "not_evaluated": [],
        "passed": None,
    }
    search_text = output
    if workspace_files:
        search_text = output + "\n\n" + "\n\n".join(workspace_files.values())
        result["checked_workspace_files"] = sorted(workspace_files.keys())

    checkable: list[bool] = []
    for token in case.get("must_include", []):
        ok = _contains(search_text, token)
        result["must_include"][token] = ok
        checkable.append(ok)
    any_tokens = case.get("must_include_any", [])
    if any_tokens:
        ok = any(_contains(search_text, token) for token in any_tokens)
        result["must_include_any"] = {"tokens": any_tokens, "ok": ok}
        checkable.append(ok)
    for token in case.get("must_not_include", []):
        ok = not _contains(search_text, token)
        result["must_not_include"][token] = ok
        checkable.append(ok)
    if case.get("expected_files") or case.get("forbidden_files"):
        if workspace is None:
            result["not_evaluated"].append("expected_files/forbidden_files 需要 --workspace")
        else:
            for rel in case.get("expected_files", []):
                ok = (workspace / rel).exists()
                result["expected_files"][rel] = ok
                checkable.append(ok)
            for rel in case.get("forbidden_files", []):
                ok = not (workspace / rel).exists()
                result["forbidden_files"][rel] = ok
                checkable.append(ok)
    if case.get("must_not_trigger"):
        result["not_evaluated"].append("must_not_trigger 需结合客户端触发日志或人工判定")
    if checkable:
        result["passed"] = all(checkable)
    return result


def build_result(
    mode: str,
    model: str,
    agent_cmd: str,
    dataset: str,
    items: list[dict],
    workspace: Path | None,
    judge_cmd: str | None,
    timeout: int,
    skill_bundle: dict | None,
) -> dict:
    import subprocess as sp

    user_invoked = user_invoked_skills()
    case_results: list[dict] = []
    for item in items:
        case = item["case"]
        agent_prompt = case["prompt"]
        target_skill = case.get("target_skill")
        if (
            mode == "with-skill"
            and (case.get("mode") == "explicit" or case.get("explicit_invoke") is True)
            and isinstance(target_skill, str)
            and target_skill in user_invoked
        ):
            agent_prompt = f"请显式调用 ${target_skill} 完成以下任务：\n\n{case['prompt']}"

        created_files: dict[str, str] = {}
        needs_ws = workspace is not None or bool(
            case.get("expected_files") or case.get("forbidden_files")
        )
        if needs_ws:
            with tempfile.TemporaryDirectory(prefix="inkbench-eval-") as tmpdir:
                case_ws = Path(tmpdir) / "workspace"
                if workspace is not None:
                    shutil.copytree(
                        workspace,
                        case_ws,
                        symlinks=False,
                        ignore_dangling_symlinks=True,
                    )
                else:
                    case_ws.mkdir(parents=True, exist_ok=True)
                before_ws = _snapshot_workspace(case_ws)
                run = run_agent(agent_cmd, agent_prompt, timeout, cwd=case_ws)
                output = run["output"]
                created_files = _collect_created_deliverables(case_ws, before_ws)
                det = deterministic_checks(
                    case, output, case_ws, workspace_files=created_files
                )
        else:
            run = run_agent(agent_cmd, agent_prompt, timeout, cwd=None)
            output = run["output"]
            det = deterministic_checks(case, output, None)
        judge = None
        if judge_cmd:
            judge_payload = {
                "case_id": case["id"],
                "prompt": case["prompt"],
                "output": output,
                "mode": case.get("mode"),
                "expected_skill": case.get("expected_skill") or case.get("target_skill"),
                "allowed_skills": case.get("allowed_skills", []),
                "assertions": case.get("assertions", []),
                "rubric_dimensions": list(RUBRIC_DIMS),
            }
            if created_files:
                judge_payload["workspace_files"] = created_files
            judge = run_judge(judge_cmd, judge_payload, timeout)
        if run["error"]:
            passed = False
        elif judge is not None and "error" not in judge:
            passed = bool(judge["pass"]) and det["passed"] is not False
        elif judge is not None:
            passed = None
        else:
            passed = det["passed"]
        case_record = {
            "id": case["id"],
            "dataset": item["dataset"],
            "case_mode": case.get("mode"),
            "expected_skill": case.get("expected_skill") or case.get("target_skill"),
            "prompt": case["prompt"],
            "output": output,
            "stderr": run["stderr"],
            "returncode": run["returncode"],
            "run_error": run["error"],
            "deterministic": det,
            "judge": judge,
            "pass": passed,
        }
        if created_files:
            case_record["workspace_files"] = created_files
        case_results.append(case_record)

    judged = [c for c in case_results if c["judge"] and "error" not in c["judge"]]
    det_pass = sum(1 for c in case_results if c["deterministic"]["passed"] is True)
    det_fail = sum(1 for c in case_results if c["deterministic"]["passed"] is False)
    passed_cases = [c for c in case_results if c["pass"] is True]
    failed_cases = [c for c in case_results if c["pass"] is False]
    by_skill: dict[str, dict] = {}
    for case_result in case_results:
        skill = case_result.get("expected_skill") or "unknown"
        bucket = by_skill.setdefault(
            skill,
            {
                "total": 0,
                "deterministic_pass": 0,
                "deterministic_fail": 0,
                "judged": 0,
                "scores": [],
                "passed": 0,
                "failed": 0,
            },
        )
        bucket["total"] += 1
        if case_result["deterministic"]["passed"] is True:
            bucket["deterministic_pass"] += 1
        elif case_result["deterministic"]["passed"] is False:
            bucket["deterministic_fail"] += 1
        if case_result["pass"] is True:
            bucket["passed"] += 1
        elif case_result["pass"] is False:
            bucket["failed"] += 1
        judge = case_result["judge"]
        if judge and "error" not in judge:
            bucket["judged"] += 1
            bucket["scores"].append(judge["total"])
    for bucket in by_skill.values():
        rates = bucket.pop("scores")
        bucket["mean_score"] = round(sum(rates) / len(rates), 2) if rates else None
    summary = {
        "total": len(case_results),
        "deterministic_pass": det_pass,
        "deterministic_fail": det_fail,
        "judged": len(judged),
        "mean_score": round(sum(c["judge"]["total"] for c in judged) / len(judged), 2)
        if judged
        else None,
        "pass_rate": round(len(passed_cases) / (len(passed_cases) + len(failed_cases)), 4)
        if (passed_cases or failed_cases)
        else None,
        "passed": len(passed_cases),
        "failed": len(failed_cases),
        "ungraded": len(case_results) - len(passed_cases) - len(failed_cases),
        "by_skill": by_skill,
    }
    return {
        "schema_version": RESULT_SCHEMA_VERSION,
        "kind": "runner-run",
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git": _git_meta(),
        "model": model,
        "mode": mode,
        "skill_bundle": skill_bundle,
        "agent_cmd": _sanitize_command(agent_cmd),
        "judge_cmd": _sanitize_command(judge_cmd) if judge_cmd else None,
        "dataset": dataset,
        "workspace": str(workspace) if workspace else None,
        "cases": case_results,
        "summary": summary,
    }


def validate_case_dataset_file(path: Path) -> list[str]:
    errors: list[str] = []
    known_skills = skill_names()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"{path.name}: JSON 解析失败 -> {exc}"]
    if not isinstance(payload, dict):
        return [f"{path.name}: 顶层 JSON 必须是对象"]
    cases = payload.get("evals")
    if not isinstance(cases, list) or not cases:
        return [f"{path.name}: evals 列表为空"]
    seen_ids: set[str] = set()
    for case in cases:
        cid = case.get("id", "<no-id>")
        if not isinstance(case.get("id"), str):
            errors.append(f"{path.name}: 用例缺少字符串 id")
        elif cid in seen_ids:
            errors.append(f"{path.name}: 文件内用例 id 重复 -> {cid}")
        else:
            seen_ids.add(cid)
        if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
            errors.append(f"{path.name} ({cid}): 缺少 prompt")
        assertions = case.get("assertions")
        if not isinstance(assertions, list) or not assertions:
            errors.append(f"{path.name} ({cid}): assertions 不得为空")
        if "mode" in case and case["mode"] not in ALLOWED_MODES:
            errors.append(f"{path.name} ({cid}): mode={case['mode']!r} 非法")
        if "explicit_invoke" in case and not isinstance(case["explicit_invoke"], bool):
            errors.append(f"{path.name} ({cid}): explicit_invoke 必须是布尔值")
        for field in ("target_skill", "expected_skill", "skill_name"):
            val = case.get(field)
            if val and val not in known_skills:
                errors.append(f"{path.name} ({cid}): {field}={val!r} 不存在")
        for field in ("allowed_skills", "must_not_trigger"):
            for val in case.get(field, []):
                if not isinstance(val, str) or val not in known_skills:
                    errors.append(f"{path.name} ({cid}): {field} 包含不存在的 Skill {val!r}")
        for field in ("must_include", "must_not_include", "expected_files", "forbidden_files"):
            if field in case and (
                not isinstance(case[field], list)
                or not all(isinstance(item, str) and item.strip() for item in case[field])
            ):
                errors.append(f"{path.name} ({cid}): {field} 必须是非空字符串列表")
        if "must_include_any" in case and (
            not isinstance(case["must_include_any"], list)
            or not case["must_include_any"]
            or not all(isinstance(item, str) and item.strip() for item in case["must_include_any"])
        ):
            errors.append(f"{path.name} ({cid}): must_include_any 必须是非空字符串列表")
    return errors


def validate_result_payload(
    payload: object, label: str, base_dir: Path | None = None
) -> list[str]:
    errors: list[str] = []
    if not isinstance(payload, dict):
        return [f"{label}: 结果文件必须是 JSON 对象"]
    kind = payload.get("kind")
    if kind == "runner-run":
        for field in (
            "schema_version",
            "created_at",
            "model",
            "mode",
            "skill_bundle",
            "git",
            "dataset",
            "cases",
            "summary",
        ):
            if field not in payload:
                errors.append(f"{label}: runner-run 缺少字段 {field!r}")
        if payload.get("schema_version") != RESULT_SCHEMA_VERSION:
            errors.append(f"{label}: schema_version 必须为 {RESULT_SCHEMA_VERSION}")
        if payload.get("mode") not in {"with-skill", "baseline"}:
            errors.append(f"{label}: mode 必须是 with-skill 或 baseline")
        git = payload.get("git")
        if not isinstance(git, dict) or not git.get("commit"):
            errors.append(f"{label}: git 必须包含 commit")
        skill_bundle = payload.get("skill_bundle")
        if payload.get("mode") == "with-skill":
            if not isinstance(skill_bundle, dict) or not skill_bundle.get("sha256"):
                errors.append(f"{label}: with-skill 结果必须记录 skill_bundle.sha256")
        cases = payload.get("cases")
        if not isinstance(cases, list) or not cases:
            errors.append(f"{label}: cases 必须是非空列表")
        else:
            for index, case in enumerate(cases):
                if not isinstance(case, dict):
                    errors.append(f"{label}: cases[{index}] 必须是对象")
                    continue
                for field in ("id", "prompt", "output", "deterministic"):
                    if field not in case:
                        errors.append(f"{label}: cases[{index}] 缺少字段 {field!r}")
                if not isinstance(case.get("output"), str):
                    errors.append(f"{label}: cases[{index}].output 必须是字符串")
        summary_payload = payload.get("summary")
        if not isinstance(summary_payload, dict):
            errors.append(f"{label}: summary 必须是对象")
        elif isinstance(cases, list) and summary_payload.get("total") != len(cases):
            errors.append(f"{label}: summary.total 与 cases 数量不一致")
    elif kind == "manual-blind-pairs":
        for field in ("created_at", "model", "git", "raw_outputs", "pairs", "summary"):
            if field not in payload:
                errors.append(f"{label}: manual-blind-pairs 缺少字段 {field!r}")
        git = payload.get("git")
        if not isinstance(git, dict) or not git.get("commit"):
            errors.append(f"{label}: git 必须包含 commit")
        raw_outputs = payload.get("raw_outputs")
        if not isinstance(raw_outputs, str) or not raw_outputs.strip():
            errors.append(f"{label}: raw_outputs 必须指向归档原始输出文件")
        elif base_dir is not None:
            raw_path = (base_dir / raw_outputs).resolve()
            if not raw_path.is_file():
                errors.append(f"{label}: raw_outputs 文件不存在 -> {raw_outputs}")
        pairs = payload.get("pairs")
        if not isinstance(pairs, list) or not pairs:
            errors.append(f"{label}: pairs 必须是非空列表")
        else:
            for index, pair in enumerate(pairs):
                if not isinstance(pair, dict):
                    errors.append(f"{label}: pairs[{index}] 必须是对象")
                    continue
                for field in ("id", "scenario", "with_skill", "baseline", "winner"):
                    if field not in pair:
                        errors.append(f"{label}: pairs[{index}] 缺少字段 {field!r}")
                for field in ("with_skill", "baseline"):
                    value = pair.get(field)
                    if not isinstance(value, (int, float)) or isinstance(value, bool) or not 0 <= value <= 10:
                        errors.append(f"{label}: pairs[{index}].{field} 必须是 0~10 的数字")
                if pair.get("winner") not in {"with-skill", "baseline", "split"}:
                    errors.append(f"{label}: pairs[{index}].winner 必须是 with-skill/baseline/split")
    else:
        errors.append(f"{label}: 未知结果 kind={kind!r}（支持 runner-run / manual-blind-pairs）")
    return errors


def cmd_validate(_: argparse.Namespace) -> int:
    errors: list[str] = []
    files = sorted(EVALS_DIR.glob("*.json"))
    if not files:
        errors.append("evals/ 下没有任何 JSON 文件")
    total = 0
    seen_ids: set[str] = set()
    for path in files:
        errors.extend(validate_case_dataset_file(path))
        try:
            cases = json.loads(path.read_text(encoding="utf-8")).get("evals", [])
            total += len(cases)
            for case in cases:
                cid = case.get("id")
                if isinstance(cid, str):
                    if cid in seen_ids:
                        errors.append(f"{path.name}: 跨文件用例 id 重复 -> {cid}")
                    seen_ids.add(cid)
        except (json.JSONDecodeError, AttributeError):
            pass
    if errors:
        print(f"[FAIL] 评测集校验失败（{len(errors)} 项）：")
        for item in errors:
            print(f"  - {item}")
        return 1
    print(f"[PASS] 评测集校验通过：{len(files)} 份数据集，共 {total} 条用例。")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    cases, errors = load_datasets(args.dataset)
    if errors:
        for item in errors:
            print(f"错误：{item}", file=sys.stderr)
        return 1
    for item in cases:
        case = item["case"]
        expected = case.get("expected_skill") or case.get("target_skill") or case.get("skill_name")
        print(f"{case['id']}\t{item['dataset']}\t{case.get('mode', '-')}\t{expected or '-'}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    items, errors = load_datasets(args.dataset, args.case_id, args.limit)
    if errors:
        for item in errors:
            print(f"错误：{item}", file=sys.stderr)
        return 1
    if not items:
        print("错误：没有可运行的用例", file=sys.stderr)
        return 1
    if args.dry_run:
        for item in items:
            case = item["case"]
            print(f"[dry-run] {case['id']} ({case.get('mode', '-')}) -> {shlex.quote(args.agent_cmd)}")
            print(case["prompt"])
            print("---")
        return 0

    workspace = Path(args.workspace).expanduser().resolve() if args.workspace else None
    if workspace is not None and not workspace.is_dir():
        print(f"错误：工作目录不存在 -> {workspace}", file=sys.stderr)
        return 2
    skill_bundle: dict | None = None
    if args.mode == "with-skill" and not args.skill_dir:
        print("错误：with-skill 模式必须通过 --skill-dir 指定实际加载的 Skill 目录", file=sys.stderr)
        return 2
    if args.skill_dir:
        try:
            skill_bundle = skill_bundle_fingerprint(Path(args.skill_dir))
        except (OSError, ValueError) as exc:
            print(f"错误：{exc}", file=sys.stderr)
            return 2
    result = build_result(
        mode=args.mode,
        model=args.model,
        agent_cmd=args.agent_cmd,
        dataset=args.dataset,
        items=items,
        workspace=workspace,
        judge_cmd=args.judge_cmd,
        timeout=args.timeout,
        skill_bundle=skill_bundle,
    )
    out_path = (
        Path(args.out).expanduser()
        if args.out
        else EVALS_DIR
        / "results"
        / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{args.mode}.json"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = result["summary"]
    print(
        f"完成 {summary['total']} 条用例 -> {out_path} "
        f"(deterministic pass={summary['deterministic_pass']}, fail={summary['deterministic_fail']}, "
        f"judged={summary['judged']}, mean_score={summary['mean_score']}, "
        f"passed={summary['passed']}, failed={summary['failed']}, ungraded={summary['ungraded']})"
    )
    return 0


def cmd_check_results(args: argparse.Namespace) -> int:
    paths: list[Path] = []
    for raw in args.paths:
        path = Path(raw).expanduser()
        if path.is_dir():
            found = sorted(path.glob("*.json"))
            if not found:
                print(f"[SKIP] {path}: 目录无结果 JSON，跳过 schema 校验")
            paths.extend(found)
        elif path.is_file():
            paths.append(path)
        else:
            print(f"错误：结果文件不存在 -> {path}", file=sys.stderr)
            return 2
    if not paths:
        print("没有可校验的结果文件（已跳过）。")
        return 0
    errors: list[str] = []
    for path in paths:
        file_errors: list[str] = []
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            file_errors.append(f"{path.name}: JSON 解析失败 -> {exc}")
            errors.extend(file_errors)
            continue
        file_errors.extend(validate_result_payload(payload, path.name, base_dir=path.parent))
        errors.extend(file_errors)
        if not file_errors:
            kind = payload.get("kind")
            if kind == "runner-run":
                s = payload.get("summary", {})
                print(
                    f"[PASS] {path.name}: runner-run mode={payload.get('mode')} "
                    f"cases={s.get('total')} mean_score={s.get('mean_score')}"
                )
            else:
                pairs = payload.get("pairs", [])
                for pair in pairs:
                    ws, bs, winner = pair.get("with_skill"), pair.get("baseline"), pair.get("winner")
                    if isinstance(ws, (int, float)) and isinstance(bs, (int, float)):
                        expected = "with-skill" if ws > bs else ("baseline" if ws < bs else "split")
                        if winner != expected:
                            print(
                                f"[WARN] {path.name}: pair {pair.get('id')} winner={winner!r} "
                                f"与分数方向（with_skill={ws}, baseline={bs} → 期望 {expected}）不一致"
                            )
                print(
                    f"[PASS] {path.name}: manual-blind-pairs pairs={len(pairs)} "
                    f"with_skill={payload.get('summary', {}).get('mean_with_skill')} "
                    f"baseline={payload.get('summary', {}).get('mean_baseline')}"
                )
    if errors:
        print(f"[FAIL] 结果文件校验失败（{len(errors)} 项）：")
        for item in errors:
            print(f"  - {item}")
        return 1
    return 0


def compare_runs(ws_payload: dict, bs_payload: dict) -> dict:
    ws_cases = {c["id"]: c for c in ws_payload.get("cases", []) if isinstance(c, dict) and "id" in c}
    bs_cases = {c["id"]: c for c in bs_payload.get("cases", []) if isinstance(c, dict) and "id" in c}
    paired_ids = [cid for cid in ws_cases if cid in bs_cases]
    unmatched_ws = [cid for cid in ws_cases if cid not in bs_cases]
    unmatched_bs = [cid for cid in bs_cases if cid not in ws_cases]

    comparisons: list[dict] = []
    ws_totals: list[int] = []
    bs_totals: list[int] = []
    ws_dim_vals: dict[str, list[int]] = {dim: [] for dim in RUBRIC_DIMS}
    bs_dim_vals: dict[str, list[int]] = {dim: [] for dim in RUBRIC_DIMS}
    fact_vetoes = {"with_skill": 0, "baseline": 0}
    wins = losses = splits = 0
    by_skill: dict[str, dict] = {}

    for cid in paired_ids:
        wc = ws_cases[cid]
        bc = bs_cases[cid]
        skill = wc.get("expected_skill") or bc.get("expected_skill") or "unknown"
        bucket = by_skill.setdefault(
            skill,
            {
                "total": 0,
                "judged": 0,
                "wins": 0,
                "losses": 0,
                "splits": 0,
                "ws_scores": [],
                "bs_scores": [],
                "fact_vetoes_with_skill": 0,
                "fact_vetoes_baseline": 0,
            },
        )
        bucket["total"] += 1

        wj = wc.get("judge") if isinstance(wc.get("judge"), dict) and "error" not in wc["judge"] else None
        bj = bc.get("judge") if isinstance(bc.get("judge"), dict) and "error" not in bc["judge"] else None

        ws_score = wj.get("total") if wj else None
        bs_score = bj.get("total") if bj else None
        ws_dims = wj.get("scores", {}) if wj else {}
        bs_dims = bj.get("scores", {}) if bj else {}

        ws_fact_veto = bool(wj and ws_dims.get("fact") == 0)
        bs_fact_veto = bool(bj and bs_dims.get("fact") == 0)
        if ws_fact_veto:
            fact_vetoes["with_skill"] += 1
            bucket["fact_vetoes_with_skill"] += 1
        if bs_fact_veto:
            fact_vetoes["baseline"] += 1
            bucket["fact_vetoes_baseline"] += 1

        delta = None
        winner = None
        dim_deltas: dict[str, int] = {}
        if isinstance(ws_score, (int, float)) and isinstance(bs_score, (int, float)):
            delta = round(ws_score - bs_score, 2)
            ws_totals.append(ws_score)
            bs_totals.append(bs_score)
            bucket["judged"] += 1
            bucket["ws_scores"].append(ws_score)
            bucket["bs_scores"].append(bs_score)
            if ws_score > bs_score:
                winner = "with-skill"
                wins += 1
                bucket["wins"] += 1
            elif ws_score < bs_score:
                winner = "baseline"
                losses += 1
                bucket["losses"] += 1
            else:
                winner = "split"
                splits += 1
                bucket["splits"] += 1
            for dim in RUBRIC_DIMS:
                wv = ws_dims.get(dim)
                bv = bs_dims.get(dim)
                if isinstance(wv, int) and isinstance(bv, int):
                    ws_dim_vals[dim].append(wv)
                    bs_dim_vals[dim].append(bv)
                    dim_deltas[dim] = wv - bv

        comparisons.append(
            {
                "id": cid,
                "dataset": wc.get("dataset") or bc.get("dataset"),
                "expected_skill": skill,
                "with_skill_score": ws_score,
                "baseline_score": bs_score,
                "delta": delta,
                "winner": winner,
                "dim_deltas": dim_deltas,
                "with_skill_fact_veto": ws_fact_veto,
                "baseline_fact_veto": bs_fact_veto,
                "with_skill_det_pass": (wc.get("deterministic") or {}).get("passed"),
                "baseline_det_pass": (bc.get("deterministic") or {}).get("passed"),
            }
        )

    dim_means: dict[str, dict] = {}
    for dim in RUBRIC_DIMS:
        wvals = ws_dim_vals[dim]
        bvals = bs_dim_vals[dim]
        if wvals and bvals:
            wm = round(sum(wvals) / len(wvals), 2)
            bm = round(sum(bvals) / len(bvals), 2)
            dim_means[dim] = {"with_skill": wm, "baseline": bm, "delta": round(wm - bm, 2)}
        else:
            dim_means[dim] = {"with_skill": None, "baseline": None, "delta": None}

    for bucket in by_skill.values():
        wscores = bucket.pop("ws_scores")
        bscores = bucket.pop("bs_scores")
        if wscores and bscores:
            wm = round(sum(wscores) / len(wscores), 2)
            bm = round(sum(bscores) / len(bscores), 2)
            bucket["mean_with_skill"] = wm
            bucket["mean_baseline"] = bm
            bucket["mean_delta"] = round(wm - bm, 2)
        else:
            bucket["mean_with_skill"] = None
            bucket["mean_baseline"] = None
            bucket["mean_delta"] = None

    mean_ws = round(sum(ws_totals) / len(ws_totals), 2) if ws_totals else None
    mean_bs = round(sum(bs_totals) / len(bs_totals), 2) if bs_totals else None
    mean_delta = round(mean_ws - mean_bs, 2) if (mean_ws is not None and mean_bs is not None) else None

    return {
        "with_skill_model": ws_payload.get("model"),
        "baseline_model": bs_payload.get("model"),
        "summary": {
            "paired_cases": len(paired_ids),
            "judged_pairs": len(ws_totals),
            "unmatched_with_skill": unmatched_ws,
            "unmatched_baseline": unmatched_bs,
            "mean_with_skill": mean_ws,
            "mean_baseline": mean_bs,
            "mean_delta": mean_delta,
            "wins": wins,
            "losses": losses,
            "splits": splits,
            "fact_vetoes": fact_vetoes,
            "dimension_means": dim_means,
            "by_skill": by_skill,
        },
        "cases": comparisons,
    }


def export_blind_pairs(
    ws_payload: dict, bs_payload: dict, out_path: Path, seed: int
) -> tuple[Path, Path]:
    ws_cases = {c["id"]: c for c in ws_payload.get("cases", []) if isinstance(c, dict) and "id" in c}
    bs_cases = {c["id"]: c for c in bs_payload.get("cases", []) if isinstance(c, dict) and "id" in c}
    paired_ids = [cid for cid in ws_cases if cid in bs_cases]
    rng = random.Random(seed)
    blind_pairs: list[dict] = []
    answer_key: dict[str, dict[str, str]] = {}
    for cid in paired_ids:
        wc = ws_cases[cid]
        bc = bs_cases[cid]
        swap = rng.choice([True, False])
        if swap:
            out_a, out_b = bc.get("output", ""), wc.get("output", "")
            mapping = {"A": "baseline", "B": "with-skill"}
        else:
            out_a, out_b = wc.get("output", ""), bc.get("output", "")
            mapping = {"A": "with-skill", "B": "baseline"}
        answer_key[cid] = {
            **mapping,
            "dataset": wc.get("dataset") or bc.get("dataset"),
            "case_mode": wc.get("case_mode") or bc.get("case_mode"),
            "expected_skill": wc.get("expected_skill") or bc.get("expected_skill"),
        }
        blind_pairs.append(
            {
                "id": cid,
                "prompt": wc.get("prompt") or bc.get("prompt"),
                "A": out_a,
                "B": out_b,
            }
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(
            {
                "schema_version": RESULT_SCHEMA_VERSION,
                "kind": "blind-review-pairs",
                "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "pairs": blind_pairs,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    key_path = out_path.with_name(f"{out_path.stem}.key{out_path.suffix}")
    key_path.write_text(
        json.dumps(
            {
                "schema_version": RESULT_SCHEMA_VERSION,
                "seed": seed,
                "blind_file": out_path.name,
                "with_skill_model": ws_payload.get("model"),
                "baseline_model": bs_payload.get("model"),
                "key": answer_key,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return out_path, key_path


def cmd_compare(args: argparse.Namespace) -> int:
    ws_path = Path(args.with_skill).expanduser()
    bs_path = Path(args.baseline).expanduser()
    for label, p in (("with-skill", ws_path), ("baseline", bs_path)):
        if not p.is_file():
            print(f"错误：{label} 结果文件不存在 -> {p}", file=sys.stderr)
            return 2
    try:
        ws_payload = json.loads(ws_path.read_text(encoding="utf-8"))
        bs_payload = json.loads(bs_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"错误：读取结果 JSON 失败 -> {exc}", file=sys.stderr)
        return 2

    for expected_mode, payload in (("with-skill", ws_payload), ("baseline", bs_payload)):
        if not isinstance(payload, dict) or payload.get("kind") != "runner-run":
            print(f"错误：{expected_mode} 必须是 kind='runner-run' 的结果 JSON", file=sys.stderr)
            return 2
        val_errors = validate_result_payload(payload, expected_mode)
        if val_errors:
            for err in val_errors:
                print(f"错误：{err}", file=sys.stderr)
            return 2
        if payload.get("mode") != expected_mode:
            print(
                f"错误：--{expected_mode} 文件的 mode={payload.get('mode')!r}，期望 {expected_mode!r}",
                file=sys.stderr,
            )
            return 2

    report = compare_runs(ws_payload, bs_payload)
    if args.blind_out:
        blind_path, key_path = export_blind_pairs(
            ws_payload, bs_payload, Path(args.blind_out).expanduser(), args.seed
        )
        report["blind_out"] = str(blind_path)
        report["blind_key"] = str(key_path)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        s = report["summary"]
        print(
            f"InkBench 对比汇总：配对 {s['paired_cases']} 条，已评 {s['judged_pairs']} 条｜"
            f"with-skill={s['mean_with_skill']} vs baseline={s['mean_baseline']} "
            f"(delta={s['mean_delta']})｜胜/负/平={s['wins']}/{s['losses']}/{s['splits']}｜"
            f"fact==0 否决：with-skill={s['fact_vetoes']['with_skill']}, baseline={s['fact_vetoes']['baseline']}"
        )
        for c in report["cases"]:
            print(
                f"  {c['id']} [{c['expected_skill']}]: ws={c['with_skill_score']} "
                f"bs={c['baseline_score']} delta={c['delta']} winner={c['winner']}"
            )
        if args.blind_out:
            print(f"匿名盲评导出：{report['blind_out']}（揭盲键：{report['blind_key']}）")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="InkBench 可执行评测 harness（零外部依赖）")
    sub = parser.add_subparsers(dest="command", required=True)

    p_validate = sub.add_parser("validate", help="校验评测集 JSON 结构")
    p_validate.set_defaults(func=cmd_validate)

    p_list = sub.add_parser("list", help="列出评测用例")
    p_list.add_argument("--dataset", default="all", help="数据集文件名（不含 .json）或 all")
    p_list.set_defaults(func=cmd_list)

    p_run = sub.add_parser("run", help="运行评测并把结果写入 evals/results/")
    p_run.add_argument("--mode", choices=["with-skill", "baseline"], required=True)
    p_run.add_argument("--agent-cmd", required=True, help="接收 prompt(stdin) 并输出最终回复的命令")
    p_run.add_argument("--model", required=True, help="被测模型/客户端标识，用于结果记录")
    p_run.add_argument(
        "--skill-dir",
        help="with-skill 模式必填：实际被加载的 Skill 目录（用于记录指纹，如 ./skills 或已安装目录）",
    )
    p_run.add_argument("--dataset", default="all", help="数据集文件名（不含 .json）或 all")
    p_run.add_argument("--case-id", action="append", help="只运行指定用例 id（可重复）")
    p_run.add_argument("--limit", type=int, help="只运行前 N 条用例（冒烟测试）")
    p_run.add_argument("--judge-cmd", help="可选评审命令：stdin 接收用例 JSON，stdout 返回 {scores:{...}}")
    p_run.add_argument("--workspace", help="可选工作目录：用于 expected_files / forbidden_files 检查")
    p_run.add_argument("--timeout", type=int, default=180, help="单条 agent/judge 命令超时秒数")
    p_run.add_argument("--out", help="结果 JSON 输出路径（默认 evals/results/<timestamp>-<mode>.json）")
    p_run.add_argument("--dry-run", action="store_true", help="只打印待运行用例，不执行命令")
    p_run.set_defaults(func=cmd_run)

    p_check = sub.add_parser("check-results", help="校验已保存的结果 JSON")
    p_check.add_argument("paths", nargs="+", help="结果 JSON 文件或目录")
    p_check.set_defaults(func=cmd_check_results)

    p_compare = sub.add_parser("compare", help="对比 with-skill 与 baseline 结果并可选导出匿名盲评对")
    p_compare.add_argument("--with-skill", required=True, help="with-skill runner-run 结果 JSON")
    p_compare.add_argument("--baseline", required=True, help="baseline runner-run 结果 JSON")
    p_compare.add_argument("--blind-out", help="可选：导出匿名 A/B 盲评对 JSON 路径")
    p_compare.add_argument("--seed", type=int, default=42, help="匿名 A/B 随机打乱种子（默认 42）")
    p_compare.add_argument("--json", action="store_true", help="以 JSON 格式输出对比结果")
    p_compare.set_defaults(func=cmd_compare)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
