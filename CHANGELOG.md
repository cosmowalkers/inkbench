# Changelog

## 1.2.0

**多客户端原生清单与 `agents/openai.yaml` 全量重构**
- 新增 `.codex-plugin/plugin.json`、`.cursor-plugin/plugin.json` 与 `.antigravity-plugin/plugin.json`，与 `.claude-plugin/marketplace.json`、`.github/plugin.json` 统一版本号为 `1.2.0` 并纳入 `validate_skills.py` 校验。
- 重写全部 14 份 `skills/*/agents/openai.yaml`：消除 `short_description` 截断与未闭合括号，按 Skill 真实职责匹配 `default_prompt`（非成稿/阶段/审校/路由 Skill 不再套用成稿提示词），保留 6 个 `user-invoked` Skill 的 `policy.allow_implicit_invocation: false`。

**Skill 上下文瘦身与单真源同步**
- `skills/writing-review/SKILL.md` 瘦身至 79 行，将只读五维审校展开规则与长报告模板下沉至 `skills/writing-review/references/audit-report-guide.md`，默认交付复审模式按需加载。
- `writing-professional`、`writing-editorial`、`writing-brief` 区分必读与按需参考文档；`writing-visual-brief` 泛化绘图工具示例；`writing-format` 与 `writing-review` 明确外部业务项目运行内置脚本时的已安装技能目录路径。
- `writing-core/references/claim-status.md` 统一明确全渠道对外发布正文卫生规则（严禁保留 `[待核实]`、`[待补]` 与占位符），同步蒸馏版 `dist/inkbench-lite.md`。
- `check_prose.py` `CONTEXT_WORDS` 补齐 `核心变量` 与 `human-editing.md` 对齐（`validate_skills.py` 自动检查两档词表同步）；`lint_typography.py` 新增数字范围 `～` → `~` 自动修复与 `jwt` → `JWT` 提醒。

**安装器、健康检查与评测工程**
- `scripts/install.sh` 与 `scripts/install.ps1` 新增 `--list` / `-List` 与正指纹安全卸载 `--uninstall` / `-Uninstall`（保留第三方同名目录，支持 `--dry-run` / `-DryRun`）。
- `scripts/doctor.py` 新增损坏 `.inkbench-install.json` 与安装方式（`copy` / `symlink`）漂移告警。
- `scripts/run_evals.py` 新增单用例独立临时工作区隔离与 `compare` 对照子命令（支持 `--blind-out` 导出匿名配对）；`scripts/test_scripts.py` 补全脚本边界与 PowerShell 安装测试并在 CI 中运行。

**真实 Showcase、对标审计与双语 README 重构**
- 新增 [docs/benchmark-audit.md](docs/benchmark-audit.md)，完成与 7 个 20k+ star 同类标杆仓库的结构化对比与全仓缺陷清零记录。
- `showcase/01`~`04` 全部替换为独立提示词在隔离 `codex exec` 环境下的真实 baseline vs with-skill 运行输出（提示词与 `evals/*.json` 完全不重合）。
- 重构 `README.md` 与 `README.en.md`：首屏增加 10 秒定位钩子、ASCII 工作流图、「为什么选 InkBench」同行对比表、一屏多端安装矩阵（含 `npx skills add --skill` 依赖提示）与 `dist/inkbench-lite.md` 快速试用入口，并在 `README.en.md` 说明中文编写原因。
- 评测集由 45 条扩充至共 56 条用例（`trigger-and-adversarial-evals` 7 → 10、`direct-skill-evals` 15 → 21、`review-gate-evals` 6 → 8），完成 32 组隔离 `codex-cli 0.180.0`（`gpt-6.1-sol`）`runner-run` 对照（64 次运行，确定性断言 23 / 23 vs 基线 12 / 23，0/6 误触）与独立冷启动盲评（`9.78 / 10` vs `7.53 / 10`，增量 `+2.25`，28 胜 0 负 4 平；对抗集 `+3.00`）；同步订正 `2026-12-29-blind-audit.json` 的 `P4` 胜负方向（0 警告）。

## 1.1.0

**安装与文档（1.1.0 后续）**
- 安装默认改为 `copy`（离线复制安装）：`install.sh` 默认模式 symlink → copy，与 `install.ps1` 一致；`--mode symlink` 保留为高级选项；补默认 copy 回归测试。README 重新编排（一个例子 → 为什么选 InkBench 含同行对比表 → 快速开始 → Skill 全景 → 推荐路径 → 校验与评测 → lite → 贡献 → 文档导航），移除软链方式推广；安装区分联网下载（插件市场/npx）与克隆后离线复制（本地脚本）。

