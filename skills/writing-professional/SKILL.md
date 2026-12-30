---
name: writing-professional
metadata:
  package: inkbench
description: "撰写或重构工作与专业文档：PRD、需求说明、技术方案、调研报告、周报/延期汇报、会议纪要、正式决策邮件与通知、API、教程、操作手册与排障。"
---

# 专业写作

让读者在最短时间内**做出决策、理解系统或无歧义执行操作**。先锁死事实、边界条件、完成状态与操作顺序，再打磨表达。

- **必读参考**：`writing-core`（[SKILL.md](../writing-core/SKILL.md)）、[technical-style.md](../writing-core/references/technical-style.md)（技术与文档规范），以及下方对应体裁的一份专用指南；
- **按需查阅（仅异常/落盘时读取）**：需预设风格或渠道约束时读 [style-presets.md](../writing-core/references/style-presets.md) / [channel-presets.md](../writing-core/references/channel-presets.md)，遇高风险断言或材料冲突时读 [claim-status.md](../writing-core/references/claim-status.md) / [conflict-resolution.md](../writing-core/references/conflict-resolution.md)，多阶段交接或落盘时读 [workflow-contract.md](../writing-core/references/workflow-contract.md) / [artifact-contract.md](../writing-core/references/artifact-contract.md)。

边界：正式决策邮件/对外通知（含明确拍板项与责任归属）、API/教程/操作手册/排障与产品发布公告走本 Skill；日常非正式邮件、私信、催办、道歉、拒绝走 `writing-communication`；界面内按钮/空状态/错误提示/确认弹窗等微文案走 `writing-product`。

## 按体裁加载专用指南（渐进披露）

动笔前先判定文档体裁，**只读取对应分支的一份参考**：

- PRD、需求说明、技术方案、架构设计、调研与决策材料 → [references/prd-and-rfc.md](references/prd-and-rfc.md)
- API 参考、教程、操作手册、迁移指南与故障排查 → [references/ops-and-api.md](references/ops-and-api.md)
- 周报、日报、项目延期/向上汇报、复盘、会议纪要与正式记录邮件 → [references/reports-and-minutes.md](references/reports-and-minutes.md)

## 工作步骤

1. **定体裁与读者动作**：明确读者是谁、读完要拍板还是执行；若材料严重缺失或主线混乱，先一次性补问最多 3 个关键缺口（或建议先跑 `writing-materials` / `writing-structure`）。
2. **核验一手事实**：对照代码、配置、测试、UI 或用户提供的原始材料；无法证实的数字、默认值、错误码、SLA 或上线日期统一标为 `待核实`（缺事实），需要人拍板的事项单列 `待决策项`，绝不脑补。
3. **结论前置成稿**：
   - 按对应体裁参考的骨架起草：首屏亮结论、推荐方案或适用范围，再展开依据、步骤、取舍、风险与回滚/失败处理。
   - 用户要求补全正式方案时，**不得把核心设计整节留白**：通用工程设计可写成显式标注 `建议（待评审）` 的建议；未提供的数字、窗口、SLA、压测数据与排期仍统一标 `待核实` / `待决策项`。
4. **严守时间态与机器可读内容**：严格区分 `已完成`、`进行中`、`计划` 与 `建议`；命令、路径、URL、字段名、配置项、错误原文与代码片段一字不改。
5. **去噪复核**：删除“随着业务快速发展……”类空泛开场、宣传腔和无增量总结段；确认线性步骤用列表、参数/对比用表格。
6. **交付与复审**：
   - 成稿后必须按 [writing-review](../writing-review/SKILL.md) 的**交付复审模式**完成过审门禁（口径见 [workflow-contract.md](../writing-core/references/workflow-contract.md)），通过后方可交付、发布或声称过审，并在成品正文外保留一行 `交付复审：通过（writing-review）` 或 `交付复审：修改后通过（已复检）`。
   - 仅当用户显式说“不用审校 / 跳过 review / 直接给草稿”时可跳过，并标注 `未复审（用户显式豁免）`。
   - 默认聊天内直接交付（多阶段落盘模式写入 `{output-root}/content/professional.md` 与 `review.md`）。

## 反模式

- **把计划写成已完成**：把“下周准备灰度”写成“已支持灰度发布”，或用“基本完成”掩盖未验收项。
- **只有理想路径（Happy Path）**：方案不写迁移代价与回滚步骤，教程/排障不写前置权限与失败恢复。
- **平铺背景藏结论**：给老板或评审会看的文档前 500 字都在回顾立项背景，推荐方案和待拍板项埋在最后。
- **篡改技术字面量**：把报错原文翻译成中文意译，或顺手把字段名改大小写。

## 完成门禁

- 关键技术与业务断言均可追溯，缺口明确标为 `待核实`；
- `已完成`、`进行中`、`计划` 和 `建议` 界限清晰；
- 已按对应体裁补齐必要说明（目标与范围边界含非目标/Out of Scope、取舍、回滚、前置条件、失败处理、待决策项；正式方案含可评审的核心设计或显式标注的建议）；
- 机器可读内容与错误原文零改写；
- 未覆盖用户原稿。
- 已通过 `writing-review` 交付复审（或记录用户显式豁免并标注未复审），未复审不得标注可直接发布/已过审。
