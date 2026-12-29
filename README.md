# InkBench（墨台）

[English](README.en.md)

**反 AI 塑料味的事实驱动中文写作系统。**  
面向 Claude Code、Codex、Cursor、Antigravity、GitHub Copilot CLI、OpenClaw 等所有支持 `SKILL.md` 的 Agent 客户端：先锁事实边界、具体材料与中心主张，再成稿、交付复审、保真审校与格式校验。

## 为什么做 InkBench

直接让通用大模型写中文，通常会遇到四类顽疾：材料不够就编例子凑字数、把计划写成已完成、方案背景铺半篇才亮结论、“去 AI 味”变成硬塞口头禅把数字改糊。

InkBench 用工程化的 Skill 纪律替代玄学提示词：

- **五态断言护栏**：强制区分 `已验证`、`用户判断`、`待核实`、`可创作` 与 `冲突`，不编造数据、排名、好评或对方心理；
- **非虚构五件具体材料门禁**：长篇现实长文（目标超过 1500 字）动笔前必须凑齐 5 件可追溯的具体材料（叙事类：动作/数字/失败/代价/结果；议论科普类：数据/研究/案例/对比基线），不够就停下追问或缩题；
- **交付前强制复审门禁 + 三模式审校**：专业/编辑/营销/产品/沟通生成或渠道适配改写后，交付、发布或声称“过审”前必须经 `writing-review` 交付复审（通过/修改后通过/不通过），未复审不得标注可直接发布；只读审校绝不未经授权改原稿，去 AI 味不改数字、条件、否定与技术字面量；
- **零上下文臃肿**：8 个 `model-invoked`（共享底座、轻量总路由与 6 个互斥高频直达）+ 6 个 `user-invoked` 显式阶段工具（`disable-model-invocation: true` + 跨客户端防误触双保险）；
- **零外部依赖校验**：内置 Python 3 标准库格式校验器（`check_format.py`）与全包结构回归测试。

查看 4 组示意对照样板（手写示意，非真实运行记录）：[showcase/01-editorial-five-materials.md](showcase/01-editorial-five-materials.md) · [02-review-humanize-fidelity.md](showcase/02-review-humanize-fidelity.md) · [03-professional-rfc-decision.md](showcase/03-professional-rfc-decision.md) · [04-marketing-no-fabrication.md](showcase/04-marketing-no-fabrication.md)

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

### 方式 2：插件市场 / `npx skills`

- **Claude Code**：`/plugin marketplace add cosmowalkers/inkbench` 后安装 `inkbench`（全量 14 个）或 `inkbench-core`（核心 9 个）
- **Codex / Cursor / Copilot / Gemini CLI**：`npx skills@latest add cosmowalkers/inkbench`

完整多客户端适配说明见 [docs/clients.md](docs/clients.md)。

### 首次上手：运行 `setup-inkbench`

安装完成后，在任意客户端里直接调用 `setup-inkbench`：最多回答 3 个问题（可导入 1~2 篇你的历史文章自动提炼文风特征、自动识别项目 `GLOSSARY.md`），生成跨客户端共享的 `.inkbench/preferences.md` 或 `~/.inkbench/preferences.md`。详见 [docs/preferences-guide.md](docs/preferences-guide.md)。

## Skill 全景（14 个）

### 一、共享底座、总路由与高频直达（Model-Invoked，8 个）

| Skill | 职责 |
| --- | --- |
| `writing-core` | 共享契约、五态断言、冲突优先级、偏好配置与全部共享参考文档 |
| `ask-inkbench` | 轻量总路由：目标混杂、约束不清或多阶段/多渠道时给出最短路径与下一步调用指令，不代写正文 |
| `writing-professional` | PRD、技术方案、调研报告、周报/延期汇报、会议纪要、正式决策邮件、API、教程、操作手册、排障（内置 3 份按需体裁指南） |
| `writing-editorial` | 博客、阅读型公众号长文、科普、行业评论、经验分享、演讲与知识/叙事类口播、个人叙事 |
| `writing-product` | 按钮、表单、空状态、错误提示、确认弹窗、帮助文案、onboarding 与更新说明 |
| `writing-review` | **三模式**：交付复审（生成后过审门禁）、只读五维审校（绝不越权改原稿）与保真自然化（去 AI 味、保真数字与作者声音） |
| `writing-communication` | 日常非正式邮件、私信、请假、催办、拒绝、道歉、邀请、感谢、祝福与冲突缓和 |
| `writing-marketing` | 小红书、转化型公众号传播稿、朋友圈、推广落地页、短视频推广口播、标题与单一 CTA（内置渠道打法） |

