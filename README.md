# InkBench（墨台）

**面向 Agent 的中文写作 Skill 套件：先核事实，再成稿，交付前过复审。**

[![CI](https://github.com/cosmowalkers/inkbench/actions/workflows/ci.yml/badge.svg)](https://github.com/cosmowalkers/inkbench/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[English](README.en.md)

适合用 Agent 写专业文档、叙事长文、营销文案、产品文案和日常沟通的人。套件含 14 个分工 Skill 与零依赖的格式/表达/排版检查脚本，兼容所有读 `SKILL.md` 的客户端（Claude Code、Codex、Cursor、Antigravity、GitHub Copilot CLI、OpenClaw 等）。

## 一个例子

去 AI 味，但不改糊事实（取自 [showcase/02](showcase/02-review-humanize-fidelity.md)）：

- 改前：「首先，我们需要认识到，这次事故并非单纯的代码缺陷，而是监控体系缺失的集中体现。经过团队不懈努力，我们在 14 分钟内完成了回滚，影响了约 3.2% 的华东区请求。归根结底，这再次印证了可观测性的重要价值。」
- 改后：「这次事故的根因是监控缺失，代码缺陷是诱因。故障发生后，团队在 14 分钟内完成回滚，影响了约 3.2% 的华东区请求。后续需要先补齐核心链路的监控告警。」

去掉空话，保留数字、限定和归因。更多对照见 [showcase/](showcase/)（手写示意，非真实运行记录）。

## 为什么选 InkBench

常见的中文写作 Skill 各管一段：`human-writing` 写叙事与表达长文，`tech-doc-style-chinese` 管技术文档与产品文案，`humanizer-zh` 做中文改稿，`shuorenhua` 改稿兼起草，`stop-slop` 是英文反 AI 模式。

InkBench 把这些环节连成一套，并在两处加了硬性检查。一是事实：每条重要断言要标状态（`已验证 / 用户判断 / 待核实 / 可创作 / 冲突`），多渠道共用一份事实基线，超过 1500 字的现实长文动笔前要凑齐 5 件可追溯材料，不够就停下追问或缩题。二是交付：内容成稿后须经 `writing-review` 复审，给出 `通过 / 修改后通过 / 不通过`，修改后通过要复检，不通过不能标「可发布」（纯格式转换、非文案阶段工具和自身审校输出不强制复审；用户显式跳过时须标注未复审，同样不能标「可发布」）。

表达和排版另有零依赖脚本检查，配自动化回归测试与评测脚本；默认在聊天里交付，不往工作目录堆文件。

按各仓库公开规则与脚本整理的横向对比：

| 维度 | InkBench | human-writing | tech-doc-style-chinese | humanizer-zh | shuorenhua | stop-slop |
| --- | --- | --- | --- | --- | --- | --- |
| 覆盖体裁 | 专业/叙事/营销/产品/沟通 + 审校 + 阶段工具 | 叙事/表达长文（含虚构） | 技术文档 + 产品/界面文案 | 中文改稿/去 AI 味 | 改稿 + 要点/diff 起草 | 英文通用 prose |
| 事实状态机 | 五态断言 + 共享基线 + 冲突双阶梯 | 材料门槛 | 事实保真规则 | 保真规则 | 保真规则 | 无 |
| 独立交付复审门禁 | 有（三态结论 + 复检） | 无 | 无 | 无 | 无 | 自评打分（非独立复审） |
| 确定性校验脚本 | 结构 + 表达 + 排版 | prose 检查 | 文案/排版/换行 | 结构保护检查 | 无 | 无 |
| 测试与评测 | 单测 + 45 用例评测 harness + 盲评 | 无 | 脚本单测 | 18 例编辑夹具 | 无 | 无 |
| 多客户端分发 | 8+6 分层 + lite + `openai.yaml` | lite + `openai.yaml` | `openai.yaml` + 多端安装指南 | 无 | 无 | 无 |

## 快速开始

### 1. 安装

插件市场 / `npx skills`（联网下载，无需克隆仓库）：

- **Claude Code**：`/plugin marketplace add cosmowalkers/inkbench`，再安装 `inkbench`（全量 14 个）或 `inkbench-core`（核心 9 个）。
- **Codex / Cursor / Copilot / Gemini CLI**：`npx skills@latest add cosmowalkers/inkbench`。

本地脚本（先克隆仓库，在根目录运行；离线复制到本机已装客户端，自动探测）：

macOS / Linux：

```bash
./scripts/install.sh                              # 全量 14 个
./scripts/install.sh --bundle core                # 核心 9 个（工作文档 + 非虚构 + 产品文案 + 审校）
./scripts/install.sh --target claude,codex --clean-legacy   # 指定客户端并清理旧版软链
```

Windows（PowerShell）：

```powershell
.\scripts\install.ps1
.\scripts\install.ps1 -Bundle core -Target codex,claude
```

完整客户端适配与共存排查见 [docs/clients.md](docs/clients.md)。

### 2. 初始化偏好（可选）

在任意客户端调用 `setup-inkbench`：最多回答 3 个问题（可导入 1~2 篇历史文章自动提炼文风、自动识别项目 `GLOSSARY.md`），生成跨客户端共享的 `.inkbench/preferences.md` 或 `~/.inkbench/preferences.md`。不配置也能直接用。详见 [docs/preferences-guide.md](docs/preferences-guide.md)。

### 3. 开始写作

目标明确时直接描述需求，自动直达对应内容 Skill；入口不确定、目标混杂或需多阶段/多渠道组合时，先调用 `ask-inkbench` 给出最短路径。成稿后由 `writing-review` 交付复审把关。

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
| `writing-marketing` | 小红书、转化型公众号传播稿、朋友圈、推广落地页、短视频推广口播、标题与单一 CTA（内置各渠道写法） |

### 二、初始化与显式阶段工具（User-Invoked，6 个）

| Skill | 职责 |
| --- | --- |
| `setup-inkbench` | 首次初始化：交互式提炼作者文风、绑定术语表与默认交付模式 |
| `writing-brief` | 显式调用或明确要求先建立内容契约时，收敛目标/受众/渠道/事实边界，不写正文 |
| `writing-materials` | 零散笔记、会议纪要与经历盘点，输出五态断言材料账本 |
| `writing-structure` | 建立中心主张、MECE 重叠/遗漏自检、概念落地顺序、标题连读与渠道骨架，只出结构稿 |
| `writing-format` | 纯格式转换（Markdown、单文件 HTML、既有模板）或显式渠道适配，附 `check_format.py` 与 `lint_typography.py` |
| `writing-visual-brief` | 提取配图、封面、信息图、流程图或视频画面交接 brief，不生成或修改图片 |

## 推荐路径

```text
首次配置：setup-inkbench
入口不确定 / 多阶段组合：ask-inkbench 给出最短路径（阶段工具仍按显式调用执行）
短文案 / 日常沟通 / 界面文案：writing-communication / writing-marketing / writing-product → writing-review 交付复审（必走）
已有成稿审校 / 去 AI 味：writing-review
专业长文（材料杂、结构乱）：writing-materials → writing-structure → writing-professional → writing-review
非虚构长文 / 个人叙事：writing-materials → writing-structure → writing-editorial → writing-review
多渠道组合：writing-brief → writing-materials → 冻结共享事实基线 → 各内容 Skill → writing-review → 纯格式 writing-format；渠道适配 writing-format 后再过一次 writing-review
只要格式 / 只要视觉：writing-format（纯格式无需文案复审，仍须 check_format.py --strict）/ writing-visual-brief（alt 文本若单独对外发布须走交付复审）
```

交付复审通过后默认在聊天里直接交付，不往当前工作目录堆文件；仅在多阶段长文、多渠道组合或用户显式要求时写入 `writing-artifacts/{topic-slug}/`（或偏好配置指定目录），内容类产物同时落盘 `review.md`。

## 校验与评测

```bash
# 全包结构、分层、孤儿引用、断链、插件清单与评测集校验
python3 scripts/validate_skills.py

# 格式/排版/prose 校验器与安装脚本边界单测
python3 scripts/test_scripts.py

# 单独校验产物
python3 skills/writing-format/scripts/check_format.py --strict <file.md|file.html>
python3 skills/writing-review/scripts/check_prose.py <file.md>
python3 skills/writing-format/scripts/lint_typography.py <file.md>

# 评测 harness 与结果 schema
python3 scripts/run_evals.py validate
python3 scripts/run_evals.py check-results evals/results

# 只读健康检查：安装副本漂移与旧写作路由冲突（有问题时 --strict 返回非 0）
python3 scripts/doctor.py --strict
```

评测集与盲评标准见 [evals/RUBRIC.md](evals/RUBRIC.md)（共 45 条用例，覆盖总路由、直调、触发碰撞、零误触、交付复审门禁与对抗压力测试）。另有自定义场景的初步双盲对照（9 组，单模型单次运行，满分 10 分）：with-skill 均分 9.06、基线 7.67，见 [evals/results/2026-12-29-blind-audit.json](evals/results/2026-12-29-blind-audit.json)；仅作初步观察记录，不等同于 45 条评测集的正式验收。

## 不能装 Skill 的聊天窗口

ChatGPT / 豆包 / 千问 / DeepSeek 网页版等不支持 `SKILL.md` 的客户端，直接粘贴 [dist/inkbench-lite.md](dist/inkbench-lite.md) 分割线后的五条核心规则（材料门禁 / 事实保真 / 结论先行 / 去塑料味 / 交付前自审）。Codex 原生调用见各 Skill 的 `agents/openai.yaml`。

## 贡献

开发规范见 [AGENTS.md](AGENTS.md)（单真源、调用分层、契约同步）。提交前必跑且全部返回 0：

```bash
python3 scripts/validate_skills.py
python3 scripts/test_scripts.py
python3 scripts/run_evals.py validate
python3 scripts/run_evals.py check-results evals/results
```

## 文档导航

- [docs/architecture.md](docs/architecture.md)：三层解耦架构与交付复审门禁设计
- [docs/clients.md](docs/clients.md)：全客户端安装适配、旧写作路由迁移与副本漂移排查
- [docs/preferences-guide.md](docs/preferences-guide.md)：个人文风与偏好配置
- [CHANGELOG.md](CHANGELOG.md)：更新记录

## License

[MIT](LICENSE)
