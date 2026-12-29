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

> 注意：`2026-12-29-blind-audit.json` 是 9 组自定义场景的初步盲评记录，不是仓库 45 条评测集的验收运行结果；正式验收应在真实客户端分别运行 with-skill 与 baseline 并归档 `runner-run` 记录。