### 二、初始化与显式阶段工具（User-Invoked，6 个）

| Skill | 职责 |
| --- | --- |
| `setup-inkbench` | 首次初始化：交互式提炼作者文风、绑定术语表与默认交付模式 |
| `writing-brief` | 用户显式调用或明确要求先建立内容契约时，收敛目标/受众/渠道/事实边界，不写正文 |
| `writing-materials` | 零散笔记、会议纪要与经历盘点，输出五态断言材料账本 |
| `writing-structure` | 建立中心主张、MECE 重叠/遗漏自检、标题连读与渠道骨架，只出结构稿 |
| `writing-format` | 纯格式转换（Markdown、单文件 HTML、既有模板）或显式渠道适配，附零依赖 `check_format.py` |
| `writing-visual-brief` | 提取配图、封面、信息图、流程图或视频画面交接 brief，不生成或修改图片 |

## 推荐路径

```text
首次配置：setup-inkbench
入口不确定 / 多阶段组合：先调用 ask-inkbench 给出最短路径（阶段工具仍按显式调用执行）
短文案 / 日常沟通 / 界面文案：writing-communication / writing-marketing / writing-product → writing-review 交付复审（必走）
已有成稿审校 / 去 AI 味：直接进 writing-review
专业长文（材料杂、结构乱）：writing-materials → writing-structure → writing-professional → writing-review
非虚构长文 / 个人叙事：writing-materials → writing-structure → writing-editorial → writing-review
多渠道组合输出：writing-brief → writing-materials → 共享事实基线 → 各内容类型 Skill → writing-review → 纯格式 writing-format（不改内容）；若走渠道适配 writing-format → 再次 writing-review 交付复审
只要格式转换 / 只要视觉需求：纯格式转换直接进 writing-format（不改内容，无需文案复审；仍须通过 check_format.py --strict；渠道适配模式仍需 writing-review）；视觉交接直接进 writing-visual-brief（不生成文案；alt 文本若单独对外发布须走交付复审）
```

交付复审通过后默认在聊天内直接交付，不污染当前工作目录；仅在多阶段长文、多渠道组合或用户显式要求时写入 `writing-artifacts/{topic-slug}/`（或偏好配置指定目录），内容类产物需同时落盘 `review.md`。

## 本地校验与评测

```bash
# 1. 全包结构、分层、动态孤儿引用、断链、插件清单与评测集校验
python3 scripts/validate_skills.py

# 2. 格式校验器与安装脚本自动化边界单测
python3 scripts/test_scripts.py

# 3. 单独校验任意 Markdown 或单文件 HTML 产物
python3 skills/writing-format/scripts/check_format.py --strict <file.md|file.html>

# 3b. 中文成稿塑料味形状校验（ERROR 须修，WARNING 人工判断）
python3 skills/writing-review/scripts/check_prose.py <file.md>

# 3c. 中文排版校验（盘古之白/标点/错词/数字单位；--fix --diff 预览修复）
python3 skills/writing-format/scripts/lint_typography.py <file.md>

# 4. 评测 harness：校验评测集、运行并归档结果、检查结果 schema
python3 scripts/run_evals.py validate
python3 scripts/run_evals.py check-results evals/results

# 5. 只读健康检查：安装副本漂移与全局旧写作路由冲突（有问题时 --strict 返回非 0）
python3 scripts/doctor.py --strict
```

- 架构设计：[docs/architecture.md](docs/architecture.md)
- 评测集与盲评标准：[evals/RUBRIC.md](evals/RUBRIC.md)（共 45 条用例，覆盖总路由、直调、触发碰撞、零误触、交付复审门禁与对抗压力测试）；初始盲评记录见 [evals/results/2026-12-29-blind-audit.json](evals/results/2026-12-29-blind-audit.json)
- 更新记录：[CHANGELOG.md](CHANGELOG.md)

## 不能装 Skill 的聊天窗口

ChatGPT / 豆包 / 千问 / DeepSeek 网页版等不支持 `SKILL.md` 的客户端，可直接粘贴 [dist/inkbench-lite.md](dist/inkbench-lite.md) 分割线后的五条核心规则（材料门禁 / 事实保真 / 结论先行 / 去塑料味 / 交付前自审）。Codex 原生调用见各 Skill 的 `agents/openai.yaml`。

## License

[MIT](LICENSE)
