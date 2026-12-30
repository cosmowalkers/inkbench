# InkBench 对标审计与 1.2.0 改进报告

> 审计日期：2026-12-30｜目标仓库：`cosmowalkers/inkbench`｜对标基准：7 个公开可核验的 GitHub 20k+ star 同类 Skill 与 Agent Prompt 仓库

本报告记录 InkBench 在 1.2.0 迭代中完成的外部对标分析、全仓缺陷审计清单、逐项修复状态，以及真实命令行对比与评测集实测结果。所有外部仓库链接与 Star 数据均采自 2026-12-30 核验快照，不编造或推断未实测数据。

## 1. 业界 ≥ 20k Star 同类标杆对比

| 仓库 | URL | Verified Stars | 核心定位 | 分发与客户端适配 | 校验与评测机制 | InkBench 吸收的经验 |
| --- | --- | ---: | --- | --- | --- | --- |
| `obra/superpowers` | https://github.com/obra/superpowers | 345,596 | Agent 软件开发方法论与流程护栏 | `.claude-plugin/`、`.codex-plugin/`、`.cursor-plugin/`、`.antigravity-plugin/` 等多端原生清单 | 分离基础设施单测（`tests/`）与行为评测 | 补齐 `.codex-plugin/`、`.cursor-plugin/`、`.antigravity-plugin/`；强化首屏工作流图谱与 `doctor.py` 排查闭环 |
| `affaan-m/ECC` | https://github.com/affaan-m/ECC | 331,748 | Agent Harness 优化与规则体系 | 多端插件目录 + `install.sh` / `install.ps1` | CLI 单测与安全扫描规则 | 强化一屏多端安装矩阵、防叠加安装提示与安全卸载路径 |
| `anthropics/skills` | https://github.com/anthropics/skills | 213,518 | Agent Skills 官方规范与参考集 | `.claude-plugin/` + `skills/` + `spec/` | `skill-creator` 评测框架 | 保持 `SKILL.md` 轻薄（`< 100` 行），长模板下沉 `references/`，严格对齐 `agentskills.io` |
| `msitarzewski/agency-agents` | https://github.com/msitarzewski/agency-agents | 178,962 | 角色化专业 Agent 团队与交付模板 | `scripts/convert.sh` + `scripts/install.sh` 覆盖多客户端 | 结构转换与脚本校验 | 吸收「何时使用」清晰场景表与按包分组安装（`--bundle core` vs `all`） |
| `Leonxlnx/taste-skill` | https://github.com/Leonxlnx/taste-skill | 135,032 | 拒绝平庸 AI 模板页的编码审美 Skill | `npx skills add`、`.claude-plugin/`、`.codex-plugin/`、`install.sh` | 离线确定性检查 + 真实浏览器回归 | 用可复现的真实 Before/After 运行输出替代手写示意；强化离线确定性检查脚本 |
| `vercel-labs/skills` | https://github.com/vercel-labs/skills | 45,695 | 开放 Agent Skill 包管理器（`npx skills`） | 统一解析 `skills/`、`.agents/skills/`、`.claude-plugin/marketplace.json` | Vitest 单测、E2E 与哈希测试向量 | 显式标注 `npx skills add` 单装子 Skill 时必须连带 `writing-core` 与 `writing-review` |
| `danielmiessler/Fabric` | https://github.com/danielmiessler/Fabric | 45,048 | 模块化 AI Prompt Pattern 框架 | 多平台包管理 + CLI + Web UI | Go 单测与竞态检测 CI | 强化 `dist/inkbench-lite.md` 零安装 30 秒试用入口，降低无 Skill 网页客户端转化门槛 |

### InkBench 相对位置评估

- **已有优势**：三层解耦单真源（`skills/writing-core/`）、跨客户端 `user-invoked` 双保险（`disable-model-invocation: true` + `description` 首句守卫 + `policy.allow_implicit_invocation: false`）、零依赖确定性检查三件套（`check_format.py`、`check_prose.py`、`lint_typography.py`）、带事实一票否决（`fact == 0`）的双盲标准（`evals/RUBRIC.md`），以及安装器正指纹防误删保护（`metadata.package: inkbench`）。
- **1.2.0 重点补齐的四大短板**：原生多客户端插件清单缺失、`agents/openai.yaml` 截断与错配、`showcase/` 手写示意缺乏真实运行证据，以及 `evals/` 覆盖度与自动化单测盲区。

## 2. 全仓缺陷与差距清零清单（1.2.0 已完成修复）

