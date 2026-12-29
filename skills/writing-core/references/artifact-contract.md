# 阶段产物契约

默认在聊天内直接交付结果，避免无故污染用户当前工作目录。仅在**多阶段长文协作、多渠道组合任务、或用户明确要求保存文件**时，启用本契约落盘交接。

## 产物目录解析

按优先级决定输出根目录：

1. 用户在本次对话中显式指定的目录；
2. 偏好配置 [preferences.md](preferences.md) 中的 `{output_dir}/{topic-slug}/`；
3. 默认：`writing-artifacts/{topic-slug}/`（位于当前工作目录，写入前向用户说明路径）。

```text
{output-root}/
├── manifest.md
├── brief.md
├── materials.md
├── structure.md
├── multi-channel.md
├── content/
│   ├── professional.md
│   ├── communication.md
│   ├── editorial.md
│   ├── marketing.md
│   └── product.md
├── visual-brief.md
├── review.md
└── formatted/
```

## manifest.md

`current_stage` 只能取 7 个固定阶段机器值（`brief`、`materials`、`structure`、`content`、`visual-brief`、`review`、`format`）；细分内容类型写入 `content_type`。

```yaml
---
package: inkbench
topic: "{主题}"
status: ready-for-review
current_stage: content
content_type: professional
source_files:
  - "{材料或旧稿路径}"
artifacts:
  - brief.md
  - materials.md
  - structure.md
  - content/professional.md
---
```

组合模式额外记录：

```yaml
content_baseline: multi-channel.md
channel_versions:
  - content_type: professional
    artifact: content/professional.md
  - content_type: marketing
    artifact: content/marketing.md
```

## 阶段状态

| 状态 | 含义 |
| --- | --- |
| `draft` | 产物已创建，但信息或结构尚未稳定 |
| `ready-for-materials` | 可以进入材料整理 |
| `ready-for-structure` | 材料账本已完成，可以进入结构设计 |
| `ready-for-content` | 内容契约或结构稿已完成，可以进入内容类型 Skill |
| `ready-for-review` | 正文或内容包已完成，**必须进入 `writing-review` 交付复审** |
| `ready-for-format` | 交付复审通过（或用户显式豁免并记录），可进入格式适配 |
| `delivered` | 目标产物已交付（内容稿必须已通过交付复审，或已记录用户显式豁免） |
| `blocked` | 存在事实、权限、材料或决策阻塞 |

## 每个产物的最小字段

```markdown
---
package: inkbench
topic: "{主题}"
stage: "{brief|materials|structure|content|visual-brief|review|format}"
content_type: "{可选：professional|communication|editorial|marketing|product}"
status: "{状态}"
source_files:
  - "{来源路径}"
---
```

阶段交接时只传递三项信息：产物文件路径、当前状态、阻塞项或待决策项。

## 文件保护

- 原稿和用户提供的材料默认只读；
- 同名产物已存在时，先读取并说明是否更新或新建带时间戳备份，不静默覆盖；
- 多轮共写时，每次写前从磁盘重读产物，绝对保留用户回合间的手改，只追加或定点修订，不整文件覆盖（回合级重读纪律，不止文件级覆盖保护）；
- 产物中引用的来源路径保持可追溯；
- 多渠道输出在 `manifest.md` 和 `multi-channel.md` 中记录共享事实基线与版本关系。
- 落盘模式可在 `structure.md` / `review.md` 附轻量「结构决策记录」（1~3 句/条，只记不可逆 / 令人意外 / 真实取舍的决策为何：为何选此开头/论题、砍了什么为何），保留论证的 why，不只记结论；术语落定即更新项目 `GLOSSARY.md`（若有），不批量事后回忆。
- 内容类产物交付前必须在 `review.md` 中记录 `writing-review` 交付复审结论（通过/修改后通过/不通过）；未通过复审且未记录用户显式豁免前，不得标记 `ready-for-format`/`delivered`；用户显式豁免须在 `review.md` 与 manifest 中记录，且交付标注 `未复审（用户显式豁免）`。
