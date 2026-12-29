# InkBench（墨台）

[English](README.en.md)

**反 AI 塑料味的事实驱动中文写作系统。**  
面向 Claude Code、Codex、Cursor、Antigravity、GitHub Copilot CLI、OpenClaw 等所有支持 `SKILL.md` 的 Agent 客户端：先锁事实边界、具体材料与中心主张，再成稿、保真审校与格式校验。

## 为什么做 InkBench

直接让通用大模型写中文，通常会遇到四类顽疾：材料不够就编例子凑字数、把计划写成已完成、方案背景铺半篇才亮结论、“去 AI 味”变成硬塞口头禅把数字改糊。

InkBench 用工程化的 Skill 纪律替代玄学提示词：

- **五态断言护栏**：强制区分 `已验证`、`用户判断`、`待核实`、`可创作` 与 `冲突`，不编造数据、排名、好评或对方心理；
- **非虚构五件具体材料门禁**：长文动笔前必须凑齐 5 件可追溯的具体动作/数字/失败/代价/结果，不够就停下追问或缩题；
- **双模式审校与保真自然化**：只读审校绝不未经授权改原稿；去 AI 味不改数字、条件、否定与技术字面量；
- **零上下文臃肿**：7 个常驻互斥直达 + 7 个显式按需工具（`disable-model-invocation: true` + 跨客户端防误触双保险）；
- **零外部依赖校验**：内置 Python 3 标准库格式校验器（`check_format.py`）与全包结构回归测试。

查看 4 组真实对比样板：[showcase/01-editorial-five-materials.md](showcase/01-editorial-five-materials.md) · [02-review-humanize-fidelity.md](showcase/02-review-humanize-fidelity.md) · [03-professional-rfc-decision.md](showcase/03-professional-rfc-decision.md) · [04-marketing-no-fabrication.md](showcase/04-marketing-no-fabrication.md)

## 30 秒安装（全客户端通用）

### 方式 1：跨平台自动安装脚本（推荐，本地全客户端通用）

macOS / Linux（默认软链，自动探测本机已装客户端）：

```bash
./scripts/install.sh
# 仅装核心 9 个工作与非虚构写作 Skill：
./scripts/install.sh --bundle core
# 指定客户端并顺手清理旧版遗留软链：
./scripts/install.sh --target claude,codex,cursor,antigravity --clean-legacy
```

Windows（PowerShell）：

```powershell
.\scripts\install.ps1
# 仅装核心包：
.\scripts\install.ps1 -Bundle core -Target codex,claude
```

### 方式 2：插件市场 / `npx skills`（拆出独立 GitHub 仓库后即开即用）

- **Claude Code**：`/plugin marketplace add <owner>/inkbench` 后安装 `inkbench`（全量 14 个）或 `inkbench-core`（核心 9 个）
- **Codex / Cursor / Copilot / Gemini CLI**：`npx skills@latest add <owner>/inkbench`

完整多客户端适配说明见 [docs/clients.md](docs/clients.md)。

### 首次上手：运行 `setup-inkbench`

安装完成后，在任意客户端里直接调用 `setup-inkbench`：最多回答 3 个问题（可导入 1~2 篇你的历史文章自动提炼文风特征、自动识别项目 `GLOSSARY.md`），生成跨客户端共享的 `.inkbench/preferences.md` 或 `~/.inkbench/preferences.md`。详见 [docs/preferences-guide.md](docs/preferences-guide.md)。

## Skill 全景（14 个）

### 一、共享底座与高频直达（Model-Invoked，7 个）

| Skill | 职责 |
| --- | --- |
| `writing-core` | 共享契约、五态断言、冲突优先级、偏好配置与全部共享参考文档 |
| `writing-professional` | PRD、技术方案、调研报告、周报/延期汇报、会议纪要、正式决策邮件、API、教程、操作手册、排障（内置 3 份按需体裁指南） |
| `writing-editorial` | 博客、阅读型公众号长文、科普、行业评论、经验分享、演讲与知识/叙事类口播、个人叙事 |
| `writing-product` | 按钮、表单、空状态、错误提示、确认弹窗、帮助文案、onboarding 与更新说明 |
| `writing-review` | **双模式**：只读五维审校（绝不越权改原稿）与保真自然化（去 AI 味、保真数字与作者声音） |
| `writing-communication` | 日常非正式邮件、私信、请假、催办、拒绝、道歉、邀请、感谢、祝福与冲突缓和 |
| `writing-marketing` | 小红书、转化型公众号传播稿、朋友圈、推广落地页、短视频推广口播、标题与单一 CTA（内置渠道打法） |

### 二、初始化、总路由与显式阶段工具（User-Invoked，7 个）

| Skill | 职责 |
| --- | --- |
| `setup-inkbench` | 首次初始化：交互式提炼作者文风、绑定术语表与默认交付模式 |
| `ask-inkbench` | 总路由索引：不确定用哪个 Skill 或跨多阶段/多渠道时调用，只给最短路径不代写正文 |
| `writing-brief` | 目标混杂或约束不清时建立内容契约，不写正文 |
| `writing-materials` | 零散笔记、会议纪要与经历盘点，输出五态断言材料账本 |
| `writing-structure` | 建立中心主张、MECE 重叠/遗漏自检、标题连读与渠道骨架，只出结构稿 |
| `writing-format` | 纯格式转换（Markdown、单文件 HTML、既有模板）或显式渠道适配，附零依赖 `check_format.py` |
| `writing-visual-brief` | 提取配图、封面、信息图、流程图或视频画面交接 brief，不生成或修改图片 |

## 推荐路径

```text
首次配置：setup-inkbench
短文案 / 日常沟通 / 界面文案：直接进 writing-communication / writing-marketing / writing-product
已有成稿审校 / 去 AI 味：直接进 writing-review
专业长文（材料杂、结构乱）：writing-materials → writing-structure → writing-professional → writing-review
非虚构长文 / 个人叙事：writing-materials → writing-structure → writing-editorial → writing-review
多渠道组合输出：writing-brief → writing-materials → 共享事实基线 → 各内容类型 Skill → writing-review → writing-format
只要格式转换 / 只要视觉需求：直接进 writing-format / writing-visual-brief
```

默认在聊天内直接交付，不污染当前工作目录；仅在多阶段长文、多渠道组合或用户显式要求时写入 `writing-artifacts/{topic-slug}/`（或偏好配置指定目录）。

## 本地校验与评测

```bash
# 1. 全包结构、分层、动态孤儿引用、断链、插件清单与评测集校验
python3 scripts/validate_skills.py

# 2. 格式校验器与安装脚本自动化边界单测
python3 scripts/test_scripts.py

# 3. 单独校验任意 Markdown 或单文件 HTML 产物
python3 skills/writing-format/scripts/check_format.py <file.md|file.html>
```

- 架构设计：[docs/architecture.md](docs/architecture.md)
- 评测集与盲评标准：[evals/RUBRIC.md](evals/RUBRIC.md)（共 31 条用例，覆盖总路由、直调、触发碰撞与对抗压力测试）
- 更新记录：[CHANGELOG.md](CHANGELOG.md)

## License

[MIT](LICENSE)
