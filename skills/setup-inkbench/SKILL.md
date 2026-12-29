---
name: setup-inkbench
metadata:
  package: inkbench
description: "仅在用户显式调用或明确要求初始化、配置或校准 InkBench 个人文风、术语表、禁用词与默认交付偏好时执行，不用于常规起草。"
disable-model-invocation: true
---

# InkBench 初始化配置

帮用户在 2 分钟内把 InkBench（墨台）对齐到当前项目或个人写作习惯，生成可跨客户端复用的 `preferences.md`（Claude Code / Codex / Cursor / Antigravity / Copilot / OpenClaw 共享同一份配置）。

先遵循 `writing-core`（[SKILL.md](../writing-core/SKILL.md)）的交互协议与 [preferences.md](../writing-core/references/preferences.md) 字段规范。

## 工作步骤

### 1. 检查现有环境（只读探测）

在提问前先静默检查以下文件是否存在，避免重复询问已知信息：
- 项目级配置：`.inkbench/preferences.md`（以及旧路径 `.cool-writing/preferences.md`）
- 个人级配置：`${XDG_CONFIG_HOME:-$HOME/.config}/inkbench/preferences.md` 或 `$HOME/.inkbench/preferences.md`
- 项目术语与约定：根目录 `GLOSSARY.md`、`AGENTS.md`、`CLAUDE.md`
- **旧写作路由冲突检查**：检查项目 `AGENTS.md` / `CLAUDE.md` 以及用户全局 `~/.dsh/AGENTS.md`、`~/.codex/AGENTS.md`、`~/.claude/CLAUDE.md`、`~/.agents/AGENTS.md`。若其中存在将中文写作硬路由到其他旧写作 Skill 的规则，主动提醒用户这些全局规则优先级更高、会拦截 InkBench 自动触发，并给出逐项替换建议（未经明确授权不擅自修改全局 `AGENTS.md` / `CLAUDE.md`）：
  - `shuorenhua` → `writing-professional`（周报/通知/更新说明）或 `writing-communication`（非正式沟通）
  - `tech-doc-style-chinese` → `writing-professional`（技术/产品文档）或 `writing-product`（界面文案）
  - `human-writing` → `writing-editorial`（叙事/博客/科普/口播）
  - `humanizer-zh` → `writing-review`（交付复审 / 只读审校 / 保真自然化）
  - `pyramid-doc` / `ask-cool-writing` → `writing-structure` / `ask-inkbench`

若已存在旧路径 `.cool-writing/preferences.md`，先告知用户并询问是否迁移到 `.inkbench/preferences.md`。

### 2. 一次性合并确认核心偏好（最多 3 问）

使用当前运行时的内置问答工具（无内置工具时用编号纯文本一次性提问），每题标明「推荐选项」：

1. **配置作用域**：
   - 项目级 `.inkbench/preferences.md`（推荐用于团队仓库/固定产品文档）
   - 个人全局 `~/.inkbench/preferences.md`（推荐用于跨项目通用个人写作；若步骤 1 已探测到 XDG 路径 `${XDG_CONFIG_HOME:-$HOME/.config}/inkbench/preferences.md`，默认就地更新 XDG 文件，避免被高优先级路径遮蔽）
2. **主打写作场景与默认交付模式**：
   - 技术/产品专业文档 + 默认聊天内交付（推荐）
   - 非虚构长文/个人叙事 + 默认聊天内交付
   - 多阶段长文/多渠道协作 + 默认落盘到 `writing-artifacts/`
3. **作者声音样本与禁用词（可选）**：
   - 请用户提供 1~2 篇本人写过的满意文章路径（或直接贴 1~2 段），以及个人讨厌的词（如“赋能 / 抓手 / 一文读懂”）；也可直接跳过使用默认值。

### 3. 提炼客观文风画像（仅当用户提供了历史样本时）

通读样本，提炼 **3~5 条具体、可执行的风格特征**写入 `voice_notes`：
- 句子长度分布与段落节奏（例如“短句为主，每段 2~3 句”）；
- 开头与收尾习惯（例如“首句直给结论，不写总结升华段”）；
- 说话位置与语气特征（例如“第一人称克制复盘，保留犹豫与边界”）；
- 严禁把样本中的具体经历、公司名或数字抄进配置。

### 4. 生成配置并安全落盘

1. 自动创建目标目录（不覆盖已有无关文件；若目标 `preferences.md` 已存在，先展示 diff 并征得确认后再更新）。
2. 写入标准 YAML frontmatter 格式的 `preferences.md`（符合 [preferences.md](../writing-core/references/preferences.md) 规范）；若工作区发现了 `GLOSSARY.md`，自动填入 `glossary_path`。
3. 若为项目级配置且选择落盘模式，检查 `.gitignore` 是否已忽略 `writing-artifacts/`；未忽略时仅给出建议，未经授权不擅自修改 `.gitignore`。

### 5. 输出验收摘要

用简短列表反馈：
- 已写入的配置文件路径与作用域；
- 生效的关键字段（默认风格、交付模式、术语表、禁用词、`voice_notes` 摘要）；
- 1 条立即可用的下一步测试命令（例如「现在可以直接把一段草稿发给我说『帮我去去 AI 味』，验证你的文风配置是否生效」）。

## 反模式

- **问卷式盘问 8~10 题**：一次超过 3 问会直接劝退首次用户；非关键字段用合理默认值，后续可随时重跑 `setup-inkbench` 调整。
- **静默覆盖已有配置**：已有 `preferences.md` 时必须先读取保留未改字段，并确认后再写入。
- **空洞文风描述**：把 `voice_notes` 写成“文笔优美、专业大气、生动有趣”这类无法改变模型行为的空话；必须写成具体的句长、结构与边界约束。

## 完成门禁

- 已探测现有配置与项目术语表，未重复询问已知项；
- 已生成或更新合法的 `preferences.md`，且未覆盖用户其他已有配置；
- 若用户提供样本，`voice_notes` 为具体可执行特征且未混入样本事实；
- 向用户明确反馈配置文件路径与下一步验证方式。
