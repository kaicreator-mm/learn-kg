# Learn-KG

面向完整人类学习生命周期的结构化知识系统，为 xLearn 等下游消费。通用学习科学(K)、学科专业知识(H为首个汉语实例)、动态学习过程(P)、跨域组合(A)、生命周期覆盖(F)及持续改进(E)分责维护。

- [建设主线 #1](https://github.com/kaicreator-mm/learn-kg/issues/1)
- [v0.1.0 版本 #2](https://github.com/kaicreator-mm/learn-kg/issues/2)
- [实施总控 #6](https://github.com/kaicreator-mm/learn-kg/issues/6)
- [S01 范围 #3](https://github.com/kaicreator-mm/learn-kg/issues/3) · [DB01–03 #4](https://github.com/kaicreator-mm/learn-kg/issues/4) · [HSK #5](https://github.com/kaicreator-mm/learn-kg/issues/5)
- [文档入口](docs/README.md) · [建设事实与缺口](docs/implementation/documentation-baseline.md) · [任务DAG](docs/implementation/task-dag.md)

D014：人类可读UTF-8知识源文件优先（Markdown/JSON/JSONL候选），提供schema与SQLite导入能力，不直接生成SQLite文件。文本是唯一权威事实源；公开仓库不含私有原始数据或学习者记录。

当前：Learn-KG v0.1.2 已形成 HSK 1–3 语义关系候选包，并完成有界查询与现有 importer 的内存 SQLite 实际消费（T01–T06 均为 COMPLETED_SCOPED；独立累计复审见 Issue #132）。这不是专业资格或发布授权：来源权利仍 HOLD，官方 HSK 成员资格 UNKNOWN_HOLD，独立专业复审与学习者效果验证未完成。保持文本为唯一权威事实源，不提交持久 SQLite 文件。
