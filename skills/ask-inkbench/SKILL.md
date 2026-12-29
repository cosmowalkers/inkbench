---
name: ask-inkbench
metadata:
  package: inkbench
description: "在用户不确定该用哪个 InkBench 写作 Skill、目标混杂或约束不清，或询问「从哪下手/先做什么」与需要多阶段/多渠道最短路径时使用；只给出最短可行路径与下一步调用指令，不代写正文，不用于目标明确的常规直接起草。"
---

# ask-inkbench

InkBench（墨台）的轻量总路由索引。只做一件事：识别用户的真实任务与当前所处阶段，给出**最短可行路径**和下一步调用指令，不代替目标 Skill 生成半成品正文。目标明确的常规起草、审校、格式转换或沟通消息应直接进入对应内容 Skill，不经过本路由。

> 调用说明：本 Skill 为 `model-invoked` 轻量路由；路由结果中的阶段/辅助工具（`setup-inkbench`、`writing-brief`、`writing-materials`、`writing-structure`、`writing-format`、`writing-visual-brief`）属于 `user-invoked`，需要在回复中给出用户可直接执行的下一步指令，不要假装已代其执行。

> 子包说明：若目标客户端只安装了 `inkbench-core`（9 个），路由表中未安装的 `writing-brief`/`writing-marketing`/`writing-communication`/`writing-format`/`writing-visual-brief` 分支应忽略，改用已装 Skill 完成或提示用户补装全量包；不假装已调用未安装的 Skill。

共享词汇、断言状态与产物规范见 `writing-core`（[SKILL.md](../writing-core/SKILL.md)）；工作流模式见 [workflow-contract.md](../writing-core/references/workflow-contract.md)。首次配置个人文风与术语表请先调用 `setup-inkbench`。

## 路由判断维度

从用户已有信息里直接提取，已明确的不重复追问：

- **当前所处阶段**：首次配置偏好 / 目标不清 / 只有零散材料 / 材料齐但无主线 / 可直接成稿 / 已有成稿要审校或去 AI 味 / 只需格式转换 / 只需视觉交接；
- **目标读者与动作**：读者是谁，读完要拍板、照做、理解、互动还是转化；
- **载体与渠道**：工作文档、日常沟通、长文/口播、社交/营销、产品界面、HTML/Markdown 或视觉交接。

## Skill 全景路由表

### 一、直达写作与审校（Model-Invoked，常规任务优先直接进入）

> **交付复审强制约束**：任何内容生成/改写任务（专业、编辑、营销、产品、沟通，以及 `writing-format` 的渠道适配模式）的路径终点都必须包含 `writing-review` 交付复审，通过后方可交付、发布或声称“过审”；不得写“必要时再 review”或建议跳过。纯格式转换、材料/结构/视觉 brief 不生成对外文案，不强制复审（视觉 brief 若把 alt 文本单独对外发布，须按内容 Skill 走交付复审）。仅用户显式说“不用审校/跳过 review/直接给草稿”时例外，并需标注 `未复审（用户显式豁免）`。

| 用户任务或状态 | 推荐 Skill | 核心边界 |
| --- | --- | --- |
| PRD、技术方案、调研报告、周报/延期汇报、会议纪要、正式决策邮件、API、教程、操作手册、排障 | `writing-professional` | 决策与可执行性优先，区分已完成/进行中/计划 |
| 日常非正式邮件、私信、请假、催办、拒绝、道歉、邀请、感谢、祝福、冲突缓和 | `writing-communication` | 动作清楚、保留关系与隐私边界 |
| 博客、阅读型公众号长文、科普、行业解读、评论、经验分享、演讲与知识/叙事类短视频口播、个人叙事 | `writing-editorial` | 非虚构须过五件具体材料门槛，保留作者声音 |
| 小红书、转化型公众号传播稿、朋友圈、推广、落地页、活动页、短视频推广口播、标题和 CTA | `writing-marketing` | 卖点与承诺须有依据，CTA 单一可执行 |
| 按钮、表单、空状态、错误提示、确认弹窗、帮助文案、onboarding、更新说明 | `writing-product` | 动作+对象明确，高风险限制在确认前可见 |
| 已有成稿要查事实/结构/渠道/表达/交付风险，或要求“去 AI 味 / 自然些 / 保留我的口吻” | `writing-review` | 交付复审只给结论与阻断项；只读审校只报告不改文件；保真自然化模式按载体交付 |

