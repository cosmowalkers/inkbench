---
name: writing-brief
metadata:
  package: inkbench
description: "仅在用户显式调用或明确要求先建立内容契约时执行：收敛意图、受众、渠道、风格、事实边界与交付形式，不直接写正文。"
disable-model-invocation: true
---

# 内容契约

把“想写点东西”收敛成可执行、无歧义的写作契约。本阶段只定契约与路径，不直接生成完整正文。

- **必读参考**：`writing-core`（[SKILL.md](../writing-core/SKILL.md)）、[content-contract.md](../writing-core/references/content-contract.md)（契约字段与边界定义）；
- **按需查阅（仅异常/落盘时读取）**：需选定预设风格或渠道约束时读 [style-presets.md](../writing-core/references/style-presets.md) / [channel-presets.md](../writing-core/references/channel-presets.md)，遇到材料或需求冲突时读 [conflict-resolution.md](../writing-core/references/conflict-resolution.md)，多阶段协作或落盘时读 [workflow-contract.md](../writing-core/references/workflow-contract.md) / [artifact-contract.md](../writing-core/references/artifact-contract.md)。

## 工作步骤

1. **提取已知项**：从用户原话、旧稿和可选偏好配置（[preferences.md](../writing-core/references/preferences.md)）中提取已明确的读者、目标、渠道、长度和硬约束；已有信息绝不重复询问。
2. **只问改变结果的缺口**：仅当缺失信息会改变路由、结构或承诺边界时才提问；按交互协议一次合并发问，最多 3 问且每题附「推荐选项」，不超过两轮。把推荐选项写清楚，用户回“好”即可采纳；需要依赖前一题结论的问题放到下一轮再问，不提前猜答案；能自己查证的公开事实直接查，不问用户（查事实归模型，做决定归用户）。
3. **划清事实边界**：按 `writing-core` 的五态断言（`已验证` / `用户判断` / `待核实` / `可创作` / `冲突`）归类关键前提，并单列**不可承诺项**（禁止写入正文的高风险承诺清单，不属于断言状态）与**待决策项**。
4. **选定模式与下一步**：判定走快速模式（默认聊天内交付）、标准模式还是组合模式（多渠道共享基线），指明下一个 Skill 和可跳过阶段。
5. **输出契约**：日常聊天写作直接交付；仅在多阶段写文件、多渠道协作或用户明确要求保存时，才写入 `{output-root}/brief.md` 并同步 `manifest.md`。

## 输出模板

```markdown
# 内容契约：{主题}

## 意图与读者
- 意图：{记录 / 解释 / 教学 / 汇报 / 说服 / 转化 / 种草 / 沟通 / 审校}
- 主要读者与已知背景：
- 读完后要完成的动作：

## 渠道与交付
- 渠道与内容类型（`content_type`）：
- 长度 / 时长与格式：
- 多版本要求：{单版本 / 多渠道组合（需共享事实基线）}

## 风格与边界
- 风格预设 / 用户指定语气：
- 必须保留的术语与机器可读内容：
- 隐私、合规、关系边界与禁用表达：

## 事实边界
- 已验证 / 可核验来源：
- 待核实：
- 可创作范围：
- 不可承诺项：
- 待决策项：

## 推荐路径
- 工作模式：{快速 / 标准 / 组合}
- 下一步 Skill：
- 成稿后必过门禁：`writing-review` 交付复审（内容生成/改写任务）
- 可跳过阶段与理由：
```

## 反模式

- **填表式追问**：为了把模板每一栏填满，连问 6~8 个无关细节。只问会影响路由或承诺边界的缺口。
- **动作空心化**：把“读完后要完成的动作”写成“了解这件事”。必须具体到可观测动作（如“拍板选方案 B”“完成重试配置”“点击预约”）。
- **契约越权成稿**：用户只要定方向和边界，却顺手把 1500 字正文写出来。

## 完成门禁

- 读者、核心动作、渠道、风格和交付形式无歧义；
- 事实边界、不可承诺项和待决策项全部标出；
- 给出明确的下一个 Skill 与可跳过阶段；若下一步是内容生成/改写类 Skill，明确标注成稿后必须走 `writing-review` 交付复审（过审/发布前必过）；
- 未越权生成完整正文。
