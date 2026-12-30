# 个人文风与偏好配置指南

InkBench 支持通过一份纯文本 Markdown 配置文件记住你的写作口吻、项目术语表、禁用表达和交付习惯；**不配置也能零摩擦开箱即用**，且同一份配置可在 Claude Code、Codex、Cursor、Antigravity、GitHub Copilot CLI 与 OpenClaw 之间共享生效。

## 推荐方式：直接运行 `setup-inkbench`

无需手写 YAML，在任意客户端调用 `setup-inkbench`：
1. 自动探测项目里是否已有 `GLOSSARY.md`、`AGENTS.md` 或旧版 `.cool-writing/preferences.md`；
2. 最多提问 3 项（作用域、默认场景/落盘习惯、可选样本与禁用词）；
3. 若提供 1~2 篇你的历史文章，自动提炼可执行的句长、结构与语气特征写入 `voice_notes`（绝不把样本中的经历或数字搬进新文章）。

## 查找优先级

1. `.inkbench/preferences.md`（当前仓库/项目级，兼容回退 `.cool-writing/preferences.md`）
2. `${XDG_CONFIG_HOME:-$HOME/.config}/inkbench/preferences.md`（XDG 用户级）
3. `$HOME/.inkbench/preferences.md`（个人全局）

## 手动配置示例

完整字段定义见 [preferences.md](../skills/writing-core/references/preferences.md)：

```yaml
---
delivery_mode: chat
output_dir: writing-artifacts
default_style: 技术清晰
cjk_english_spacing: true
glossary_path: GLOSSARY.md
preferred_terms:
  - "工作区（不用 workspace）"
  - "回滚（不用回退）"
banned_phrases:
  - "赋能"
  - "抓手"
  - "一文读懂"
  - "在数字化浪潮下"
voice_notes: "结论放首段，短句为主，每段不超过 3 句；容许克制的局限说明，不写鸡汤升华尾段。"
voice_samples:
  - "docs/samples/my-post.md"
---
```

## 优先级边界

偏好配置低于“用户在当前对话中的显式指令”与“项目 `AGENTS.md` / 一手代码事实”，高于默认风格预设与通用写作规则（详见 [conflict-resolution.md](../skills/writing-core/references/conflict-resolution.md)）。
