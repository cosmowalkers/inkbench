---
name: writing-format
metadata:
  package: inkbench
description: "仅在用户显式调用或明确要求将已定稿内容做格式转换（Markdown、单文件 HTML、既有模板或渠道排版）时执行，默认保真不改写事实，不承担营销渠道策划。"
disable-model-invocation: true
---

# 格式与渠道适配

负责呈现形式与发布适配，不重新发明内容。先明确区分**纯格式模式**与**渠道适配模式**，避免借排版之名私加卖点、CTA 或篡改事实。

先遵循 `writing-core`（[SKILL.md](../writing-core/SKILL.md)）；按需读取 [channel-presets.md](../writing-core/references/channel-presets.md)、[technical-style.md](../writing-core/references/technical-style.md)、[typography.md](../writing-core/references/typography.md)、[workflow-contract.md](../writing-core/references/workflow-contract.md)、[artifact-contract.md](../writing-core/references/artifact-contract.md) 和 [conflict-resolution.md](../writing-core/references/conflict-resolution.md)。

## 模式判定（必须先定性）

- **纯格式模式（默认）**：用户要转 Markdown、整理标题层级/表格/代码块、套既有模板或转单文件 HTML。**只动结构呈现与视觉层级，严禁新增或改写 CTA、话题标签、卖点、结论和数字**。
- **渠道适配模式**：仅当用户明确要求把定稿正文做**不发生内容策划变更**的渠道排版适配（调整顺序、分段、长度、标签，且不新增营销卖点/承诺）时启用；需要重新设计标题钩子、卖点表达、新 CTA 或营销打法的内容级渠道重构，应交给 `writing-marketing`。即便在排版模式，也必须冻结并列出共享事实与新增承诺；若新增承诺缺少依据，触发确认门禁。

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
5. **用脚本自动做格式校验（必过门禁）**：
   - **何时运行**：无论最终在聊天内交付还是落盘，Markdown 或单文件 HTML 输出都必须运行以下零依赖检查脚本（聊天内交付时先写入系统临时目录，如 `/tmp/`，通过后再输出并删除临时文件，不写入当前工作目录）：

   ```bash
   python3 skills/writing-format/scripts/check_format.py --strict <目标文件路径>
   python3 skills/writing-format/scripts/lint_typography.py <目标文件路径>
   ```

   - **外部项目路径与排版修复**：在外部业务项目中执行时，请把脚本路径替换为当前客户端已安装技能目录下的实际路径（如 `~/.claude/skills/writing-format/scripts/check_format.py`、`~/.codex/skills/writing-format/scripts/lint_typography.py` 或 `.agents/skills/writing-format/scripts/...`），不要直接照搬本仓库相对路径。中文排版（中英文空格、标点、错词、数字单位）用 `lint_typography.py` 检查，确定项可 `--fix --diff` 预览后修复，项目专名用 `--keep` 跳过（规则见 [typography.md](../writing-core/references/typography.md)）。
   - **脚本静态盲区需人工复核**：`--strict` 会把警告也作为失败，静态覆盖标题跳级、未闭合代码块、空链接与空引用定义、HTML viewport/外链与本地资源依赖（含内联 style 与 `data-src` 懒加载）、CSS 变量、`localStorage` 降级（`try`/`catch`/`finally` 体内均视为合法保护区）与字号检查。但以下项脚本测不到，需人工复核并在交付中如实说明：JS 运行时动态外链（`fetch`/`import()`/`createElement('script')`/`Worker`）、`<script>` 中含复杂正则表达式（如带引号的正则字面量）时可能影响后续外链判断、下划线式标题（`===`/`---`）跳级、`375px` 实际渲染、对比度与屏幕阅读器表现。
   - **无脚本环境怎么办**：客户端没有命令行或 Python 时，必须说明具体原因并人工逐条核对上述硬基准，不得默认跳过。
6. **附简短改动说明与复审**：列出被拆分、表格化、移动或因渠道限制被压缩的部分。纯格式模式不改变内容，可不做文案交付复审，但必须通过上面的 `check_format.py --strict` 校验；**渠道适配模式**改写了渠道文案，交付或过审前必须按 [writing-review](../writing-review/SKILL.md) 的**交付复审模式**完成过审门禁（门禁规则与结论口径见 [workflow-contract.md](../writing-core/references/workflow-contract.md)），并在成品正文之外保留一行 `交付复审：通过（writing-review）` 或 `交付复审：修改后通过（已复检）`；仅当用户显式豁免时跳过并标注 `未复审（用户显式豁免）`。

## 反模式

- **借排版塞私货**：用户只要“转成 Markdown”或“做成 HTML”，却擅自补了一段“欢迎点赞关注收藏”的 CTA 或改写了原稿里的保守措辞。
- **HTML 假单文件**：引入了 Google Fonts、Tailwind CDN 或外链图标库，离线打开直接样式崩坏。
- **误伤技术字面量**：中英文加空格或全半角转换时，把 URL、命令参数、JSON 键名或代码里的引号改坏。

## 完成门禁

- 已明确执行的是纯格式模式还是渠道适配模式；
- 共享事实、核心判断、确定程度与机器可读内容全部保真；
- 渠道适配模式下已显式列出共享事实、渠道特有处理、新增 CTA 与新增承诺；
- 落盘产物及聊天内交付的 Markdown/HTML 产物均已通过 `check_format.py --strict` 校验（脚本环境不可用时须说明原因并人工核对全部硬基准），且未经授权不覆盖原稿。
- 渠道适配模式已通过 `writing-review` 交付复审（或记录用户显式豁免并标注未复审）；纯格式模式无需文案复审。