**工程止血（P0）**
- 安装脚本引入正面包指纹 `metadata.package: inkbench`（14 个 Skill frontmatter），`install.sh`/`install.ps1` 仅替换可确认的自有副本（指纹或 symlink 指向本仓库），同名第三方目录一律备份不删除；补「同名且正文提到 writing-core 但无指纹」回归用例；`install.ps1` 补源前置校验与 `-LiteralPath`；安装写入 `.inkbench-install.json` 留痕（bundle/mode/source）。
- `check_format.py` 修复：catch/finally 体内合法 localStorage 降级不再误报、非资源标签内联 style 外链漏检、BOM 标题跳级失效；新增 data-src/data-original 懒加载外链、空引用定义、font 简写/pt/rem/em 字号、目录扫描排除、data: 大小写、引号感知标签解析。
- 评测集：`neg-format-01` 断言改为「writing-review 自身输出不叠加第二层交付复审」；gate 用例改用 `must_include_any` 兼容合法豁免措辞；`run_evals.py` 接通 `allowed_skills` 入 judge、`_contains` 数字边界防假阳性、`pass_rate` 分母排除 ungraded、agent 在 `--workspace` 内执行、`must_include_any` 校验、manual-blind winner 与分数方向一致性 WARN、check-results 空目录跳过。
- `doctor.py`：旧路由否定词不再整行丢弃（正向路由「统一改用 humanizer-zh」仍告警，否定式「不再使用 human-writing」不告警）、按安装留痕判定 bundle、悬空旧软链残留告警、unique_diff_targets。
- CI：check-results 改目录模式、新增 check_prose 形状门禁、Windows job 真正冒烟 install.ps1（dry-run + core copy 实装）。

**表达与排版（P1）**
- `writing-review` 交付复审必查项新增第 5 维「表达与语言质量」；新增零依赖 `scripts/check_prose.py`（禁修辞动作非字面、硬禁/语境两档词、ERROR/WARNING 分级、--strict）+ 4 回归用例。
- `human-editing.md` 升级：禁修辞动作而非字面、翻案腔/名词化/拔高的改写前/后/保留三联边界、中文特有检查（层叠的/进行+动词/被字句/四字词/随着开头/套话收尾）、两档词表与 check_prose 同步纪律、保真与去模板张力裁决（删「不是 X 而是 Y」须保因果重心）；`writing-editorial` 明确创作与改稿分离。
- 新增 `writing-core/references/typography.md`（标点/盘古之白/数字单位日期/术语大小写/错词/数量逻辑/段落换行，引 BIPM SI 手册）+ 零依赖 `writing-format/scripts/lint_typography.py`（--fix/--diff/--keep）+ 4 回归用例；明文化 InkBench 体例（行文“”、specimen「」、数字范围 ~）；修 `～`→`~`、「承接窗口」→「接受窗口」。
- `conflict-resolution.md` 拆为事实证据（一手代码/配置 > 项目文档）与需求规则两条独立阶梯，与 technical-style 对齐。

**内容层（P2）**
- 材料门槛阈值简化为单一「超过 1500 字」，合格材料按叙事类/议论科普类分组；广告法绝对化用语合规上提到全渠道（claim-status + marketing 承诺清点）。
- `writing-review` 增编辑范围三档（structural/bounded/in-place）+ 力度分离；showcase/02 按保真张力裁决修订归因与措辞。
- `writing-structure` 增 grounding（概念落地顺序）+ 核心隐喻/命名 + 结构决策记录；`writing-editorial` 科普 grounding 自检 + 可选轻交互共写（opt-in，never write ahead）；`artifact-contract` 增回合级重读磁盘纪律与决策 why 留痕。
- `writing-brief`/`writing-materials` 提问协议借 grilling 格式（yes 即接受推荐/依赖序/事实归 agent，保留 ≤3 问轻约束）；materials 增发散挖掘模式。
- `channel-playbooks` 增标题/CTA 公式库 + 客户语言镜像 + 分页型指南；`writing-visual-brief` 增 Type×Style×Palette 三维与「隐喻画底层概念」。

