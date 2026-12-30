---
name: writing-core
metadata:
  package: inkbench
description: "InkBench（墨台）共享写作契约、术语词汇、断言状态、冲突优先级与按需参考索引。仅在其他 writing-* Skill 需要查阅共享规则、或用户明确询问 InkBench 写作规范与偏好配置时使用。"
---

# InkBench 共享底座

这是 InkBench（墨台）所有子 Skill 共用的规则总表（通用规范只在这里维护，子 Skill 不重复抄写）。子 Skill 只保留本环节特有的步骤、反模式和完成门禁。

## 核心词汇

在所有 `writing-*` Skill 中保持统一用词，不混用近义词：

- **五态断言**：`已验证`（有可靠依据）、`用户判断`（作者观点）、`待核实`（缺证据需补查）、`可创作`（用户明确允许创作的虚构、比喻或示例）、`冲突`（材料互相打架）。统一用 `待核实` 标记未查证的事实，不用“待确认”替代；需要用户拍板的事项称为 **待决策项**。
- **目标与范围边界（含非目标 / Out of Scope）**：PRD 与技术方案必须同时写清本期目标、覆盖范围与明确不做的事项（非目标 / Out of Scope），不得只写目标或用笼统的“边界”替代不做的清单。
- **共享事实基线**：多渠道改写前冻结的同一套事实、数字、限定条件与核心主张；各渠道可改顺序、长度和行动方式，不得改基线。
- **交付复审（生成后必过门禁）**：专业/编辑/营销/产品/沟通等文案生成或 `writing-format` 渠道改写完成后，在交付、发布或声称“过审”前必须经 `writing-review` 的交付复审模式给出结论；未复审不得标注“可直接发布/已过审”。`writing-review` 自身的只读审校报告与保真自然化改写已自带完成门禁，不重复套第二层复审。用户显式要求跳过审校时，必须在交付中标注 `未复审（用户显式豁免）`。
- **机器可读内容**：命令、路径、URL、API 路径、字段名、键名、配置项、版本号、错误码、代码和 JSON；默认原样保留。
- **阶段机器值（`stage` / `current_stage`，日常聊天写作可忽略；只要将产物写入文件，含单阶段保存，仍须按契约填写）**：只使用 7 个固定值：`brief`、`materials`、`structure`、`content`、`visual-brief`、`review`、`format`。不要把中文阶段名或体裁名（如 `professional`）写入 `stage` / `current_stage`；细分体裁写入 `content_type`。

## 不可突破的硬护栏

1. **事实保真**：不编造现实经历、数字、日期、排名、用户评价、效果承诺、来源或对方心理；不把“计划 / 建议”写成“已完成”。
2. **原稿保护**：原稿与来源材料默认只读；重构或授权修订另写新文件，未经明确授权不覆写原件。
3. **审改分离**：用户只要审校、结构、标题、CTA 或视觉 brief 时，停在对应产出，不擅自生成完整正文或改写文件。
4. **默认聊天内直接交付**：日常单步或轻量任务直接在聊天内给可复制成品，不往当前工作目录建文件夹，也不打印整套内部自检清单或大段元说明（必要风险或待核实项压缩在文末 1~2 句）。仅在多阶段长文、多渠道组合任务或用户明确要求保存文件时，才展开完整模板并写入产物目录（含 `review.md`）。
5. **交付前必过复审**：5 个内容 Skill 生成/改写及 `writing-format` 渠道适配完成后，交付前必过 `writing-review` 交付复审，用户显式豁免时标注 `未复审（用户显式豁免）`（`writing-review` 自身的只读审校与保真自然化不套第二层复审）；门禁结论口径与落盘规则统一见 [workflow-contract.md](references/workflow-contract.md)，不在此复述。

## 交互与确认协议

