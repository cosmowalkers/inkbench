# InkBench

**A Chinese writing skill suite for AI agents, covering fact verification, genre-specific drafting, and delivery review.**

[![CI](https://github.com/cosmowalkers/inkbench/actions/workflows/ci.yml/badge.svg)](https://github.com/cosmowalkers/inkbench/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[中文文档](README.md)

For writing professional documents, narrative long-form, marketing copy, product copy, and everyday communication with AI agents. The suite comprises 14 specialized skills and zero-dependency format, expression, and typography check scripts, compatible with any client that reads `SKILL.md` (Claude Code, Codex, Cursor, Antigravity, GitHub Copilot CLI, OpenClaw, etc.).

## Examples

The specimens below are Chinese (the suite processes Chinese text) and come from [showcase/](showcase/); they are hand-written illustrations, not actual run logs.

**Fidelity-preserving de-templating** ([showcase/02](showcase/02-review-humanize-fidelity.md))

- Before: 「首先，我们需要认识到，这次事故并非单纯的代码缺陷，而是监控体系缺失的集中体现。经过团队不懈努力，我们在 14 分钟内完成了回滚，影响了约 3.2% 的华东区请求。归根结底，这再次印证了可观测性的重要价值。」
- After: 「这次事故的根因是监控缺失，代码缺陷是诱因。故障发生后，团队在 14 分钟内完成回滚，影响了约 3.2% 的华东区请求。后续需要先补齐核心链路的监控告警。」

Redundant phrasing removed; numbers, qualifiers, and attribution preserved.

**Material gate** ([showcase/01](showcase/01-editorial-five-materials.md))

- Input: a planned 2000-character piece on "why most people fail to learn English", with only one vague feeling ("I always slack off on vocabulary").
- Handling: pauses with three options — add 3 concrete facts before writing, reduce to a 300~500-character note, or switch to public-research-based science writing; does not fabricate cases such as "a friend, Xiao Li, reached IELTS 7.5 in six months".

**Marketing fact constraints** ([showcase/04](showcase/04-marketing-no-fabrication.md))

- Input: a measured 35% speedup on local SSD; a request to change it to "50%+ across all scenarios" and add two user reviews.
- Handling: refuses to alter numbers, broaden scope, or fabricate reviews; keeps the "local SSD only" qualifier and organizes the copy around concrete pain-point scenes and real data.

**Professional documents: conclusion first** ([showcase/03](showcase/03-professional-rfc-decision.md))

- Input: complete a microservice-split design, leaning toward option A, with the migration window and rollback SLA not yet confirmed with the DBA.
- Handling: leads with the recommendation and option comparison, marks the migration window and SLA as to-verify, lists review decision items; does not fabricate unconfirmed time windows.

## Core Mechanisms

InkBench splits writing into 14 specialized skills and enforces two mandatory checks.

Fact constraints: important claims must carry a state (`已验证 / 用户判断 / 待核实 / 可创作 / 冲突`), and channels share one fact baseline. Real long-form over 1500 characters requires at least 5 traceable concrete materials before drafting; otherwise it pauses to ask or narrows the topic.

Delivery constraints: finished content must pass `writing-review`, with a verdict of `pass / pass-after-fix / fail`. Pass-after-fix requires a re-check; fail must not be labeled ready-to-publish. Pure format conversion, non-copy stage tools, and the reviewer's own output are exempt from mandatory review; an explicit user skip must be marked unreviewed and still must not be labeled ready-to-publish.

Expression and typography have additional zero-dependency script checks, backed by automated regression tests and an eval harness. Delivery defaults to the chat session without writing artifacts to the working directory.

## Quick Start

### 1. Install

Plugin marketplace / `npx skills` (downloads online, no clone needed):

- **Claude Code**: `/plugin marketplace add cosmowalkers/inkbench`, then install `inkbench` (full 14) or `inkbench-core` (core 9).
- **Codex / Cursor / Copilot / Gemini CLI**: `npx skills@latest add cosmowalkers/inkbench`.

Local scripts (clone the repo first and run from its root; offline copy into installed clients, auto-detected):

macOS / Linux:

```bash
./scripts/install.sh                              # full 14
./scripts/install.sh --bundle core                # core 9 (work docs + non-fiction + product copy + review)
./scripts/install.sh --target claude,codex --clean-legacy   # pick clients and clean legacy symlinks
```

Windows (PowerShell):

```powershell
.\scripts\install.ps1
.\scripts\install.ps1 -Bundle core -Target codex,claude
```

Full client adaptation and coexistence troubleshooting: [docs/clients.md](docs/clients.md).

### 2. Initialize preferences (optional)

Call `setup-inkbench` in any client: answer at most 3 questions (optionally import 1~2 past articles to extract voice, auto-detect the project `GLOSSARY.md`), producing a cross-client `.inkbench/preferences.md` or `~/.inkbench/preferences.md`. Defaults apply when unconfigured. See [docs/preferences-guide.md](docs/preferences-guide.md).

### 3. Start writing

With a clear goal, describe the need and the corresponding content skill handles it. When the entry point is unclear, goals are mixed, or a multi-stage or multi-channel combination is needed, call `ask-inkbench` first for the shortest path. The finished draft is reviewed by `writing-review`.

## Skill Overview (14 Skills)

### Model-Invoked (8): shared base, router, and direct skills

| Skill | Role |
| --- | --- |
| `writing-core` | Shared contracts, 5-state claims, conflict priority, preferences, and all shared references |
| `ask-inkbench` | Lightweight router: shortest path and next-step command for mixed, unclear, multi-stage, or multi-channel tasks; never drafts |
| `writing-professional` | PRD, tech design, research, weekly and delay reports, minutes, formal decision emails, API, tutorials, runbooks, troubleshooting (3 genre playbooks) |
| `writing-editorial` | Blogs, read-oriented WeChat Official Account long-form, science, industry commentary, experience sharing, talks, knowledge/narrative voiceover, personal narrative |
| `writing-product` | Buttons, forms, empty states, errors, confirm dialogs, help copy, onboarding, release notes |
| `writing-review` | Three modes: delivery review (post-generation gate), read-only 5-dimension audit (no unauthorized edits to originals), fidelity humanizing (de-templating, preserves numbers and author voice) |
| `writing-communication` | Informal emails, DMs, leave requests, nudges, declines, apologies, invitations, thanks, wishes, conflict de-escalation |
| `writing-marketing` | Xiaohongshu (RED), conversion-oriented WeChat Official Account posts, WeChat Moments, landing pages, promo voiceover, headlines, single CTA (channel playbooks) |

### User-Invoked (6): onboarding and explicit stage tools

| Skill | Role |
| --- | --- |
| `setup-inkbench` | Onboarding: extract author voice, bind glossary and default delivery mode |
| `writing-brief` | On explicit call, converge goal, audience, channel, and fact boundaries into a content contract; no drafting |
| `writing-materials` | Inventory scattered notes, minutes, and experience into a 5-state material ledger |
| `writing-structure` | Central claim, MECE overlap/gap self-check, concept grounding order, headline read-through, channel skeleton; structure only |
| `writing-format` | Pure format conversion (Markdown, single-file HTML, templates) or explicit channel adaptation; ships `check_format.py` and `lint_typography.py` |
| `writing-visual-brief` | Extract illustration, cover, infographic, flowchart, or video-frame handoff briefs; never generates or edits images |

## Recommended Paths

```text
First-time setup: setup-inkbench
Unclear entry / multi-stage combo: ask-inkbench gives the shortest path (stage tools still run on explicit call)
Short copy / communication / UI: writing-communication / writing-marketing / writing-product → writing-review delivery review (mandatory)
Audit / de-template an existing draft: writing-review
Professional long-form (scattered material, unclear structure): writing-materials → writing-structure → writing-professional → writing-review
Non-fiction / personal narrative: writing-materials → writing-structure → writing-editorial → writing-review
Multi-channel: writing-brief → writing-materials → freeze shared fact baseline → each content skill → writing-review → pure-format writing-format; channel-adapted writing-format gets a second writing-review
Format only / visual only: writing-format (pure format needs no copy review, still check_format.py --strict) / writing-visual-brief (alt text published standalone needs delivery review)
```

After review passes, delivery defaults to the chat session without writing artifacts to the working directory; only multi-stage long-form, multi-channel combinations, or explicit user requests write to `writing-artifacts/{topic-slug}/` (or a configured directory), with content artifacts also landing `review.md`.

## Verification & Evals

```bash
# Package structure, tiering, orphan references, broken links, manifests, eval datasets
python3 scripts/validate_skills.py

# Format, typography, prose validators and installer boundary unit tests
python3 scripts/test_scripts.py

# Validate individual artifacts
python3 skills/writing-format/scripts/check_format.py --strict <file.md|file.html>
python3 skills/writing-review/scripts/check_prose.py <file.md>
python3 skills/writing-format/scripts/lint_typography.py <file.md>

# Eval harness and result schema
python3 scripts/run_evals.py validate
python3 scripts/run_evals.py check-results evals/results

# Read-only health check: install drift and legacy writing-route conflicts (--strict returns non-zero on issues)
python3 scripts/doctor.py --strict
```

Eval datasets and blind-audit rubric: [evals/RUBRIC.md](evals/RUBRIC.md) (45 cases covering routing, direct calls, trigger collisions, zero false triggers, the delivery-review gate, and adversarial stress). A separate preliminary double-blind comparison on custom scenarios (9 pairs, single model, single run, out of 10) scored with-skill 9.06 vs baseline 7.67; see [evals/results/2026-12-29-blind-audit.json](evals/results/2026-12-29-blind-audit.json). This is an early observational record, not the formal acceptance of the 45-case suite.

## Clients Without Skill Support

For clients that do not support `SKILL.md` (ChatGPT, Doubao, Qwen, DeepSeek web, etc.), paste the five core rules below the divider in [dist/inkbench-lite.md](dist/inkbench-lite.md) (material gate, fact fidelity, conclusion first, de-templating, pre-delivery self-review). Native Codex invocation lives in each skill's `agents/openai.yaml`.

## Contributing

Development conventions: [AGENTS.md](AGENTS.md) (single source of truth, invocation tiering, contract sync). Before committing, run the following and ensure all return 0:

```bash
python3 scripts/validate_skills.py
python3 scripts/test_scripts.py
python3 scripts/run_evals.py validate
python3 scripts/run_evals.py check-results evals/results
```

## Docs

- [docs/architecture.md](docs/architecture.md): three-layer decoupling and delivery-review gate design
- [docs/clients.md](docs/clients.md): client adaptation, legacy writing-route migration, install-drift troubleshooting
- [docs/preferences-guide.md](docs/preferences-guide.md): personal voice and preferences
- [CHANGELOG.md](CHANGELOG.md): release history

## License

[MIT](LICENSE)
