---
name: writing-format
description: "仅在用户显式要求将已定稿内容做格式转换（Markdown、单文件 HTML、既有模板或渠道排版）时执行，默认保真不改写事实。"
disable-model-invocation: true
---

# 格式与渠道适配

负责呈现形式与发布适配，不重新发明内容。先明确区分**纯格式模式**与**渠道适配模式**，避免借排版之名私加卖点、CTA 或篡改事实。

先遵循 `writing-core`（[SKILL.md](../writing-core/SKILL.md)）；按需读取 [channel-presets.md](../writing-core/references/channel-presets.md)、[technical-style.md](../writing-core/references/technical-style.md)、[workflow-contract.md](../writing-core/references/workflow-contract.md)、[artifact-contract.md](../writing-core/references/artifact-contract.md) 和 [conflict-resolution.md](../writing-core/references/conflict-resolution.md)。

## 模式判定（必须先定性）

- **纯格式模式（默认）**：用户要转 Markdown、整理标题层级/表格/代码块、套既有模板或转单文件 HTML。**只动结构呈现与视觉层级，严禁新增或改写 CTA、话题标签、卖点、结论和数字**。
- **渠道适配模式**：仅当用户明确要求把正文改写成某渠道发布稿（如“改成小红书 / 朋友圈 / 口播稿”）时启用。允许调整顺序、分段、长度、CTA 与标签，但**必须冻结并列出共享事实、渠道特有处理、新增 CTA 与新增承诺**；若新增承诺缺少依据，触发确认门禁。

## 工作步骤

1. **锁定模式与不可改写项**：确认源内容、目标格式/渠道，列出必须原样保留的机器可读内容（命令、路径、URL、字段名、数字、错误原文与代码）。
2. **映射结构**：把散文中的并列对比转为表格、明确步骤转为有序列表、代码与配置标明语言；Markdown 标题严格逐级递增，不跳级。
3. **单文件 HTML 硬基准**（仅 HTML 输出时执行）：
   - 零外部依赖（不外链 CDN CSS/JS/字体，图标用内联 SVG）；
   - 配色统一使用 CSS 语义变量，支持深浅主题（`prefers-color-scheme` 或主题切换）；
   - 最小字号 ≥ `12px`，兼容桌面端与移动端 `375px` 视口且无横向溢出；
   - 涉及 `localStorage` 时用 `try/catch` 降级；
   - 若写入仓库正式文件，优先遵守项目既有规范。
4. **安全输出**：默认聊天内交付；需要落盘时写入 `{output-root}/formatted/` 或用户指定新路径，**不静默覆盖原稿**（同名文件存在时先说明或按时间戳备份）。
5. **运行确定性格式校验**：对落盘的 Markdown 或单文件 HTML 文件，执行自带零依赖脚本检查：
   ```bash
   python3 scripts/check_format.py <目标文件路径>
   ```
   （脚本位于本 Skill 目录的 `scripts/check_format.py`；若已安装到目标路径则使用对应路径。）核对标题跳级、未闭合代码块、空链接、HTML 外链依赖与响应式元标签，修复报告的问题后再交付。
6. **附简短改动说明**：列出被拆分、表格化、移动或因渠道限制被压缩的部分；需要最终把关时建议交给 `writing-review`。

## 反模式

- **借排版塞私货**：用户只要“转成 Markdown”或“做成 HTML”，却擅自补了一段“欢迎点赞关注收藏”的 CTA 或改写了原稿里的保守措辞。
- **HTML 假单文件**：引入了 Google Fonts、Tailwind CDN 或外链图标库，离线打开直接样式崩坏。
- **误伤技术字面量**：中英文加空格或全半角转换时，把 URL、命令参数、JSON 键名或代码里的引号改坏。

## 完成门禁

- 已明确执行的是纯格式模式还是渠道适配模式；
- 共享事实、核心判断、确定程度与机器可读内容全部保真；
- 渠道适配模式下已显式列出共享事实、渠道特有处理、新增 CTA 与新增承诺；
- 落盘产物已通过 `check_format.py` 校验（或说明跳过原因），且未经授权不覆盖原稿。
