# InkBench 仓库开发与维护指南

本仓库是 **InkBench（墨台）**——面向全客户端 Agent 的事实驱动中文写作 Skill 集。修改任何 Skill、参考文档、清单或脚本前，必须遵守以下硬约束。

## 单真源原则

- 跨 Skill 共享词汇、五态断言（`已验证` / `用户判断` / `待核实` / `可创作` / `冲突`）、冲突优先级与产物契约只维护在 `skills/writing-core/`，不要把通用规则重复抄进各个子 Skill。
- 断言缺口统一写 `待核实`，待用户拍板的事项写 `待决策项`，严禁混用“待确认”。
- `manifest.md` 的 `current_stage` 与产物 frontmatter 的 `stage` 只允许使用 7 个英文机器值（`brief`、`materials`、`structure`、`content`、`visual-brief`、`review`、`format`）；细分体裁写入 `content_type`。

## 调用分层与跨客户端纪律

- 新增或调整 Skill 时，必须明确其属于 `model-invoked`（互斥直达/共享底座）还是 `user-invoked`（`disable-model-invocation: true`）。
- 所有 `user-invoked` Skill 的 `description` 首句必须以 `仅在用户显式` 开头，确保在不支持 `disable-model-invocation` 的客户端下同样不误触。
- 增删任何 Skill 目录后，必须同步更新 4 处：
  1. `.claude-plugin/marketplace.json`（全量 `inkbench` 与精简 `inkbench-core`）；
  2. `.github/plugin.json`；
  3. `scripts/validate_skills.py`（预期集合）；
  4. `scripts/install.sh` 与 `scripts/install.ps1`（若涉及 `core` 子包）。

## 必跑验证（提交前）

```bash
python3 scripts/validate_skills.py
python3 scripts/test_scripts.py
python3 scripts/run_evals.py validate
python3 scripts/run_evals.py check-results evals/results/*.json
```

以上命令必须全部返回退出码 `0`。