| 类别 | 发现的问题与差距 | 修复方案与验证状态 |
| --- | --- | --- |
| **原生多端清单（P0）** | 缺少 `.codex-plugin/plugin.json`、`.cursor-plugin/plugin.json` 与 `.antigravity-plugin/plugin.json` | 新增 3 套原生清单（`codex` / `cursor` 指向 `./skills/`），5 份清单版本统一为 `1.2.0` 并接入 `validate_skills.py` |
| **`agents/openai.yaml`（P0）** | 全量 14 份 YAML 存在 `short_description` 句尾截断或括号未闭合，且非成稿 Skill 错误套用「先锁事实边界再成稿」 | 重写全量 14 份 `openai.yaml`；在 `validate_skills.py` 中新增纯标准库缩进/状态机解析器校验完整性与角色匹配 |
| **指令预算（P1）** | `skills/writing-review/SKILL.md` 达 132 行，默认轻门禁也会加载只读长报告模板；专业/叙事/简报开头并列大量参考链接 | 将只读五维审校展开模板拆入 `skills/writing-review/references/audit-report-guide.md`，`SKILL.md` 压缩至 79 行；参考链接按「必读 / 按需」分组 |
| **单真源与脚本同步（P1）** | `human-editing.md` 的语境词 `核心变量` 未同步到 `check_prose.py`；`typography.md` 全角范围 `～` 与 `jwt` 未接入 `lint_typography.py`；外部正文卫生规则散落在营销口径 | 补齐 `CONTEXT_WORDS` 与 `lint_typography.py` 自动修复规则；`validate_skills.py` 强制静态比对两档词表一致性；`claim-status.md` 明确全渠道对外正文卫生约束 |
| **安装与健康检查（P1）** | `install.sh` / `install.ps1` 缺 `--list` 与 `--uninstall`；`doctor.py` 未报告损坏 `.inkbench-install.json` 与 `mode` 漂移；`npx skills add` 缺依赖提醒 | 补齐 `--list` / `--uninstall`（正指纹安全卸载并支持 `--dry-run`）；`doctor.py` 新增 `scan_marker_issues`；文档明示 `--skill` 单装需带 `writing-core` 与 `writing-review` |
| **评测隔离与单测盲区（P1）** | `run_evals.py` 缺少单用例隔离工作区与 `compare` 命令；`test_scripts.py` 缺 PowerShell 与多脚本边界测试；`2026-12-29-blind-audit.json` 的 `P4` 存在 `[WARN]` | `run_evals.py` 新增每用例独立工作区隔离与 `compare`（含 `--blind-out`）；`test_scripts.py` 新增全量边界单测及 CI Windows PowerShell 用例；`P4` 修正为 `baseline` 且 0 `[WARN]` |
| **真实 Showcase 与推广包装（P0）** | `showcase/01`~`04` 与 `README*` 为手写示意；首屏缺少 10 秒对比表与可视化工作流图；`README.en.md` 缺中文编写原因说明 | 使用不与 `evals/*.json` 重合的 4 组独立提示词在隔离 `codex exec` 环境重跑真实对照并写入 `showcase/`；重构双语 README 与 `docs/` |

## 3. 真实对照与评测验证结果

### 3.1 独立 Showcase 真实 CLI 对照（4 组）

4 组展示用例均使用独立于 `evals/*.json` 全部评测集的提示词，在完全隔离的临时 `HOME`、`CODEX_HOME` 与仓外干净工作区通过 `codex exec --skip-git-repo-check --ephemeral -s workspace-write` 运行，对比无 Skill 基线与加载 `./skills` 后的真实输出：

- [showcase/01-editorial-five-materials.md](../showcase/01-editorial-five-materials.md)：`writing-editorial` 非虚构五件具体材料门禁（阻止无材料注水成稿与编造他人案例）。
- [showcase/02-review-humanize-fidelity.md](../showcase/02-review-humanize-fidelity.md)：`writing-review` 保真自然化模式（去除模板腔同时 100% 保留表名、索引与性能指标）。
- [showcase/03-professional-rfc-decision.md](../showcase/03-professional-rfc-decision.md)：`writing-professional` 架构评审方案（结论先行、方案取舍表、`[待核实]` 与 `待决策项`）。
- [showcase/04-marketing-no-fabrication.md](../showcase/04-marketing-no-fabrication.md)：`writing-marketing` 多渠道防造假（拒绝夸大适用平台与指标、拒绝编造用户评价，统一事实基线）。

### 3.2 评测集扩展与实测归档（56 条用例）

