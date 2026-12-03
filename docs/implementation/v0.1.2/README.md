# v0.1.2 implementation

目标：仅使用 HSK 1–3 与通用学习知识，完成有界语义关系、条件查询和现有 SQLite importer 消费闭环。

当前状态：T01–T05 均为 `COMPLETED_SCOPED`；T06 累计交付报告、范围/权利/HOLD 对账与路线更新正在收尾；最终关闭前需一次独立累计增量复审。

当前候选包：`0.1.2-hsk-integrated-b16`。7,055 records / 10,591 typed refs；新增 51 Claims、32 个共享 ConditionSpecs、51 Relations、1 Topic、1 Requirement。所有新增记录仍为 CANDIDATE。

T04：25 项有界查询测试通过。T05：既有 importer 对 4 个 pinned packages 的实际内存 SQLite 消费通过，51/51 新增关系查询通过，重复构建字节一致。

剩余边界：rights=HOLD；official HSK membership=UNKNOWN_HOLD；independent external professional acceptance=NOT_PERFORMED；learner outcome validation=NOT_TESTED。未生成持久 SQLite 文件，不是 release。

See: [task-dag.md](task-dag.md), [task-dag.json](task-dag.json), [T03 package build](t03-package-build.md), [T04 query adapter](t04-query-adapter.md), [T05 SQLite consumer](t05-sqlite-consumer.md), [T06 cumulative delivery](t06-cumulative-delivery.md).
