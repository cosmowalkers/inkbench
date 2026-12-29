# InkBench

[中文文档](README.md)

**Evidence-first, anti-slop Chinese writing skill suite for AI agents.**  
Built on the open `SKILL.md` convention for Claude Code, Codex, Cursor, Antigravity, GitHub Copilot CLI, OpenClaw, and any agent runtime that reads markdown skills.

## Core Principles

- **Epistemic Hygiene**: Separates claims into five explicit states (`已验证`, `用户判断`, `待核实`, `可创作`, `冲突`). Never invents metrics, reviews, SLAs, or experiences.
- **5-Concrete-Material Gate**: Refuses to pad long-form non-fiction from a single vague thought; stops to ask up to 3 concrete questions or narrows the scope.
- **Fidelity-Preserving Humanizing**: Removes boilerplate and AI cadence without corrupting numbers, qualifiers, technical literals, or the author's stance.
- **Mandatory Delivery Review Gate**: Every generated or rewritten copy (professional, editorial, marketing, product, communication, and channel-adaptation rewrites) must pass `writing-review`'s delivery-review mode before delivery, publication, or any claim of approval; generated copy without a review verdict must not be labeled ready-to-publish.
- **Tiered Context Load**: 8 `model-invoked` skills (1 shared base + 1 lightweight router + 6 mutually exclusive writers/reviewer) + 6 `user-invoked` skills (`disable-model-invocation: true` plus explicit cross-client description guardrails).
- **Zero-Dependency Verification**: Ships Python 3 standard-library validators for Markdown/single-file HTML formatting (`check_format.py`), package/manifest integrity (`validate_skills.py`), and automated script tests (`test_scripts.py`).

## Quick Install

### Cross-Client Installer (Zero Dependencies)

macOS / Linux:

```bash
./scripts/install.sh                        # Auto-detect installed clients, full 14 skills
./scripts/install.sh --bundle core          # Core 9 skills (work & non-fiction focus)
./scripts/install.sh --target claude,codex,cursor --clean-legacy
```

Windows (PowerShell):

```powershell
.\scripts\install.ps1
.\scripts\install.ps1 -Bundle core -Target codex,claude
```

### Plugin & CLI Distribution (Standalone Repository)

- **Claude Code**: `/plugin marketplace add cosmowalkers/inkbench` → install `inkbench` (14 skills) or `inkbench-core` (9 skills)
- **Codex / Cursor / Copilot / Gemini CLI**: `npx skills@latest add cosmowalkers/inkbench`

After installation, run `setup-inkbench` inside your agent to configure `.inkbench/preferences.md` (voice notes, glossary, banned phrases, and delivery mode).

## Skill Overview (14 Skills)

- **Model-Invoked (8)**: `writing-core` (shared SSOT), `ask-inkbench` (lightweight router), `writing-professional` (with 3 genre playbooks), `writing-editorial`, `writing-product`, `writing-review` (delivery review gate + read-only audit + fidelity humanizing), `writing-communication`, `writing-marketing` (with channel playbooks)
- **User-Invoked (6)**: `setup-inkbench` (onboarding), `writing-brief`, `writing-materials`, `writing-structure`, `writing-format` (with `check_format.py`), `writing-visual-brief`

## Verification

```bash
python3 scripts/validate_skills.py
python3 scripts/test_scripts.py
python3 scripts/run_evals.py validate
python3 scripts/run_evals.py check-results evals/results/*.json
python3 scripts/doctor.py --strict
```

See [docs/architecture.md](docs/architecture.md), [docs/clients.md](docs/clients.md), and [evals/RUBRIC.md](evals/RUBRIC.md) for details.

## License

[MIT](LICENSE)
