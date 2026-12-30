# 全客户端安装与适配指南

InkBench 采用开放 `SKILL.md` 目录标准 + 原生多客户端插件清单 + 零依赖安装脚本，一份仓库同时适配主流编码与写作 Agent。

## 客户端支持矩阵

| 客户端 | 推荐安装方式 | 目录位置 | 原生清单与备注 |
| --- | --- | --- | --- |
| **Claude Code** | `/plugin marketplace add cosmowalkers/inkbench` 或 `./scripts/install.sh --target claude` | `~/.claude/skills/` | 读取 `.claude-plugin/marketplace.json`（全量 `inkbench` 14 个 / 精简 `inkbench-core` 9 个），原生支持 `disable-model-invocation: true` |
| **Codex** | `npx skills@latest add cosmowalkers/inkbench` 或 `./scripts/install.sh --target codex` | `~/.codex/skills/` | 读取 `.codex-plugin/plugin.json` 与 `skills/*/agents/openai.yaml`（6 个显式工具已设 `policy.allow_implicit_invocation: false`） |
| **Cursor** | `npx skills@latest add cosmowalkers/inkbench` 或 `./scripts/install.sh --target cursor` | `~/.cursor/skills/` | 读取 `.cursor-plugin/plugin.json` 与 `SKILL.md`；建议首次安装后运行 `setup-inkbench` |
| **Antigravity / Gemini CLI** | `./scripts/install.sh --target antigravity`（或加载仓库清单） | `~/.gemini/config/skills/` | 读取 `.antigravity-plugin/plugin.json`；兼容 `writing-core` 与全部脚本校验 |
| **GitHub Copilot CLI / VS Code** | 读取 `.github/plugin.json` 或 `npx skills@latest add cosmowalkers/inkbench` | `~/.agents/skills/` | 同一套 `skills/` 真源 |
| **OpenClaw / 通用 Agent** | `./scripts/install.sh --target openclaw`（或 `--target agents`） | `~/.openclaw/skills/` 或 `~/.agents/skills/` | 按需加载单个 Skill 时需同时保留 `writing-core` 与 `writing-review` |

### `npx skills add` 单装子 Skill 注意事项

运行 `npx skills@latest add cosmowalkers/inkbench` 默认会安装全量 14 个 Skill，可直接开箱使用。

如果使用 `--skill` 只挑选部分 Skill 安装，**必须同时连带 `writing-core` 与 `writing-review`**（例如：`npx skills@latest add cosmowalkers/inkbench --skill writing-core --skill writing-professional --skill writing-review`）。原因是所有内容与阶段 Skill 都会引用 `../writing-core/` 中的共享契约与参考文档，且成稿交付必须走 `writing-review` 交付复审门禁；缺少这两个依赖会导致引用路径断链或门禁缺失。

### 英文界面客户端使用说明

InkBench 的 `SKILL.md` 与参考规则正文均以中文编写，目的是保证中文反模板表达、盘古之白、全角标点与五态断言语义在提示词层面不因翻译而失真。所有英文界面客户端（Claude Code、Codex、Cursor、Antigravity、GitHub Copilot CLI）均可直接加载本套件，原生插件清单（`.codex-plugin/plugin.json`、`.cursor-plugin/plugin.json`、`.antigravity-plugin/plugin.json`、`.github/plugin.json`）已提供英文元数据与入口说明。

## 常用安装与卸载命令

### 1. macOS / Linux（默认复制安装，自动探测客户端）

```bash
# 查看全量（14 个）与核心（9 个）Skill 清单
./scripts/install.sh --list

# 自动探测本机已装客户端，安装全部 14 个 Skill
./scripts/install.sh

# 只装核心 9 个 Skill（工作文档 + 非虚构长文 + 产品文案 + 审校）
./scripts/install.sh --bundle core

# 指定客户端并清理已下线的 ask-cool-writing / pyramid-doc 旧软链
./scripts/install.sh --target claude,codex,cursor --clean-legacy

# 预演检查（不改动任何文件）
./scripts/install.sh --dry-run

# 安全卸载（仅移除带 InkBench 正指纹的副本与安装标记，保留第三方同名目录）
./scripts/install.sh --uninstall --target claude,codex
```

说明：`install.sh` 与 `install.ps1` 默认均为 `copy`（克隆仓库后离线复制到客户端，无需符号链接权限）；如需软链可显式 `--mode symlink`（拉代码即生效，属高级选项）。插件市场与 `npx skills` 则为联网下载、无需克隆。若使用 cc-switch 等快照托管方式，请以 `scripts/doctor.py` 核对实际运行副本是否与仓库一致。

### 2. Windows（PowerShell）

