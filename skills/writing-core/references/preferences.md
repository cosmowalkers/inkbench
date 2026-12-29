# 用户偏好与文风配置（可选）

写作高度依赖作者个人声音、项目术语表和默认输出习惯。支持通过可选配置文件持久化这些偏好；**未找到时直接使用默认值，不阻塞任务**。

## 查找优先级（首次命中生效）

| 优先级 | 路径 | 作用域 |
| --- | --- | --- |
| 1 | `.inkbench/preferences.md` | 当前项目/仓库（兼容回退 `.cool-writing/preferences.md`） |
| 2 | `${XDG_CONFIG_HOME:-$HOME/.config}/inkbench/preferences.md` | XDG 用户配置 |
| 3 | `$HOME/.inkbench/preferences.md` | 用户主目录 |

首次配置可直接调用 `setup-inkbench` 交互式生成，无需手写 YAML。

## 支持字段

```yaml
---
# 交付与落盘
delivery_mode: chat            # chat（默认，聊天内交付） | artifacts（多阶段落盘）
output_dir: writing-artifacts  # 仅 delivery_mode=artifacts 或用户要求落盘时生效

# 默认风格与语言
default_style: 技术清晰        # 可选：style-presets.md 中的任一预设名
cjk_english_spacing: true      # 中英文/数字间留空

# 术语与表达边界
glossary_path: GLOSSARY.md     # 可选：项目术语表路径
preferred_terms:               # 强制首选术语映射
  - "工作区（不用 workspace）"
banned_phrases:                # 明确禁用表达
  - "赋能"
  - "抓手"
  - "一文读懂"

# 作者声音样本（可选，供 writing-editorial / writing-review 参考）
voice_notes: "短句为主，结论先行，容许克制的自嘲，不写鸡汤升华。"
voice_samples:
  - "docs/samples/my-post.md"
---
```

## 使用规则

- 偏好配置属于默认约束，低于用户在当前对话中的显式指令和项目 `AGENTS.md`（见 [conflict-resolution.md](conflict-resolution.md)）。
- 加载偏好后，仅在影响本次结果时简短说明沿用了哪些偏好（如术语表、输出目录），不刷屏回显整份配置。
- `voice_samples` 只用于学习节奏、句长与说话位置，不得把样本中的经历或数字搬进新文章。
