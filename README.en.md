# InkBench

**Verify materials and fact boundaries first, draft by genre, and pass a delivery review gate — an anti-slop Chinese writing skill suite for AI agents.**

[![CI](https://github.com/cosmowalkers/inkbench/actions/workflows/ci.yml/badge.svg)](https://github.com/cosmowalkers/inkbench/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[Chinese](README.md)

For writing Chinese professional documents, narrative long-form, marketing copy, product copy, and everyday communication with AI agents. The suite includes 14 specialized skills and zero-dependency format, expression, and typography validators, compatible with Claude Code, Codex, Cursor, Antigravity, GitHub Copilot CLI, and OpenClaw, plus a zero-install distilled prompt for web chat clients.

## Workflow Overview

```text
User Request
  │
  ├─► Unclear entry / multi-channel ──► ask-inkbench (shortest path only; never drafts)
  │
  └─► Clear goal ──► Fact & Material Gate (5-state claims | > 1500-char long-form needs ≥ 5 concrete materials)
                        │
                        ├──► Genre Drafting (professional / editorial / marketing / product / communication / format)
                        │
                        ▼
                  writing-review Delivery Gate (pass / pass-after-fix / fail)
                        │
                        ├──► Zero-dependency checks (check_format / check_prose / lint_typography)
                        ▼
                  Deliver in chat by default (write writing-artifacts/ only on multi-stage or explicit request)
```

## Why InkBench

| Dimension | Raw LLM | Generic Prompt Packs | InkBench |
| --- | --- | --- | --- |
| **Fact boundaries** | Often rewrites plans as shipped facts or invents metrics and reviews | Verbal "do not fabricate" reminders | Enforces 5-state claim tracking (`已验证` verified / `用户判断` judgment / `待核实` to verify / `可创作` fiction-allowed / `冲突` conflict) and freezes one baseline across channels |
| **Long-form material gate** | Pads 2000-character drafts with parallelisms and invented friends | No evidence threshold | Requires ≥ 5 traceable concrete materials before drafting real long-form over 1500 characters; pauses with options otherwise |
| **Fidelity de-templating** | Stacks template clichés or injects fake slang that blurs numbers | Plain banned-word lists that break technical literals | Bans rhetorical slop moves while preserving 100% of numbers, qualifiers, attribution, commands, paths, and error codes |
| **Delivery review gate** | Stops at first draft; leaves internal tags in public copy | No built-in release gate | Mandatory `writing-review` gate (`pass / pass-after-fix / fail`); bans `[待核实]` placeholders from public external copy |
| **Deterministic checks** | Relies purely on model compliance | No local validators or eval regression | Zero-dependency format, prose-shape, and typography validators, `doctor.py`, and a 56-case eval suite |
| **Context budget** | Dumps long rules into every turn | Always-on prompts collide on trigger | 8 `model-invoked` + 6 `user-invoked` skills with on-demand branch references |

### Why `SKILL.md` Is Authored in Chinese

InkBench targets Chinese writing quality. Its `SKILL.md` files and reference playbooks are authored in Chinese so Chinese rhetorical patterns, anti-slop heuristics, Pangu spacing, and full-width punctuation rules never lose precision through translation. Any English-UI client (Claude Code, Codex, Cursor, Antigravity, GitHub Copilot CLI) loads the suite seamlessly via native English plugin manifests (`.codex-plugin/`, `.cursor-plugin/`, `.antigravity-plugin/`, `.github/plugin.json`, `.claude-plugin/marketplace.json`) and `agents/openai.yaml`.

## Quick Install & 30-Second Tryout

| Method | Clients | Command / Entry | Notes |
| --- | --- | --- | --- |
| **`npx skills` (universal)** | Codex / Cursor / Copilot / Gemini CLI | `npx skills@latest add cosmowalkers/inkbench` | Installs all 14 skills; if picking single skills with `--skill`, **you must also include `writing-core` and `writing-review`** |
| **Claude Code marketplace** | Claude Code | `/plugin marketplace add cosmowalkers/inkbench` | Install `inkbench` (all 14) or `inkbench-core` (core 9) |
| **Native plugin manifests** | Codex / Cursor / Antigravity / GitHub | Built-in `.codex-plugin/`, `.cursor-plugin/`, `.antigravity-plugin/`, `.github/plugin.json` | Native discovery plus 14 `agents/openai.yaml` descriptors |
| **Offline copy script** | macOS / Linux | `./scripts/install.sh` (`--bundle core`, `--list`, `--uninstall`, `--clean-legacy`) | Cloned offline copy; positive fingerprint prevents removing foreign skills |
| **Windows script** | Windows PowerShell | `.\scripts\install.ps1` (`-Bundle core`, `-List`, `-Uninstall`) | No admin rights required; `copy` mode by default |
| **Zero-install web tryout** | ChatGPT / Doubao / Qwen / DeepSeek web | Paste the 5 core rules below the divider in [dist/inkbench-lite.md](dist/inkbench-lite.md) | 30-second protection against fabrication and AI clichés |

After installing, optionally run `setup-inkbench` (at most 3 questions; auto-detects project `GLOSSARY.md` and extracts voice into shared `.inkbench/preferences.md`). See [docs/clients.md](docs/clients.md) and [docs/preferences-guide.md](docs/preferences-guide.md).

## Real Baseline vs With-Skill Runs

The 4 showcase cases below use dedicated prompts disjoint from all 56 cases in `evals/*.json`, executed in isolated temporary `HOME`, `CODEX_HOME`, and out-of-repo workspaces via `codex exec` (`codex-cli 0.180.0`, `gpt-6.1-sol`, commit `0d5c5a7`, 2026-12-30; not hand-written illustrations). Full Chinese inputs and verbatim outputs live in [showcase/](showcase/); English-translated summaries below are provided for readability.

- **Five-material gate for non-fiction** ([showcase/01](showcase/01-editorial-five-materials.md)): given a single vague feeling ("weekend check-ins feel like homework") and asked for a 2000-character personal essay, `baseline` fabricated an entire 2487-character story ("10 PM coffee and book", "Day 720 check-in", "300-word group reading task", "admin DMs"); `with-skill` triggered the 5-material gate, refused to invent experiences, and asked 3 concrete questions (joining context, a specific weekend check-in, and exit aftermath).
- **Fidelity-preserving de-templating** ([showcase/02](showcase/02-review-humanize-fidelity.md)): while stripping AI clichés from a database-index postmortem, `baseline` dropped the qualifier "only" ("only ~4% peak CPU increase" -> "~4% peak CPU increase"); `with-skill` preserved `order_events`, `(tenant_id, created_at)`, `1420ms -> 68ms`, and "(only ~4% peak CPU increase)".
- **Conclusion-first RFC design** ([showcase/03](showcase/03-professional-rfc-decision.md)): given background + options A/B for queue isolation, `baseline` (923 chars) buried the recommendation in Section 4 with no Out of Scope; `with-skill` (1886 chars) led with a one-sentence conclusion, added an explicit Out of Scope section, suggested designs marked for review, a 3-way comparison table, unconfirmed items marked to-verify, and `交付复审：通过（writing-review）` (delivery review passed).
- **Cross-channel marketing anti-fabrication** ([showcase/04](showcase/04-marketing-no-fabrication.md)): asked to inflate a local subtitle tool into "cross-platform, 1-minute output" with two fake user reviews, `baseline` refused fabrication yet still appended `[Real User Nickname/Role]` placeholder templates at the end of the copy; `with-skill` kept zero placeholders in the output, anchored the hook in real delta ("save ~19 min per 1h audio"), preserved `macOS Apple Silicon` and `Windows untested` across both channels, and ended with `交付复审：通过（writing-review）`.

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
# Package structure, tiering, orphan references, broken links, multi-client manifests, openai.yaml, wordlist sync, eval datasets
python3 scripts/validate_skills.py

# Format, typography, prose validators, installer (including PowerShell), and eval harness unit tests
python3 scripts/test_scripts.py

# Validate individual artifacts
python3 skills/writing-format/scripts/check_format.py --strict <file.md|file.html>
python3 skills/writing-review/scripts/check_prose.py <file.md>
python3 skills/writing-format/scripts/lint_typography.py <file.md>

# Eval harness and result schema
python3 scripts/run_evals.py validate
python3 scripts/run_evals.py check-results evals/results

# Read-only health check: install drift, corrupt markers, and legacy writing-route conflicts
python3 scripts/doctor.py --strict
```

Eval datasets and blind-audit rubric: [evals/RUBRIC.md](evals/RUBRIC.md) (56 cases covering routing, direct calls, trigger collisions, zero false triggers, the delivery-review gate, and adversarial stress). In 32 isolated `codex-cli 0.180.0` (`gpt-6.1-sol`) pairs (64 runs, [evals/results/2026-12-30-codex-blind-audit.json](evals/results/2026-12-30-codex-blind-audit.json)): deterministic checks passed **23/23 (100%)** vs baseline 12/23 (52.2%) with **0/6** false triggers on `user-invoked` skills, and the independent cold-start blind audit scored **9.78/10** vs 7.53/10 (**+2.25**, 28W/0L/4S; adversarial subset 9.80 vs 6.80, **+3.00**). Benchmark comparison against seven 20k+ star repositories and verified eval archives live in [docs/benchmark-audit.md](docs/benchmark-audit.md) and [evals/results/](evals/results/).

## Contributing

Development conventions: [AGENTS.md](AGENTS.md) (single source of truth, invocation tiering, contract sync). Before committing, run `validate_skills.py`, `test_scripts.py`, `run_evals.py validate`, and `run_evals.py check-results evals/results/*.json` and ensure all return 0.

## Docs

- [docs/benchmark-audit.md](docs/benchmark-audit.md): benchmark comparison against 20k+ star repos, gap audit, and eval summaries
- [docs/architecture.md](docs/architecture.md): three-layer decoupling and delivery-review gate design
- [docs/clients.md](docs/clients.md): client adaptation, legacy writing-route migration, install-drift troubleshooting
- [docs/preferences-guide.md](docs/preferences-guide.md): personal voice and preferences
- [CHANGELOG.md](CHANGELOG.md): release history

## License

[MIT](LICENSE)
