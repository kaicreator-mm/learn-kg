# v0.1.2 — HSK 语义关系、知识关联与有条件推理

状态：T01–T05 均为 COMPLETED_SCOPED；T06 正在完成累计交付、路线更新，并等待一次绑定 exact HEAD/TREE 的独立累计增量复审。本文件记录实际任务状态，不代表官方资格或发布授权。

## 基线

- Issue: #130
- Branch: `version/v0.1.2`
- Parent: `version/v0.1.1`
- Exact base HEAD: `1a46ca3595f01532a451b5dc580a6abceaa075e8`
- Exact base TREE: `f34d19edc4ad5a9c869588018509d2effd2e5e24`
- 继承：6,919 canonical records / 10,335 typed refs；B14 6,907 条基线完整保留。
- v0.1.1 保留的限制：rights=HOLD；official HSK membership=UNKNOWN_HOLD；independent external professional acceptance=NOT_PERFORMED；learner outcome validation=NOT_TESTED。

## 本版重点

把已存在的 HSK 1–3 语义候选转化为有条件、可追溯、可查询的关系知识。重点不是堆积关系数量，而是避免错误关系、错误泛化和无条件推理。

### 可复用输入

- B09：11 个维度限定反义候选、7 组近义比较、7 组用法/功能对比、22 个搭配候选。
- B10：搭配候选扩充至 26 个；未获支持的用法继续排除。
- B11：72 个构式的 375 个精确词汇出现位置；出现位置不是 375 个新关系。
- B15：五篇研究论文的有限筛选结果；关于「了」的两个 Claim 已有六个 typed links，习得顺序仍未定。
- IF01：v2 增量后共 16 种关系端点类型（原 12 + 4 个 Sense→Sense 类型）；共享接口仍是 candidate，不是 G04 freeze。
- B09/B10 六个历史侧车文件已从 Owner Drive 原始归档恢复，逐文件匹配；B10 successor verifier 通过，8/8 来源文件 hash 与 25 个关系端点、26 个搭配组件均可解析到 B15。

## Task DAG

| ID | 交付 | 前置 |
|---|---|---|
| T01 | 候选关系盘点、端点/证据/条件/排除边界对账 | v0.1.1 | COMPLETED_SCOPED |
| T02 | 最小关系语义与 IF01 端点合同增量 | T01 | COMPLETED_SCOPED |
| T03 | 可读 HSK 关系与条件 successor package | T01,T02 | COMPLETED_SCOPED |
| T04 | 有界内存关系查询和条件解释 | T03 | COMPLETED_SCOPED |
| T05 | 现有 importer 实际消费、负例验证、重复构建 | T03,T04 | COMPLETED_SCOPED |
| T06 | 累计交付、权利/范围/HOLD 对账、路线更新及一次独立累计增量复审 | T05 | IN_PROGRESS |

## 关键语义规则

1. 反义只对明确义项、词性和语义维度成立；近义不代表可互换。
2. 搭配保留角色顺序、构式和具体上下文；项目例句数不等于自然语料频率。
3. 用法对比保留适用条件和差异；缺少证据时为 UNKNOWN/HOLD。
4. 必要先修与建议顺序严格区分；只采纳有实际证据的必要先修。
5. `automatic_inverse=false`、`automatic_transitive=false`，不进行隐式闭包。
6. 条件不满足、条件缺失、来源冲突不得猜测性补全。
7. 优先复用 DB01 Relation/ConditionSpec、IF01 和 importer；不建通用推理引擎，不为低概率边界扩张范围。

## 明确不做

- HSK4–9、英语、日语、数学、职业技能等其他具体学科。
- 全量扫描 570 篇论文或重做 B01–B15。
- 无证据的词义、反义、近义、搭配、先修或学习顺序。
- 新的 schema/importer/runtime，除非实际阻塞被 T01/T02 证实。
- 原始 PDF、全文、原始试题、持久 SQLite 或公开 release 标签。

所有新增关系/Claim 默认 CANDIDATE；rights HOLD、official HSK membership UNKNOWN_HOLD。确定性验证自动化，实质语义按交付批次集中处理。
