# 全客户端安装与适配指南

InkBench 采用开放 `SKILL.md` 目录标准 + 多客户端插件清单 + 零依赖安装脚本，一份仓库同时适配主流编码与写作 Agent。

## 客户端支持矩阵

| 客户端 | 推荐安装方式 | 目录位置 | 备注 |
| --- | --- | --- | --- |
| **Claude Code** | `/plugin marketplace add cosmowalkers/inkbench` 或 `./scripts/install.sh --target claude` | `~/.claude/skills/` | 原生支持 `.claude-plugin/` 与 `disable-model-invocation: true` |
| **Codex** | `npx skills@latest add cosmowalkers/inkbench` 或 `./scripts/install.sh --target codex` | `~/.codex/skills/` | 完整支持 `SKILL.md` 与 `AGENTS.md` |
| **Cursor** | `npx skills@latest add cosmowalkers/inkbench` 或 `./scripts/install.sh --target cursor` | `~/.cursor/skills/` | 自动发现 `SKILL.md`；建议同时运行 `setup-inkbench` |
| **Antigravity / Gemini CLI** | `./scripts/install.sh --target antigravity` | `~/.gemini/config/skills/` | 兼容 `writing-core` 与全部脚本校验 |
| **GitHub Copilot CLI / VS Code** | 读取 `.github/plugin.json` 或 `npx skills@latest add cosmowalkers/inkbench` | `~/.agents/skills/` | 同一套 `skills/` 真源 |
| **OpenClaw / 通用 Agent** | `./scripts/install.sh --target openclaw`（或 `--target agents`） | `~/.openclaw/skills/` 或 `~/.agents/skills/` | 支持按需加载单个 Skill（需同带 `writing-core`） |

## 常用安装命令

### 1. macOS / Linux（默认复制安装，自动探测客户端）

```bash
# 自动探测本机已装客户端，安装全部 14 个 Skill
./scripts/install.sh

# 只装核心 9 个 Skill（工作文档 + 非虚构长文 + 产品文案 + 审校）
./scripts/install.sh --bundle core

# 指定客户端并清理已下线的 ask-cool-writing / pyramid-doc 旧软链
./scripts/install.sh --target claude,codex,cursor --clean-legacy

# 预演检查（不改动任何文件）
./scripts/install.sh --dry-run
```

说明：`install.sh` 与 `install.ps1` 默认均为 `copy`（克隆仓库后离线复制到客户端，无需符号链接权限）；如需软链可显式 `--mode symlink`（拉代码即生效，属高级选项）。插件市场与 `npx skills` 则为联网下载、无需克隆。若使用 cc-switch 等快照托管方式，请以 `scripts/doctor.py` 核对实际运行副本是否与仓库一致。

### 2. Windows（PowerShell）

```powershell
# 默认复制模式（无需管理员权限），安装全量 14 个 Skill
.\scripts\install.ps1

# 仅装核心 9 个 Skill 到 Codex 与 Claude Code
.\scripts\install.ps1 -Bundle core -Target codex,claude -CleanLegacy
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
python3 scripts/doctor.py --strict   # 有缺失、漂移或旧路由冲突时返回非 0
```

按 `doctor` 报告重新复制快照，或改用 `./scripts/install.sh --mode symlink` 统一切换为指向本仓库的软链。注意：`install.sh` 默认会替换同名 InkBench 目录/软链；遇到非 InkBench 同名目录或符号链接时会先备份为 `*.bak.<timestamp>`，不会直接删除。

### Codex 原生调用与不能装 Skill 的客户端

- 每个 Skill 带 `agents/openai.yaml`（display_name / short_description / default_prompt；user-invoked 标 `allow_implicit_invocation: false`），供 Codex 原生识别与调用。
- ChatGPT / 豆包 / 千问 / DeepSeek 网页版等不支持 `SKILL.md` 的客户端，粘贴 `dist/inkbench-lite.md` 分割线后的五条核心规则即可。
- 安装器按 frontmatter `metadata.package: inkbench` 正指纹识别自有副本，并在客户端目录写 `.inkbench-install.json` 记录 bundle/mode/source；`doctor.py` 据此精确判定缺装，无留痕时回退启发式。
