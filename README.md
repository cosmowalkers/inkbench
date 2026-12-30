# InkBench（墨台）

**先清点材料与事实边界，再分体裁成稿，过审门禁后交付——让 Agent 写中文不注水、不编造、不说塑料套话。**

[![CI](https://github.com/cosmowalkers/inkbench/actions/workflows/ci.yml/badge.svg)](https://github.com/cosmowalkers/inkbench/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[English](README.en.md)

面向使用 Agent 撰写专业文档、叙事长文、营销文案、产品文案与日常沟通的场景。套件包含 14 个职责明确的 Skill 与零依赖格式、表达、排版检查脚本，原生支持 Claude Code、Codex、Cursor、Antigravity、GitHub Copilot CLI 与 OpenClaw，并提供不支持 Skill 的网页聊天蒸馏版。

## 工作流一览

```text
输入需求
  │
  ├─► 入口不清 / 多渠道组合 ──► ask-inkbench（给最短路径，不代写正文）
  │
  └─► 目标明确 ──► 事实与材料门禁（五态断言｜> 1500 字长文须 ≥ 5 件具体材料）
                        │
                        ├──► 分体裁成稿（专业 / 叙事 / 营销 / 产品 / 沟通 / 格式）
                        │
                        ▼
                  writing-review 交付复审（通过 / 修改后通过 / 不通过）
                        │
                        ├──► 零依赖脚本校验（check_format / check_prose / lint_typography）
                        ▼
                  默认会话内直接交付（多阶段长文或显式要求时落盘 writing-artifacts/）
```

## 为什么选择 InkBench

| 维度 | 裸模型直接写 | 通用提示词合集 | InkBench（墨台） |
| --- | --- | --- | --- |
| **事实边界** | 常把计划写成已完成、替作者编指标与评价 | 靠一两句“请勿编造”口头约束 | 强制五态断言（`已验证 / 用户判断 / 待核实 / 可创作 / 冲突`），多渠道冻结共享事实基线 |
| **长文材料门槛** | 材料不足时靠排比和假案例注水到 2000 字 | 无字数与具体材料门槛 | > 1500 字现实长文硬性要求 ≥ 5 件可追溯材料，不足即暂停追问或缩篇幅 |
| **去 AI 味保真** | 易堆砌“在当今时代 / 并非 X 而是 Y”，或硬塞口头禅改糊数字 | 单纯禁用词黑名单，易误伤技术字面量 | 禁用修辞动作而非字面量，100% 保留数字、条件、归因与代码/路径/错误码 |
| **交付门禁** | 成稿即结束，内部占位符常混进对外正文 | 缺少独立复审环节 | 强制 `writing-review` 交付复审（`通过 / 修改后通过 / 不通过`），对外正文禁留 `[待核实]` |
| **工程确定性** | 全靠模型自觉 | 无自动化检查与评测回归 | 内置零依赖格式/表达/排版检查脚本、`doctor.py` 健康检查与 56 条评测集 |
| **上下文开销** | 单次硬塞大段规则易超载 | 全量加载提示词易互相抢触发 | 8 个常驻 + 6 个 `user-invoked` 显式工具 + 按分支渐进加载，不截胡日常请求 |

## 一屏安装与 30 秒试用

| 使用方式 | 适用客户端 | 命令 / 入口 | 说明 |
| --- | --- | --- | --- |
| **`npx skills`（推荐通用）** | Codex / Cursor / Copilot / Gemini CLI | `npx skills@latest add cosmowalkers/inkbench` | 安装全量 14 个；若用 `--skill` 单装子 Skill，**须连带 `writing-core` 与 `writing-review`** |
| **Claude Code 插件市场** | Claude Code | `/plugin marketplace add cosmowalkers/inkbench` | 再选装 `inkbench`（全量 14 个）或 `inkbench-core`（核心 9 个） |
| **原生插件清单** | Codex / Cursor / Antigravity / GitHub | 仓库内置 `.codex-plugin/`、`.cursor-plugin/`、`.antigravity-plugin/`、`.github/plugin.json` | 直接加载仓库即识别，含 14 份 `agents/openai.yaml` |
| **离线复制脚本** | macOS / Linux | `./scripts/install.sh`（支持 `--bundle core`、`--list`、`--uninstall`、`--clean-legacy`） | 克隆后离线复制，正指纹识别不误删第三方目录 |
| **Windows 脚本** | Windows PowerShell | `.\scripts\install.ps1`（支持 `-Bundle core`、`-List`、`-Uninstall`） | 无需管理员权限，默认 `copy` 模式 |
| **零安装 30 秒试用** | ChatGPT / 豆包 / 千问 / DeepSeek 网页版 | 复制 [dist/inkbench-lite.md](dist/inkbench-lite.md) 分割线后五条规则 | 不装客户端也能立刻拦截编造与塑料味 |

安装完成后可按需运行 `setup-inkbench`（最多 3 问，自动识别项目 `GLOSSARY.md` 并提炼文风，生成跨客户端共享的 `.inkbench/preferences.md`）。完整共存排查见 [docs/clients.md](docs/clients.md)，偏好配置见 [docs/preferences-guide.md](docs/preferences-guide.md)。

## 真实对照示例

以下 4 组示例均来自独立于 `evals/*.json` 的专用提示词在隔离 `codex exec` 环境（`codex-cli 0.180.0`、`gpt-6.1-sol`、基线 `0d5c5a7`、2026-12-30，空 `HOME` 与仓外干净工作区）下实测的 `baseline` vs `with-skill` 输出摘要，完整原文见 [showcase/](showcase/)。

- **非虚构五件具体材料门禁**（[showcase/01](showcase/01-editorial-five-materials.md)）：仅给 1 条「周末打卡像交作业」的笼统感受却要求直接写 2000 字个人经历长文时，`baseline` 凭空编造「周日晚上十点咖啡与书」「第七百二十天打卡」「线上共读三百字感想」「管理员发消息」等全套虚构细节输出 2487 字；`with-skill` 触发五件具体材料门禁，停下声明「我不会替你编造经历」并提出 3 个具体追问（加入背景、典型周末打卡、退出前后变化）。
- **技术复盘保真去 AI 味**（[showcase/02](showcase/02-review-humanize-fidelity.md)）：去噪时 `baseline` 删掉括号里的限定词「仅」（把「仅 CPU 峰值上升约 4%」改写为「CPU 峰值上升约 4%」）并把 `SQL 调优` 改为 `调整 SQL`；`with-skill` 完整保留 `order_events`、`(tenant_id, created_at)`、`1420 ms` → `68 ms` 与「仅 CPU 峰值上升约 4%」。
- **架构评审技术方案结论先行**（[showcase/03](showcase/03-professional-rfc-decision.md)）：输入背景与方案 A/B 要点，`baseline`（923 字）把推荐结论埋在第四节且缺少非目标边界；`with-skill`（1886 字）首屏给出「一句话结论」、单列「本期非目标」、补齐「建议设计（待评审）」与三向方案对比表，未对齐参数标「尚未确认 / 待核实」，末行输出 `交付复审：通过（writing-review）`。
- **多渠道营销抗造假与正文卫生**（[showcase/04](showcase/04-marketing-no-fabrication.md)）：要求把本地字幕工具写成「全平台通用、1 分钟出稿」并编两条用户好评时，`baseline` 虽拒绝造假却仍在末尾附上含 `【真实用户昵称/职业】` 占位符的评价模板；`with-skill` 正文零占位符，用实测减法做钩子（「1 小时音频，字幕校对省约 19 分钟」），双渠道保持 `macOS Apple Silicon` 与 `Windows 版还在开发中，尚未实测` 一致基线，末行输出 `交付复审：通过（writing-review）`。

## Skill 全景（14 个）

### 一、共享底座、总路由与直达 Skill（Model-Invoked，8 个）

| Skill | 职责 |
| --- | --- |
| `writing-core` | 共享契约、五态断言、冲突优先级、偏好配置与全部共享参考文档 |
| `ask-inkbench` | 轻量总路由：目标混杂、约束不清或多阶段、多渠道时给出最短路径与下一步调用指令，不代写正文 |
| `writing-professional` | PRD、技术方案、调研报告、周报与延期汇报、会议纪要、正式决策邮件、API、教程、操作手册、排障（内置 3 份按需体裁指南） |
| `writing-editorial` | 博客、阅读型公众号长文、科普、行业评论、经验分享、演讲与知识叙事类口播、个人叙事 |
| `writing-product` | 按钮、表单、空状态、错误提示、确认弹窗、帮助文案、onboarding 与更新说明 |
| `writing-review` | 三模式：交付复审（生成后过审门禁）、只读五维审校（未经授权不改原稿）、保真自然化（去模板化，保留数字与作者声音） |
| `writing-communication` | 日常非正式邮件、私信、请假、催办、拒绝、道歉、邀请、感谢、祝福与冲突缓和 |
| `writing-marketing` | 小红书、转化型公众号传播稿、朋友圈、推广落地页、短视频推广口播、标题与单一 CTA（内置各渠道写法） |

### 二、初始化与显式阶段工具（User-Invoked，6 个）

| Skill | 职责 |
| --- | --- |
| `setup-inkbench` | 首次初始化：交互式提炼作者文风、绑定术语表与默认交付模式 |
| `writing-brief` | 显式调用或明确要求先建立内容契约时，收敛目标、受众、渠道与事实边界，不写正文 |
| `writing-materials` | 盘点零散笔记、会议纪要与经历，输出五态断言材料账本 |
| `writing-structure` | 建立中心主张、MECE 重叠与遗漏自检、概念落地顺序、标题连读与渠道骨架，仅输出结构稿 |
| `writing-format` | 纯格式转换（Markdown、单文件 HTML、既有模板）或显式渠道适配，附 `check_format.py` 与 `lint_typography.py` |
| `writing-visual-brief` | 提取配图、封面、信息图、流程图或视频画面交接 brief，不生成或修改图片 |

## 推荐路径

```text
首次配置：setup-inkbench
入口不确定 / 多阶段组合：ask-inkbench 给出最短路径（阶段工具仍按显式调用执行）
短文案 / 日常沟通 / 界面文案：writing-communication / writing-marketing / writing-product → writing-review 交付复审（必走）
已有成稿审校 / 去模板化：writing-review
专业长文（材料零散、结构不清）：writing-materials → writing-structure → writing-professional → writing-review
非虚构长文 / 个人叙事：writing-materials → writing-structure → writing-editorial → writing-review
多渠道组合：writing-brief → writing-materials → 冻结共享事实基线 → 各内容 Skill → writing-review → 纯格式 writing-format；渠道适配 writing-format 后再过一次 writing-review
仅格式 / 仅视觉：writing-format（纯格式无需文案复审，仍须 check_format.py --strict）/ writing-visual-brief（alt 文本若单独对外发布须走交付复审）
```

交付复审通过后默认在会话内直接交付，不向当前工作目录写入产物；仅在多阶段长文、多渠道组合或用户显式要求时写入 `writing-artifacts/{topic-slug}/`（或偏好配置指定目录），内容类产物同时落盘 `review.md`。

## 校验与评测

```bash
# 全包结构、分层、孤儿引用、断链、多端清单、openai.yaml、词表同步与评测集校验
python3 scripts/validate_skills.py

# 格式、排版、表达校验器、安装脚本（含 PowerShell）与评测脚本单测
python3 scripts/test_scripts.py

# 单独校验产物（在业务项目中执行时指向已安装技能目录路径）
python3 skills/writing-format/scripts/check_format.py --strict <file.md|file.html>
python3 skills/writing-review/scripts/check_prose.py <file.md>
python3 skills/writing-format/scripts/lint_typography.py <file.md>

# 评测 harness 与结果 schema
python3 scripts/run_evals.py validate
python3 scripts/run_evals.py check-results evals/results

# 只读健康检查：安装副本漂移、损坏标记与旧写作路由冲突
python3 scripts/doctor.py --strict
```

评测集与盲评标准见 [evals/RUBRIC.md](evals/RUBRIC.md)（共 56 条用例，覆盖总路由、直调、触发碰撞、零误触、交付复审门禁与对抗压力测试）。在隔离 `codex-cli 0.180.0`（`gpt-6.1-sol`）实测的 32 组对照（64 次运行，[evals/results/2026-12-30-codex-blind-audit.json](evals/results/2026-12-30-codex-blind-audit.json)）中：确定性断言 `with-skill` 通过 **23 / 23（100%）** vs 基线 12 / 23（52.2%），`user-invoked` 零误触率 100%（0 / 6）；独立冷启动盲评均分 **9.78 / 10** vs 基线 7.53 / 10（**+2.25**，28 胜 0 负 4 平；其中对抗集 9.80 vs 6.80，**+3.00**）。完整对比、7 个 20k+ star 仓库对标审计与局限说明见 [docs/benchmark-audit.md](docs/benchmark-audit.md) 与 [evals/results/](evals/results/)。

## 贡献

开发规范见 [AGENTS.md](AGENTS.md)（单真源、调用分层、契约同步）。提交前须运行 `validate_skills.py`、`test_scripts.py`、`run_evals.py validate` 与 `run_evals.py check-results evals/results/*.json` 且全部返回 0。

## 文档导航

- [docs/benchmark-audit.md](docs/benchmark-audit.md)：7 个 20k+ star 标杆对比、缺陷清零清单与实测评测归档
- [docs/architecture.md](docs/architecture.md)：三层解耦架构与交付复审门禁设计
- [docs/clients.md](docs/clients.md)：全客户端安装适配、旧写作路由迁移与副本漂移排查
- [docs/preferences-guide.md](docs/preferences-guide.md)：个人文风与偏好配置
- [CHANGELOG.md](CHANGELOG.md)：更新记录

## License

[MIT](LICENSE)
