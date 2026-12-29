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

### 1. macOS / Linux（推荐：软链安装，拉代码即生效）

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
