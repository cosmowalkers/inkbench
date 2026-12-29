# 工作流契约

## 三种模式

### 快速模式（默认）

适合单篇短文案、日常沟通、界面文案、局部改写、保真润色和约束已明确的任务；**默认聊天内直接交付，不建中间文件**：

```text
确认缺口（如有） → 直接进入内容类型 / 审校 / 格式 Skill → 聊天内交付
```

### 标准模式

适合材料多、需要反复评审的 PRD、技术方案、长篇报告或深度文章；可按需启用产物目录落盘交接：

```text
writing-brief → writing-materials → writing-structure
  → 内容类型 Skill → writing-review → (可选) writing-format
```

### 组合模式

适合同一份材料同步输出多个渠道版本；先冻结共享事实基线，再分渠道成稿：

```text
writing-brief → writing-materials → 共享事实基线（multi-channel.md）
                                      ├→ writing-professional
                                      ├→ writing-editorial
                                      ├→ writing-marketing
                                      ├→ writing-product
                                      └→ writing-visual-brief
```

## 中间产物对照

| 产物 | 负责 Skill | 作用 | 常见下一步 |
| --- | --- | --- | --- |
| 内容契约（`brief.md`） | `writing-brief` | 明确意图、受众、渠道、风格、约束和产物 | 材料、结构或直接成稿 |
| 材料账本（`materials.md`） | `writing-materials` | 梳理事实、判断、案例、来源、冲突与待核实项 | 结构或内容类型成稿 |
| 结构稿（`structure.md`） | `writing-structure` | 明确中心主张、MECE 骨架、渠道顺序和证据位 | 内容类型成稿 |
| 多渠道基线（`multi-channel.md`） | `writing-marketing` / 组合模式 | 冻结共享事实、核心主张与渠道差异记录 | 各渠道成稿与审校 |
| 审校报告（`review.md`） | `writing-review` | 按五类维度列出问题、依据与交付结论 | 授权修订或交付 |
| 视觉 brief（`visual-brief.md`） | `writing-visual-brief` | 交接配图位置、类型、构图、文字与替代文本 | 视觉制作 Skill 或人工制作 |

目录、状态与 `manifest.md` 规范见 [artifact-contract.md](artifact-contract.md)。

## 交接规则

1. 每个阶段只解决自己的问题，不把 `待核实` 或 `冲突` 伪装成事实传给下一阶段。
2. 落盘模式下，阶段之间只传递文件路径、状态与阻塞项，不把整份规范复制到上下文。
3. 原稿默认只读；重构或授权修订写入新文件。
4. 渠道改写可改顺序、长度和行动方式，不得改共享事实基线与确定程度。
5. 组合模式多渠道输出时，必须在 `multi-channel.md` 或回复中显式列出：共享事实、共享核心主张、各渠道特有处理、新增 CTA 与新增承诺。
