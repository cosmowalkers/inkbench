# Changelog

## 1.0.0

- 正式定名 **InkBench（墨台）**，确立“反 AI 塑料味的事实驱动中文写作系统”独立产品定位与全客户端仓库骨架；
- 共享参考收口为命名空间化底座 Skill `writing-core`，彻底消除全局 `skills/references` 污染；
- 落地 7 个 `model-invoked` + 7 个 `user-invoked` 分层架构，所有 `user-invoked` Skill 增加跨客户端防误触双保险；
- 原 `ask-cool-writing` 升级为 `ask-inkbench`，新增首次文风与偏好初始化 Skill `setup-inkbench`；
- 打通 `human-editing.md`、`narrative-materials.md`、`technical-style.md` 引用链，补齐 `writing-review` 双模式（只读审校 + 保真自然化）与 4 份按需体裁/渠道指南；
- 新增全客户端插件清单（`.claude-plugin/marketplace.json`、`.github/plugin.json`）、跨平台安装脚本（`scripts/install.sh`、`scripts/install.ps1`）、格式校验脚本（`check_format.py`）、回归脚本（`validate_skills.py`、`test_scripts.py`）与 GitHub Actions CI；
- 新增 `showcase/` 4 组 Before/After 对照样板、31 条去喂饭评测集与 `evals/RUBRIC.md` 盲评打分标准。
