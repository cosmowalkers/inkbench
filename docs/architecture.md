# InkBench 架构设计

InkBench（墨台）借鉴 Matt Pocock 的 Agent Skill 工程方法论（Context Load vs Cognitive Load、Progressive Disclosure、Single Source of Truth），针对中文写作场景做了三层解耦。

## 1. 共享底座单真源（`writing-core`）

早期多 Skill 写作包常见问题有两个：要么把通用规则在 10 多个文件里复制 10 遍（改一条规则改 10 处），要么把共享文档放到全局 `skills/references/` 污染用户其他工具链。

InkBench 将所有跨 Skill 共享的词汇、五态断言、冲突优先级、工作流契约、产物契约、偏好配置和三大核心方法论（`human-editing.md`、`narrative-materials.md`、`technical-style.md`）集中封装在标准 Skill 目录 `skills/writing-core/` 内：
- 本身是合法 Skill 目录，零全局命名污染；
- `model-invoked` 可被其他任意 Skill 按需引用；
- 每个执笔与审校 Skill 只保留本环节特有的步骤、反模式与完成门禁。

## 2. 调用分层：7 个常驻 + 7 个显式

| 层级 | 数量 | `disable-model-invocation` | 设计理由 |
| --- | :---: | :---: | --- |
| 共享底座 + 6 个互斥高频直达 | 7 | 未设置（`model-invoked`） | 覆盖 90% 日常写作与审校请求，6 个执笔/审校域互斥不打架 |
| 初始化 + 总路由 + 5 个阶段/辅助工具 | 7 | `true`（`user-invoked`） | 不占常驻上下文，不截胡直接起草请求；仅在显式需要拆阶段、排版或配置时触发 |

**跨客户端防误触双保险**：对于尚未原生支持 `disable-model-invocation: true` 的客户端，所有 7 个 `user-invoked` Skill 的 `description` 首句统一以 `仅在用户显式...` 开头，进一步压低误触率。

## 3. 渐进披露与确定性校验

- **体裁与渠道按需展开**：`writing-professional` 内置 3 份体裁指南（`prd-and-rfc.md`、`ops-and-api.md`、`reports-and-minutes.md`），`writing-marketing` 内置 `channel-playbooks.md`，按任务分支单点加载，不撑爆上下文。
- **确定性工作交给零依赖脚本**：
  - `skills/writing-format/scripts/check_format.py`：检查 Markdown 围栏/跳级/空链接与单文件 HTML 外链/viewport/CSS 变量/`localStorage` 降级；
  - `scripts/validate_skills.py`：CI 级静态校验 14 个 Skill、动态零孤儿引用、零断链、术语漂移、3 份跨客户端插件清单同步与评测集完整性。