### 二、显式初始化、阶段与辅助工具（User-Invoked，按需显式调用）

| 用户任务或状态 | 推荐 Skill | 何时可跳过 |
| --- | --- | --- |
| 首次使用 InkBench，想配置个人文风样本、术语表、禁用词或默认落盘目录 | `setup-inkbench` | 已有 `.inkbench/preferences.md` 或使用默认配置时跳过 |
| 不知道写给谁、为什么写、发到哪，或同时混杂多个冲突目标 | `writing-brief` | 读者、目标、渠道和边界已清楚时直接跳过 |
| 只有零散想法、聊天记录、会议材料、案例或经历，缺主线和来源盘点 | `writing-materials` | 事实清单与来源已齐备时跳过 |
| 材料已齐，但中心主张、论证层级、结论顺序或渠道骨架不清 | `writing-structure` | 已有稳定大纲或短文案时跳过 |
| 已有定稿正文，只需转 Markdown、单文件 HTML、既有模板或多渠道发布排版 | `writing-format` | 不需要格式或渠道适配时跳过 |
| 需要从文章或方案中提取配图、封面、信息图、流程图或视频画面交接说明 | `writing-visual-brief` | 纯文本或无视觉理解门槛时跳过 |

## 最短路径速查

- **首次上手配置**：`setup-inkbench`
- **短文案 / 日常沟通 / 界面文案**：`writing-communication` / `writing-marketing` / `writing-product` → `writing-review` 交付复审（必走）
- **已有成稿审校 / 去 AI 味**：直接进 `writing-review`
- **专业长文（材料杂、结构乱）**：`writing-materials` → `writing-structure` → `writing-professional` → `writing-review`
- **非虚构长文 / 个人叙事**：`writing-materials` → `writing-structure` → `writing-editorial` → `writing-review`
- **一稿多发（组合模式）**：`writing-brief` → `writing-materials` → 冻结共享事实基线 → 各内容类型 Skill → 每个对外渠道版本经 `writing-review` 交付复审 → (可选) 纯格式 `writing-format`（不改内容）；若走渠道适配 `writing-format` → 再次 `writing-review` 交付复审
- **只要格式转换 / 只要视觉需求**：纯格式转换直接进 `writing-format`（不改内容，无需文案复审；仍须通过 `check_format.py --strict`）；`writing-format` 渠道适配模式仍需 `writing-review` 交付复审；视觉交接直接进 `writing-visual-brief`（不生成对外文案；alt 文本若单独对外发布须走交付复审）

## 路由响应格式

先给结论，最多列三项，避免长篇铺垫：

```text
推荐：`writing-structure`
原因：材料已齐且目标是技术评审会，当前瓶颈是结论后置与章节平铺，先定中心主张和骨架最省返工。
下一步：调用 `writing-structure` 产出结构稿，确认后进入 `writing-professional` 成稿，成稿后必须走 `writing-review` 交付复审，通过后方可过审/发布（若已有确定大纲，可直接 `writing-professional` 成稿 → `writing-review` 交付复审）。
```

若发现材料严重缺口、事实冲突或高风险承诺（如要求凭空编造客户数或转化率），在路由结论中直接点出阻塞项并给出处理选项，不替用户补齐事实。

## 完成门禁

- 给出唯一明确的下一步 Skill（多渠道组合任务给出有序最短路径）；
- 内容生成/改写任务的路径必须包含 `writing-review` 交付复审，不得以“必要时再审校”替代或建议跳过（用户显式豁免除外）；
- 写清推荐理由、所需输入与可跳过条件；
- 指出已发现的事实缺口或冲突风险（如有）；
- 停在路由建议，不代替目标 Skill 写正文或大纲。