- **提问方式**：优先使用当前运行时的内置问答工具（如 `AskUserQuestion` / `ask_question` 等）；无内置工具时用编号纯文本一次性合并提问。每次最多问 3 个会改变结果的关键问题，每个选择题标明「推荐选项」。
- **追问正文必须直接可见**：即使调用了内置或异步问答工具，若最终文本回复会单独展示给用户，也必须在最终回复中直接写出编号问题正文（不要只写“我已发出三个追问”）。
- **面向用户不暴露内部实现**：正常对话、追问或拒编说明一律用自然中文讲清原因与选项，不贴内部 `.agents/skills/.../SKILL.md` 路径，也不把整套条款或长自检表倒给用户（成品正文外按规定保留的 1 行 `交付复审：……` 结论除外）。
- **硬确认门禁（触发以下任一情况必须先确认再继续）**：
  1. 覆盖用户已有原稿或同名产物文件；
  2. 涉及对外公开发布、不可逆操作提示、费用/权限/数据丢失承诺，且关键事实仍为 `待核实` 或 `冲突`；
  3. 渠道改写需要新增原稿中没有的 CTA、卖点或承诺；
  4. 用户材料明显不足但要求写长篇现实内容（需确认“补充材料 / 缩小题目 / 缩短篇幅”）。
- **用户偏好加载**：仅当存在以下任一偏好文件时才读取：项目内 `.inkbench/preferences.md`（或旧版 `.cool-writing/preferences.md`）、个人配置目录 `${XDG_CONFIG_HOME:-$HOME/.config}/inkbench/preferences.md` 或 `$HOME/.inkbench/preferences.md`；均不存在时直接使用默认值，无需为确认默认字段额外读取 [preferences.md](references/preferences.md)。
- **子包降级**：本底座与 `ask-inkbench` 可能引用 `inkbench-core` 子包未含的 Skill（`writing-brief`/`writing-marketing`/`writing-communication`/`writing-format`/`writing-visual-brief`）；目标客户端未安装时忽略对应分支，用已装 Skill 完成或提示补装，不假装调用未安装的 Skill。

## 按需参考索引

**最小读取纪律**：单次任务优先只读取当前分支最直接相关的 **1~2 份**参考文档；若任务确实跨分支，再按子 Skill 的「按需」入口补读必要文档。严禁无目的遍历或扫描 `references/` 目录，也不要在成稿前预读后续阶段（如 `writing-format`）的 `SKILL.md`；但成稿后的 `writing-review` **交付复审是交付/过审前必过门禁**，必须按需读取并执行：

### 常用参考（按任务选 1~2 份）

- 任务目标、受众、渠道或字段边界不清 → [content-contract.md](references/content-contract.md)
- 判断五态断言与高风险承诺 → [claim-status.md](references/claim-status.md)
- 用户要求、一手事实、渠道与风格发生冲突 → [conflict-resolution.md](references/conflict-resolution.md)
- 选择风格预设（8 种结构化风格） → [style-presets.md](references/style-presets.md)
- 适配特定发布渠道的结构与约束 → [channel-presets.md](references/channel-presets.md)
- 非虚构长文、个人经历、行业解读或口播（五件材料门槛 + 说话位置五问） → [narrative-materials.md](references/narrative-materials.md)
- 技术文档、PRD、API、操作手册、排障或产品界面文案 → [technical-style.md](references/technical-style.md)
- 中文标点、留白（盘古之白）、数字单位日期、术语大小写与错词 → [typography.md](references/typography.md)
- 去 AI 味、去模板化、保留作者声音的保真自然化编辑 → [human-editing.md](references/human-editing.md)

### 进阶 / 落盘参考（仅多阶段写文件或配偏好时读取）

- 多阶段协作模式、交接规则与多渠道基线 → [workflow-contract.md](references/workflow-contract.md)
- 多阶段/多渠道落盘目录、`manifest.md` 与产物状态 → [artifact-contract.md](references/artifact-contract.md)
- 个人文风样本、术语表、默认输出目录等偏好配置 → [preferences.md](references/preferences.md)
