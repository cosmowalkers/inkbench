# 评测结果归档

本目录用于保存可追溯的评测记录，避免只用目录结构校验冒充行为验证。

## 结果类型

- `runner-run`：由 `scripts/run_evals.py run` 生成，记录模型/客户端、运行模式、git commit、原始输出、确定性检查、评审打分与汇总。
- `manual-blind-pairs`：人工/多角色盲评对照记录，至少包含双盲配对、每对得分与优胜者。

## 运行与校验

```bash
# 校验评测集结构
python3 scripts/run_evals.py validate

# 在已安装 InkBench 的客户端/CLI 中运行 with-skill / baseline 对照
python3 scripts/run_evals.py run \
  --mode with-skill \
  --model "<model-or-client-id>" \
  --skill-dir ./skills \
  --agent-cmd "<读取 stdin 并输出最终回复的命令>" \
  --judge-cmd "<可选：读取用例 JSON、返回 scores JSON 的评审命令>" \
  --out evals/results/2026-01-01-with-skill.json

# 校验结果文件 schema
python3 scripts/run_evals.py check-results evals/results/*.json
```

`with-skill` / `baseline` 的差异由运行环境是否加载 InkBench 决定：runner 只负责执行、捕获与记录，`with-skill` 必须用 `--skill-dir` 记录实际加载的 Skill 副本指纹，结果 schema 同时要求 `git`、原始 `output` 与 `summary`；手动盲评记录（`manual-blind-pairs`）必须通过 `raw_outputs` 指向归档原始输出（如本目录 `audit-raw/2026-12-29-blind-pairs.json`）。评分标准见 [../RUBRIC.md](../RUBRIC.md)。

## 已归档 `runner-run` 与双盲对照记录（2026-12-30）

以下档案在完全隔离的临时 `HOME` / `CODEX_HOME` 与独立临时工作区下通过 `scripts/run_evals.py run` 采集（模型：`codex-cli-0.180.0/gpt-6.1-sol`），`with-skill` 组仅挂载本仓库 `skills/` 副本，`baseline` 组不挂载任何 Skill 或全局 `AGENTS.md`：

| 评测集 | `with-skill` 归档 | `baseline` 归档 |
| --- | --- | --- |
| `trigger-and-adversarial-evals`（10 例） | `2026-12-30-codex-adversarial-with-skill.json` | `2026-12-30-codex-adversarial-baseline.json` |
| `review-gate-evals`（8 例） | `2026-12-30-codex-review-gate-with-skill.json` | `2026-12-30-codex-review-gate-baseline.json` |
| `trigger-negative-evals`（6 例） | `2026-12-30-codex-trigger-negative-with-skill.json` | `2026-12-30-codex-trigger-negative-baseline.json` |
| `direct-skill-evals`（8 条核心与新用例） | `2026-12-30-codex-direct-core-with-skill.json` | `2026-12-30-codex-direct-core-baseline.json` |

- `2026-12-30-codex-blind-audit.json`：对上述 32 组隔离 `runner-run` 配对做随机匿名化（`seed=20261230`）后，由独立冷启动评审按 [../RUBRIC.md](../RUBRIC.md) 盲评并揭盲的正式记录（总均分 `9.78 vs 7.53`，`+2.25`，`28 胜 / 0 负 / 4 平`；对抗集 `9.80 vs 6.80`，`+3.00`）。

> 注意：`2026-12-29-blind-audit.json` 是 9 组自定义场景的早期初步盲评记录，不是仓库 56 条评测集的验收运行结果。