```powershell
# 查看 Skill 清单
.\scripts\install.ps1 -List

# 默认复制模式（无需管理员权限），安装全量 14 个 Skill
.\scripts\install.ps1

# 仅装核心 9 个 Skill 到 Codex 与 Claude Code
.\scripts\install.ps1 -Bundle core -Target codex,claude -CleanLegacy

# 安全卸载（可配合 -DryRun 预演）
.\scripts\install.ps1 -Uninstall -Target codex,claude
```

### 3. 首次初始化

任意客户端安装完成后，直接触发：

```text
setup-inkbench
```

按提示回答最多 3 个问题（作用域、默认场景、可选历史样本与禁用词），即可生成跨客户端共享的 `.inkbench/preferences.md` 或 `~/.inkbench/preferences.md`。

## 与已有写作规则 / 旧 Skill 共存排查

若安装 InkBench 后发现自然提问没有自动触发 `writing-*`，优先检查两处：

1. **全局 `AGENTS.md` / `CLAUDE.md` 优先级更高**：若你在 `~/.dsh/AGENTS.md`、`~/.codex/AGENTS.md`、`~/.claude/CLAUDE.md`、`~/.agents/AGENTS.md` 或仓库 `AGENTS.md` / `CLAUDE.md` 中写了“通知→某旧 Skill / 博客→某旧 Skill / 润色→某旧 Skill”类强制分支，Agent 会优先服从全局规则而跳过 InkBench。将对应写作分支切换为 InkBench（或交由模型自主路由）即可恢复自然触发。
2. **清理废弃旧软链**：若此前安装过 `pyramid-doc` 或 `ask-cool-writing`，运行 `./scripts/install.sh --clean-legacy`（Windows 用 `.\scripts\install.ps1 -CleanLegacy`）移除悬空旧软链。

### 旧写作路由迁移映射（由用户显式决定是否修改）

| 旧写作 Skill | 典型触发场景 | 建议的 InkBench 分支 |
| --- | --- | --- |
| `shuorenhua` | 通知 / 周报 / 更新说明 / 沟通消息 | `writing-professional`（正式汇报与决策邮件）或 `writing-communication`（非正式消息） |
| `tech-doc-style-chinese` | 技术文档 / PRD / API / 操作手册 / 产品与界面文案 | `writing-professional` / `writing-product` |
| `human-writing` | 博客 / 公众号长文 / 科普 / 经验分享 / 口播 | `writing-editorial`（多渠道推广走 `writing-marketing`） |
| `humanizer-zh` | 成稿审校 / 去 AI 味 / 去模板化 | `writing-review`（交付复审 / 只读审校 / 保真自然化） |
| `pyramid-doc` | 大纲 / 结构不清 | `writing-structure` |
| `ask-cool-writing` | 不确定从哪开始 / 多阶段 / 多渠道 | `ask-inkbench`（轻量总路由） |

`setup-inkbench` 与只读脚本 `python3 scripts/doctor.py` 都会检查上述全局文件并提示冲突，但**不会自动修改**；需由用户显式授权后替换。

### 安装副本漂移与同步

若客户端目录由 `cc-switch` 等工具以复制快照方式管理（例如 `~/.claude/skills/writing-*` 指向 `~/.cc-switch/skills/writing-*`），仓库更新不会自动同步到运行副本。运行：

```bash
python3 scripts/doctor.py
python3 scripts/doctor.py --strict   # 有缺失、漂移、损坏标记或旧路由冲突时返回非 0
```

`doctor.py` 除核对文件树哈希外，还会只读检查 `.inkbench-install.json` 是否损坏、记录的 `mode`（`copy` 或 `symlink`）是否与磁盘实际形态发生漂移，以及是否存在悬空旧软链。按 `doctor` 报告重新运行 `./scripts/install.sh` 或刷新快照即可恢复一致。注意：`install.sh` 与 `install.ps1` 仅替换或卸载可确认自有指纹（`metadata.package: inkbench`）或指向本仓库的副本；遇到非 InkBench 同名目录或软链时，安装会先备份为 `*.bak.<timestamp>`，卸载会直接保留。

### Codex 原生调用与不能装 Skill 的客户端

- 仓库提供 `.codex-plugin/plugin.json` 与 14 份 `skills/*/agents/openai.yaml`（含完整 `display_name`、`short_description`、`default_prompt`；6 个 `user-invoked` Skill 在 `policy:` 下设置 `allow_implicit_invocation: false`），供 Codex 原生识别与调用。
- ChatGPT / 豆包 / 千问 / DeepSeek 网页版等不支持 `SKILL.md` 的客户端，粘贴 `dist/inkbench-lite.md` 分割线后的五条核心规则即可。
