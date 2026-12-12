# R4-C4 学习反馈闭环（M09.3）

范围：四级30个任务、139个能力描述具体练习；候选研究消费者，不是正式教学资格或考试评分系统。

## 使用流程

1. 按任务或模态选取尚未练习、需要纠正或已到复习日的练习（recommend）。
2. 以 fixture 获取学习者材料和提示；施测者用 --facilitator 查看朗读材料、参考要点及边界。听力必须实际听读，口语必须实际表达。
3. 由教师或学习者依据语义、参考要点和限定边界提交逐项 MET / PARTIAL / NOT_MET / UNASSESSED，不进行字符串自动判分。
4. record 返回逐项反馈并保存可读 JSON 事件账本；summary 按模态汇总已评价练习，不推断考试等级或总体熟练度。
5. 错漏项下一学习日复习；全部要点满足后，按3、7、14、30学习日间隔安排复习。同一练习提前重复成功不扩大间隔。间隔为项目启发式默认值，未经真实学习者实验验证。

## 调用示例

以下在包含六批练习JSON、25/26补充文件和闭合账本的目录运行；脚本与数据同属本仓库 full-source。

```bash
python3 r4_learning_loop.py . r4-c4-task25-26-route-delta.json r4-c4-learning-fixtures-closure.json recommend --task 27 --day 0
python3 r4_learning_loop.py . r4-c4-task25-26-route-delta.json r4-c4-learning-fixtures-closure.json fixture --fixture R4C4.T27.D01.FIX01
python3 r4_learning_loop.py . r4-c4-task25-26-route-delta.json r4-c4-learning-fixtures-closure.json fixture --fixture R4C4.T27.D01.FIX01 --facilitator
python3 r4_learning_loop.py . r4-c4-task25-26-route-delta.json r4-c4-learning-fixtures-closure.json record --state study.json --attempt reviewed-attempt.json
python3 r4_learning_loop.py . r4-c4-task25-26-route-delta.json r4-c4-learning-fixtures-closure.json summary --state study.json
```

reviewed-attempt.json 需要 attempt_id、fixture_id、descriptor_sha256、非负整数 day、evidence_kind、reviewer_role、evidence_ref、delivery、point_results。实际练习使用 OBSERVED_PRACTICE，reviewer_role 为 HUMAN_REVIEWER 或 SELF_REVIEWER；模拟使用 SIMULATED_TEST。实际听力 delivery 为 LIVE_READ_ALOUD 或 ACTUAL_AUDIO，口语为 LIVE_ORAL 或 ACTUAL_AUDIO，阅读 READ_TEXT，写作 WRITTEN_RESPONSE。point_results 长度须与参考要点一致。evidence_ref 为调用方管理的非空观察记录引用，不在系统内自动验证其真实性，不应保存身份证、原始病历等不必要数据。

## 方法论与限制

- 描述哈希与练习ID精确绑定，旧版本练习不可静默混入当前状态。来源通过闭合账本的七份文件哈希核验。
- 学习路径以实际练习反馈和到期纠错为中心，不从知识共现或任务序号推断先修关系。
- 模拟测试与观察记录分离；未评价项不累计进展，全部要点满足只代表该次练习的评价结果。
- 单用户本地 CLI 和原子 JSON 写入；不支持多写者并发，不是权限隔离系统。施测者视图用于教学流程分离，而非防作弊安全边界。
- 仅四级适配器已验证；未执行真实学习者实验、实际录音、独立语义验收、正式发布。50个义项HOLD与296处教材定位缺口仍保留。词汇支持引用不等于必用词或自动判分依据。