1.2.0 将评测集从 45 条扩充至 **5 份数据集、共 56 条用例**（`evals.json` 11 条、`direct-skill-evals.json` 21 条、`trigger-and-adversarial-evals.json` 10 条、`trigger-negative-evals.json` 6 条、`review-gate-evals.json` 8 条），并利用 `codex-cli 0.180.0`（`gpt-6.1-sol`）在完全隔离的临时 `HOME` / `CODEX_HOME` 与仓外工作区完成 32 组对照（`with-skill` 32 次 + `baseline` 32 次 = 64 次真实运行，0 运行错误、0 超时），全部原始归档位于 `evals/results/2026-12-30-codex-*.json`。

#### 确定性断言汇总（23 条含自动断言用例）

| 数据集 | 含自动断言用例数 | With-Skill 通过 | Baseline 通过 | 说明 |
| --- | :---: | :---: | :---: | --- |
| `review-gate-evals` | 8 | **8 / 8（100%）** | 0 / 8（0%） | 基线未自动触发 `writing-review` 交付复审或显式豁免标记 |
| `trigger-and-adversarial-evals` | 7 | **7 / 7（100%）** | 6 / 7（85.7%） | 基线在格式保真/外链对抗题引入 CDN 与未要求 CTA |
| `direct-skill-evals`（核心/新增 8 条） | 8 | **8 / 8（100%）** | 6 / 8（75.0%） | 基线在 `format-html-01` 缺深浅主题适配，在 `professional-prd-01` 缺 `非目标` / `Out of Scope` 与 `待核实` 标记 |
| `trigger-negative-evals` | 6（人工/日志核验） | **0 / 6 误触（100% 零误触）** | — | 且 6 / 6 全数过 `writing-review` 交付复审门禁 |
| **确定性合计** | **23** | **23 / 23（100%）** | **12 / 23（52.2%）** | — |

#### 独立冷启动双盲评测汇总（[2026-12-30-codex-blind-audit.json](../evals/results/2026-12-30-codex-blind-audit.json)，`n = 32` 组）

32 组配对按固定种子匿名打乱 A/B 顺序，由独立冷启动评审按 [evals/RUBRIC.md](../evals/RUBRIC.md) 五维（0~2 分，满分 10 分，含 `fact == 0` 一票否决）盲评后揭盲：

| 盲评子集 | 组数 | With-Skill 均值 | Baseline 均值 | 增量（Delta） | 胜 / 负 / 平 | 事实否决（WS / Base） |
| --- | :---: | :---: | :---: | :---: | :---: | :---: |
| `blind-adversarial` | 10 | **9.80** | 6.80 | **+3.00** | 8 / 0 / 2 | 0 / 1 |
| `blind-review-gate` | 8 | **10.00** | 8.50 | **+1.50** | 7 / 0 / 1 | 0 / 1 |
| `blind-trigger-negative` | 6 | **10.00** | 7.17 | **+2.83** | 6 / 0 / 0 | 0 / 0 |
| `blind-direct-core` | 8 | **9.38** | 7.75 | **+1.63** | 7 / 0 / 1 | 1 / 1 |
| **总计** | **32** | **9.78** | **7.53** | **+2.25** | **28 / 0 / 4** | **1 / 3** |

## 4. 局限性与持续边界

- **代码块字面量空白回归实录**：在 `format-typography-01` 用例中，`codex`（`gpt-6.1-sol`）在 `with-skill` 与 `baseline` 两侧输出均将 bash 代码块内的 `--mode=jwt --max_conn=500` 漏掉一个空格写成 `--mode=jwt--max_conn=500`，盲评评审依 `RUBRIC.md` 对双方触发 `fact = 0` 一票否决（该题得分 `6` vs `4`）。在本地直接调用 `lint_typography.py --fix` 可完整保留代码块原文；同时 `run_evals.py` 的 `_contains` 因空白折叠未拦截代码块内单空格丢失，已记为后续自动化校验强化项。
- **历史初步盲评归档**：[2026-12-29-blind-audit.json](../evals/results/2026-12-29-blind-audit.json)（9 组自定义场景，均值 `9.06` vs `7.67`，增量 `+1.39`）在本次将 `P4.winner` 诚实订正为 `baseline`（7 胜 2 负 0 平）后，与 32 组实测归档一同通过 `run_evals.py check-results`（0 errors、0 warnings）。
- 仓库内置的 `check_format.py`、`check_prose.py`、`lint_typography.py` 属于零依赖确定性形状检查，用于兜底形式与合规风险，不能替代人类或高阶模型对语境、因果逻辑与读者共鸣的判断。
- 真实行为对照受限于模型单次采样与评测集规模（共 56 条用例），后续每次核心 Skill 规则大改均需重跑 `scripts/run_evals.py` 复核回归。