**包装（P3）**
- 新增 `dist/inkbench-lite.md` 蒸馏版（供不能装 Skill 的网页聊天粘贴）；14 个 Skill 新增 `agents/openai.yaml`（Codex 原生调用，user-invoked 标 allow_implicit_invocation: false）。
- `ask-inkbench`/`writing-core` 增 inkbench-core 子包降级说明；writing-core 硬护栏交付复审收口为指向 workflow-contract 的单真源指针。

**交叉评审修复（codex review）**
- `agents/openai.yaml` 的 `allow_implicit_invocation: false` 改嵌套于 `policy:` 下（根级会被 Codex 忽略，零误触保证失效）；
- `run_evals.py` `skill_bundle_fingerprint` 改用 `os.walk(followlinks=True)` 跟随软链子目录并防环，修复默认 symlink 安装下指纹为空的问题（补回归）；
- `check_prose.py` frontmatter 改为原地掩码保留偏移、行号锚点跳过前导空白/标点，修复诊断行号偏早（补回归）。

## 1.0.1

- 路由分层调整：`ask-inkbench` 升级为 `model-invoked` 轻量总路由（8 个 model-invoked + 6 个 user-invoked），其余阶段工具保持显式调用并收紧 description，移除可被模型自行判定的触发条件；
- 新增可执行评测 harness `scripts/run_evals.py`、负向触发评测集、统一结果归档目录 `evals/results/` 与首个盲评对照记录；评测集新增核心契约用例、去重后的 held-out Prompt 与交付复审门禁用例，累计达 45 条用例；
- `showcase/` 明确标注为手写示意样例，不再宣称真实对比；`evals/RUBRIC.md` 补齐盲评执行协议、采样聚合与评测集口径；
- 营销规则补充：对外成品正文禁止占位符/内部核对表/待核实标记、禁止第一人称冒充真实用户、渠道化重构与合规传播力替代方案、标题保留测试限定；
- 专业文档规则补充：范围边界统一采用「目标与范围边界（含非目标 / Out of Scope）」，并明确事实缺口与标注 `建议（待评审）` 的设计建议分层，禁止核心设计整节留白；
- 编辑/审校规则补充：源材料时间/数字/状态冲突必须显式提示；审校报告去重压缩、不输出空模板；
- 交付复审门禁：所有内容生成/改写任务（含 `writing-format` 渠道适配）在交付或过审前必须经 `writing-review` 交付复审（通过/修改后通过/不通过；修改后通过须复检）；`ask-inkbench` 路由路径、工作流/产物契约、各内容 Skill 完成门禁与评测集同步强制该门禁，用户显式豁免需标注；
- `check_format.py` 升级：支持目录/多文件、`--strict`、本地与外链资源、图片/媒体资源、CSS `@import`/`url()`、`localStorage` 作用域、深浅主题与最小字号检查，并修复文档中的脚本路径；
- 新增 `scripts/doctor.py` 只读健康检查；安装脚本保护非 InkBench 同名目录（自动备份而非删除）并修复参数空白解析；CI 增加评测校验与 Windows PowerShell 语法检查；
- 文档同步更新调用分层、验证命令、旧写作路由迁移映射与安装副本漂移说明。

## 1.0.0

- 正式定名 **InkBench（墨台）**，确立“反 AI 塑料味的事实驱动中文写作系统”独立产品定位与全客户端仓库骨架；
- 共享参考收口为命名空间化底座 Skill `writing-core`，彻底消除全局 `skills/references` 污染；
- 落地 7 个 `model-invoked` + 7 个 `user-invoked` 分层架构，所有 `user-invoked` Skill 增加跨客户端防误触双保险；
- 原 `ask-cool-writing` 升级为 `ask-inkbench`，新增首次文风与偏好初始化 Skill `setup-inkbench`；
- 打通 `human-editing.md`、`narrative-materials.md`、`technical-style.md` 引用链，补齐 `writing-review` 双模式（只读审校 + 保真自然化）与 4 份按需体裁/渠道指南；
- 新增全客户端插件清单（`.claude-plugin/marketplace.json`、`.github/plugin.json`）、跨平台安装脚本（`scripts/install.sh`、`scripts/install.ps1`）、格式校验脚本（`check_format.py`）、回归脚本（`validate_skills.py`、`test_scripts.py`）与 GitHub Actions CI；
- 新增 `showcase/` 4 组 Before/After 对照样板、31 条去喂饭评测集与 `evals/RUBRIC.md` 盲评打分标准。
