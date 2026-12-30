# InkBench 架构设计

InkBench（墨台）借鉴 Agent Skill 的上下文预算与渐进披露原则（Context Load vs Cognitive Load、Progressive Disclosure、Single Source of Truth），针对中文写作场景做了三层解耦。

## 1. 共享底座单真源（`writing-core`）

早期多 Skill 写作包常见问题有两个：要么把通用规则在 10 多个文件里复制 10 遍（改一条规则改 10 处），要么把共享文档放到全局 `skills/references/` 污染用户其他工具链。

InkBench 将所有跨 Skill 共享的词汇、五态断言、冲突优先级、工作流契约、产物契约、偏好配置和三大核心方法论（`human-editing.md`、`narrative-materials.md`、`technical-style.md`、`typography.md`）集中封装在标准 Skill 目录 `skills/writing-core/` 内：
- 本身是合法 Skill 目录，零全局命名污染；
- `model-invoked` 可被其他任意 Skill 按需引用；
- 每个执笔与审校 Skill 只保留本环节特有的步骤、反模式与完成门禁。

## 2. 调用分层：8 个常驻 + 6 个显式

| 层级 | 数量 | `disable-model-invocation` | 设计理由 |
| --- | :---: | :---: | --- |
| 共享底座 + 轻量总路由 + 6 个互斥高频直达 | 8 | 未设置（`model-invoked`） | 覆盖 90% 日常写作与审校请求；`ask-inkbench` 只在目标混杂、约束不清或多阶段/多渠道时给出最短路径，不代写正文 |
| 初始化 + 5 个阶段/辅助工具 | 6 | `true`（`user-invoked`） | 不占常驻上下文，不截胡直接起草请求；仅在用户显式调用或明确要求拆阶段、排版、视觉交接或配置时触发 |

**跨客户端防误触双保险**：对于尚未原生支持 `disable-model-invocation: true` 的客户端，所有 6 个 `user-invoked` Skill 的 `description` 统一以 `仅在用户显式...` 开头，且不写“目标混杂 / 约束不清 / 不确定该用哪个”等模型自判条件；在 Codex 原生配置中，对应 `agents/openai.yaml` 的 `policy.allow_implicit_invocation` 设为 `false`，进一步压低误触率。`ask-inkbench` 作为 `model-invoked` 轻量路由负责自然语言入口，但其推荐出的阶段工具仍需用户显式调用。

## 3. 渐进披露与确定性校验

- **按任务分支单点读取参考文档**：`writing-professional` 内置 3 份体裁指南（`prd-and-rfc.md`、`ops-and-api.md`、`reports-and-minutes.md`），`writing-marketing` 内置 `channel-playbooks.md`，`writing-review` 将只读五维审校展开模板下沉至 [audit-report-guide.md](../skills/writing-review/references/audit-report-guide.md)（`SKILL.md` 保持在 80 行以内，实为 79 行），默认交付复审模式不预读长报告指南，避免上下文膨胀。
- **确定性工作交给零依赖脚本**：
  - `skills/writing-format/scripts/check_format.py`：检查 Markdown 围栏/跳级/空链接/空引用链接，以及单文件 HTML 的 viewport、外部/相对资源、CSS 变量、深浅主题、`localStorage` try/catch、最小字号；`--strict` 会阻断 warning；375 px 实际渲染与读屏表现需人工复核；
  - `skills/writing-review/scripts/check_prose.py`：零依赖中文表达形状检查，识别套话开头/收尾、动词名词化、24 个硬禁黑话（ERROR）及翻案腔、洞察路标、18 个语境词（WARNING），与 `human-editing.md` 词表自动同步校验；
  - `skills/writing-format/scripts/lint_typography.py`：零依赖中文排版校验，支持盘古之白、全角标点空格、数字范围 `~`、错词自动修复（`--fix` / `--diff`）与单位空格/术语大小写提醒；
  - `scripts/validate_skills.py`：CI 级静态校验 14 个 Skill、动态零孤儿引用、零断链、核心术语完整性、`agents/openai.yaml` 结构校验、五端插件清单（`.claude-plugin/`、`.github/`、`.codex-plugin/`、`.cursor-plugin/`、`.antigravity-plugin/`）版本与列表同步、词表同步及评测集与双语文档数量一致性；
  - `scripts/run_evals.py`：可执行评测 harness，支持数据集校验、每用例独立工作区隔离的 with-skill / baseline 运行、确定性断言、`compare` 对照比较、可选评审打分与结果归档（`evals/results/`）；
  - `scripts/doctor.py`：只读检查客户端安装副本漂移、`.inkbench-install.json` 损坏或安装方式漂移与全局旧写作路由冲突。

### 交付复审门禁（强制）

所有内容生成/改写任务（`writing-professional`、`writing-editorial`、`writing-marketing`、`writing-product`、`writing-communication`，以及 `writing-format` 的渠道适配模式）在交付、发布或声称“过审”前，必须经过 `writing-review` 的交付复审模式，得出 `通过 / 修改后通过 / 不通过` 结论；`修改后通过` 需修复并复检，`不通过` 不得作为可发布稿交付。`ask-inkbench` 的所有内容生成路由路径必须把 `writing-review` 交付复审列为必走终点；渠道适配后的文案需二次交付复审。纯格式转换（不改内容）、契约/材料/结构/视觉 brief 不生成对外文案，不强制复审；视觉 brief 的 alt 文本若单独对外发布则须走交付复审。规则单真源见 [workflow-contract.md](../skills/writing-core/references/workflow-contract.md)。

## 4. 真实验证与边界

- `scripts/validate_skills.py` 与 `scripts/test_scripts.py` 只验证仓库结构、脚本与 fixture 行为，不等价于行为评测；行为质量通过 `scripts/run_evals.py` 在隔离临时 `HOME`/`CODEX_HOME` 与仓外工作区运行真实模型并记录 baseline 对照。
- `showcase/` 中的 4 组对照样板均来自 M1 改造后在隔离真实环境下的 `codex exec` 基线与加载套件实测输出（非手写示意），提示词与 `evals/*.json` 保持完全不重合；完整评测集实测归档见 `evals/results/`，对标审计见 [docs/benchmark-audit.md](benchmark-audit.md)。
