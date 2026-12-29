# 工作流契约

## 三种模式

### 快速模式（默认）

适合单篇短文案、日常沟通、界面文案、局部改写、保真润色和约束已明确的任务；**默认聊天内直接交付，不建中间文件**：

```text
确认缺口（如有） → 内容类型 / 改写 Skill 成稿 → writing-review 交付复审（必过门禁） → 聊天内交付
```

### 标准模式

适合材料多、需要反复评审的 PRD、技术方案、长篇报告或深度文章；可按需启用产物目录落盘交接：

```text
writing-brief → writing-materials → writing-structure
  → 内容类型 Skill → writing-review 交付复审（必过门禁）
  → (可选) 纯格式 writing-format（不改内容）；若走渠道适配 writing-format → writing-review 二次交付复审
```

### 组合模式

适合同一份材料同步输出多个渠道版本；先冻结共享事实基线，再分渠道成稿：

```text
writing-brief → writing-materials → 共享事实基线（multi-channel.md）
                                      ├→ writing-professional → writing-review 交付复审
                                      ├→ writing-editorial   → writing-review 交付复审
                                      ├→ writing-marketing   → writing-review 交付复审
                                      ├→ writing-product     → writing-review 交付复审
                                      └→ writing-visual-brief（不生成对外文案，不强制复审；alt 文本若单独对外发布须走交付复审）
                                      → 可选纯格式 writing-format（不改内容）；渠道适配 writing-format → writing-review 二次交付复审
```

## 交付复审门禁（强制）

1. **适用范围**：`writing-professional`、`writing-editorial`、`writing-marketing`、`writing-product`、`writing-communication` 生成或改写文案后，以及 `writing-format` 的渠道适配模式，在交付、发布或标注“过审/可直接发布”前，**必须**按 `writing-review` 的交付复审模式检查并给出结论。纯格式转换（不改内容）、`writing-brief`/`writing-materials`/`writing-structure`/`writing-visual-brief` 不生成对外文案，不强制复审；**例外**：视觉 brief 中的 alt 文本若单独作为对外发布内容，须按对应内容 Skill 走交付复审。
2. **门禁流程**：内容 Skill 完成初稿 → 以初稿 + 用户材料/共享事实基线 + 目标渠道调用 `writing-review` 交付复审 → 结论为 `通过` / `修改后通过` / `不通过`：
   - `通过`：方可交付或进入 `writing-format`/发布，在成品正文之外的回复末尾保留一行 `交付复审：通过（writing-review）`；
   - `修改后通过`：内容 Skill 必须按阻断项修复并复检，通过后再交付，标注 `交付复审：修改后通过（已复检）`；
   - `不通过`：不得交付为“可发布/已过审”稿，只能交付阻断项与待补证据，修复后重新复审。
3. **落盘模式**：`review.md` 记录交付复审结论、阻断项与复检结果；未通过复审且未记录用户显式豁免前，`manifest.md` 不得标记为 `ready-for-format` 或 `delivered`；用户显式豁免须在 `review.md` 与 `manifest.md` 中记录。
4. **显式豁免**：仅当用户明确说“不用审校 / 跳过 review / 直接给草稿”时可跳过；交付中必须标注 `未复审（用户显式豁免）`，且不得声称已过审或可直接发布。
5. **不重复复审**：`writing-review` 自身输出的只读审校报告或保真自然化成稿，其完成门禁即复审结果，不再套第二层交付复审。

## 中间产物对照

| 产物 | 负责 Skill | 作用 | 常见下一步 |
| --- | --- | --- | --- |
| 内容契约（`brief.md`） | `writing-brief` | 明确意图、受众、渠道、风格、约束和产物 | 材料、结构或直接成稿 |
| 材料账本（`materials.md`） | `writing-materials` | 梳理事实、判断、案例、来源、冲突与待核实项 | 结构或内容类型成稿 |
| 结构稿（`structure.md`） | `writing-structure` | 明确中心主张、MECE 骨架、渠道顺序和证据位 | 内容类型成稿 |
| 多渠道基线（`multi-channel.md`） | `writing-marketing` / 组合模式 | 冻结共享事实、核心主张与渠道差异记录 | 各渠道成稿与审校 |
| 审校/交付复审记录（`review.md`） | `writing-review` | 交付复审结论（通过/修改后通过/不通过）、阻断项与依据 | 内容 Skill 修复后交付或进入格式适配 |
| 视觉 brief（`visual-brief.md`） | `writing-visual-brief` | 交接配图位置、类型、构图、文字与替代文本 | 视觉制作 Skill 或人工制作 |

目录、状态与 `manifest.md` 规范见 [artifact-contract.md](artifact-contract.md)。

## 交接规则

1. 每个阶段只解决自己的问题，不把 `待核实` 或 `冲突` 伪装成事实传给下一阶段。
2. 落盘模式下，阶段之间只传递文件路径、状态与阻塞项，不把整份规范复制到上下文。
3. 原稿默认只读；重构或授权修订写入新文件。
4. 渠道改写可改顺序、长度和行动方式，不得改共享事实基线与确定程度。
5. 组合模式多渠道输出时，必须在 `multi-channel.md` 或回复中显式列出：共享事实、共享核心主张、各渠道特有处理、新增 CTA 与新增承诺。
6. 所有内容生成/改写任务的交接必须包含交付复审结论；未复审或复审不通过的稿件不得标记为可发布/已过审。
