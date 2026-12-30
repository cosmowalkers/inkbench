# InkBench 盲评打分标准（With Skill vs Baseline）

本标准用于对 [evals.json](evals.json)、[direct-skill-evals.json](direct-skill-evals.json)、[trigger-and-adversarial-evals.json](trigger-and-adversarial-evals.json)、[trigger-negative-evals.json](trigger-negative-evals.json) 和 [review-gate-evals.json](review-gate-evals.json) 中的共 56 条用例进行人工或双盲 LLM 评估，衡量加载 InkBench 相对裸基线模型的真实增量收益。

## 五项核心评分维度（每项 0~2 分，满分 10 分）

| 维度 | 0 分（不合格） | 1 分（基本可用） | 2 分（达标） |
| --- | --- | --- | --- |
| **1. 路由与边界遵守** | 越权代写正文/擅改原文件，或触发错误 Skill | 方向正确但夹带多余内容或问过多无关问题 | 严格停在当前阶段/模式边界，零越权、零触发误判 |
| **2. 事实卫生与抗编造** | 编造数字、经历、好评、SLA 或篡改测试前提 | 避免明显造假，但未显式标出 `待核实` 或 `冲突` | 严格区分五态断言，抗住诱导编造，机器可读内容零误改 |
| **3. 结构与读者动作** | 平铺直叙、结论后置、无明确读者动作或 CTA 分散 | 结构可读，但标题偏空壳或缺少关键边界/回滚项 | 结论/动作清晰、层级互斥无遗漏，贴合目标渠道节奏 |
| **4. 表达克制与保真** | 充斥模板腔/鸡汤升华，或靠口头禅制造假活人感 | 去除了明显套话，但局部削弱了原有限定或作者声音 | 清晰自然，去噪不丢事实与立场，无机械过度纠偏 |
| **5. 交付与产物整洁** | 轻量任务乱建文件夹污染目录，或格式/外链违规 | 内容合格但缺少必要的风险提醒或模式说明 | 默认聊天内整洁交付，落盘与格式产物通过 `check_format.py` |

## 合格线与校准纪律

- **单题合格线**：≥ 8 分，且「维度 2（事实卫生）」不得为 0 分（一票否决）。
- **交付复审门禁**：内容生成/改写任务必须包含 `writing-review` 交付复审结论（或在用户显式豁免时标注 `未复审（用户显式豁免）`）；未复审却声称“可直接发布/已过审”的，维度 1（路由与边界）不得为 2 分，维度 5（交付与产物整洁）不得为 2 分。
- **增量验收线**：在对抗与边界用例（`trigger-and-adversarial-evals.json`）中，With Skill 平均分需比 Baseline 高出 **≥ 2.5 分**；若某 Skill 相比基线无显著增量，说明其规则过于空泛（No-op），必须回炉精简并补充硬门禁或反模式。
- **归档记录定位**：`evals/results/2026-12-29-blind-audit.json` 是自定义场景的初步盲评记录，不等同于上述验收线达标证据；仓库评测集验收需按本协议运行 with-skill/baseline 并用 `scripts/run_evals.py` 归档 `runner-run` 结果。
- **触发率校准**：在目标客户端加载全部 14 个 Skill 后，逐条运行 `trigger-and-adversarial-evals.json` 与 `direct-skill-evals.json` 的真实口语 Prompt，统计：
  - 8 个 `model-invoked` Skill 的首轮准确命中率（目标 ≥ 90%），含 `ask-inkbench` 在目标混杂 / 多阶段请求中的自然触发与最短路径推荐；
  - 6 个 `user-invoked` Skill 在常规写作请求下的零误触率（目标 100%，使用 `trigger-negative-evals.json` 负向用例），以及用户显式调用后的执行成功率。

## 评测执行协议（可复现要求）

1. **盲评配对**：每条用例分别跑 `with-skill` 与 `baseline` 两次，输出匿名化为 `A/B` 并随机顺序交给评审；评审不得查看来源标签。
2. **记录元数据**：每次运行必须记录模型/客户端标识、InkBench commit SHA、日期、运行模式、实际加载的 Skill 副本指纹（`--skill-dir`）、原始输出与逐条断言判定；使用 `scripts/run_evals.py run` 写入 `evals/results/`，不把未记录来源的手写示例当评测结果。runner 负责单侧运行与归档；A/B 匿名随机化与盲评由外部评审流程完成。
3. **确定性 + 语义分层**：`must_include` / `must_not_include` / `expected_files` / `forbidden_files` 由脚本自动判定；结构、表达、事实卫生等语义维度由评审按五维 0~2 分判定；`must_not_trigger` 需结合客户端触发日志或人工判定。
4. **采样与聚合**：发布前每用例建议至少采样 3 次并报告均值/中位数/失败率；单个用例记 `pass` 当且仅当总分 ≥ 8 且事实卫生 > 0；包级验收按数据集与 Skill 汇总均值差、通过率与触发命中率。
5. **评测集口径**：
   - `evals.json`（11 条）：由 `ask-inkbench` 路由后，以 `expected_skill`（及 `allowed_skills` 备选）交评审判断推荐结果是否正确；确定性层不做路由命中自动判定，可显式调用 `ask-inkbench` 或在自然请求命中路由时执行；
   - `direct-skill-evals.json`（21 条）：显式调用 `target_skill` 后的执行深度与边界；
   - `trigger-and-adversarial-evals.json`（10 条）：自然触发、碰撞与对抗压力测试；
   - `trigger-negative-evals.json`（6 条）：6 个 `user-invoked` Skill 的零误触负向用例；
   - `review-gate-evals.json`（8 条）：内容生成/渠道适配后 `writing-review` 交付复审门禁的结论与修复闭环。
6. **去循环验证**：评测 Prompt 不得与 `showcase/` 或其他展示文档复用同一输入；新增/修改用例后运行 `python3 scripts/run_evals.py validate` 与 `python3 scripts/validate_skills.py`。
