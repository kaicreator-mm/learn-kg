# R11 — 历史经验收据与 0.1.5 交付方法索引

范围：仅方法论与历史证据整理。R10 精确基线 `5811cc703e80be237b5eeb1ae5aa297510619536` 不改写；0.1.5 已封存于 `97c61629d8348514e4546afe06c9e48d29f77819`，不修改版本分支、知识、运行时、原始参考、失败报告或任何质量门槛。PR183 为独立文档候选，不宣称独立验收完成。

## 1. 从评论补录到可检索资产

机器可读索引：[attempt-recovery-v015-r11.json](attempt-recovery-v015-r11.json)。每个历史 Job ID 一行，区分 R5 原始索引成员、直接取回收据（此前已报告）、明确 NOT_FOUND、尚未直接核查；每项保留原索引 issue/comment 和补充来源。27 份补充评论绑定实际正文 SHA256；57 项其余补充 Job 指针单列，不混入历史收据计数。正文仍以原始评论为详细事实来源，索引不复制日志、未将二级证据升格为直接证据。对应原始来源链接在 JSON 中。

| 维度 | 数量 | 解释 |
|---|---:|---|
| R5 原始索引 | 762 | 精确 Job ID |
| 其中直接收据已取回 | 58 | 先前执行回执，不等于 PASS |
| 其中 NOT_FOUND | 44 | 原因未知 |
| 其中尚未直接查 | 660 | 不等于没有其他来源证据 |
| 索引外直接收据 | 157 | 与 R5 去重 |
| 索引外 NOT_FOUND | 1 | 单列 |
| 合计直接取回 | 215 | 58+157 |
| 索引内外机器记录 | 920 | 762+157+1 |
| 原 R10 评论分类 | 535 | 526 经验/回执关联、9 请求主导；独立分母 |

核查命令：`python3 docs/methodology/evidence/verify-attempt-recovery-v015-r11.py`。可选传入实际 GitHub 评论 JSON 验证 27 个正文哈希；不访问或重跑历史任务。

## 2. 面向后续语言/学科的可复用方法

| 方法 | 实施要点 | 失败及验证线索 |
|---|---|---|
| 来源先行、按需复用 | 先固定考纲/教材/目标与原始来源状态，再确定能执行的任务范围；区分缺料、未核与实际能力不足；保持来源版本、行、哈希和类型 | [CT01 / L1](https://github.com/kaicreator-mm/learn-kg/pull/183#issuecomment-7733936487)，[DP00/DP02](https://github.com/kaicreator-mm/learn-kg/pull/183#issuecomment-7733491217) |
| 依赖恢复与确定性 | 在临时工作区之外保全必要的授权来源与恢复索引；实际恢复精确依赖，失败后区分缺失对象、路径猜错、身份错误；两次 fresh replay 与干净 checkout 分别验证 | [DP03 恢复](https://github.com/kaicreator-mm/learn-kg/pull/183#issuecomment-7734911370)，[LM00/CT06](https://github.com/kaicreator-mm/learn-kg/pull/183#issuecomment-7733606895) |
| 教学任务与观察 | 教学目标、任务角色、刺激物、反馈模板、观察事件、学习者证据分别绑定；同词不同完整答案向量可合法，等价向量不能冒充独立刺激；支架与独立信用正交 | [CT02](https://github.com/kaicreator-mm/learn-kg/pull/183#issuecomment-7728766138)，[LM01](https://github.com/kaicreator-mm/learn-kg/pull/183#issuecomment-7729610277)，[DP03](https://github.com/kaicreator-mm/learn-kg/pull/183#issuecomment-7734044087) |
| 真实运行与参考隔离 | 预封存适用分母和 N/A；静态参考检查不算真实运行；真实后续事件必须重新经过评价器；保持不可观测、未知、拒绝与错误分离 | [LM03](https://github.com/kaicreator-mm/learn-kg/pull/183#issuecomment-7731415569)，[CT06](https://github.com/kaicreator-mm/learn-kg/pull/183#issuecomment-7709498522) |
| 差异归因与最小整改 | 先检查早期冻结合同，区分目标、比较器、参考表达缺陷；保留原始失败与有效分母，明确修正授权、输入/期望/参考哈希，检查其余未受影响结果 | [DP05 R1/R2](https://github.com/kaicreator-mm/learn-kg/pull/183#issuecomment-7731415569) |
| 权威与交付 | 角色分离和质量门槛不以流程成本推断豁免；显式 Owner 范围调整只对精确 subject 生效，未执行独立审查仍 NOT_RUN。预合并与合并后分别核对实际 parents、tree、live ref；PR base 元数据不等于最新 target | [0.1.5 收尾](https://github.com/kaicreator-mm/learn-kg/pull/183#issuecomment-7735129412) |
| 有限资格和残留 | 按证据资格分层，区别原始表达与公开许可、历史参考与活动前提、非执行审计指针与实际运行依赖；只排除明确不适用的 witness 组成部分，不删除整个知识义务 | [V010 A/资格链](https://github.com/kaicreator-mm/learn-kg/pull/183#issuecomment-7735376586)，[CQ25](https://github.com/kaicreator-mm/learn-kg/pull/183#issuecomment-7731569253) |
| 经验化与恢复经济性 | 保留每个实质尝试、失败、修复、来源与验证身份；终止状态/原始输出/二级叙述各自标识；已确认 NOT_FOUND 不重复查询，除非出现新可用性证据；不能仅以增加评论或重跑实验代替经验沉淀 | [直接收据基线](https://github.com/kaicreator-mm/learn-kg/pull/183#issuecomment-7712345923)，[R11 输入](https://github.com/kaicreator-mm/learn-kg/pull/183#issuecomment-7735376586) |

## 3. 本轮经验与剩余缺口

实际 exact R10 checkout、分页读取 36 条 PR 评论，27 个补充评论源；用机器可读基线和明确的分组规则对账 215 个直接取回的唯一 ID。首次构造时错误假定补充来源数为 25，实际断言失败；重新列举源 ID，确认为 27 并固定起止边界，未改变 215/44/660 分母。旧索引和旧方法文件保持不变。R11 仅将既有补录固化，不把本轮重整当作新恢复的历史原始日志。后续优先按实际使用/阻塞恢复相关 660 个缺口，而非重复探测已确认不可用的日志。若发现新的原始或二级证据，追加明确变更与源身份。0.1.5 的 Owner 调整只针对 DP05，不自动改变 PR183 独立文档审查条件。发布和校验回执写回 PR183，避免循环哈希。
