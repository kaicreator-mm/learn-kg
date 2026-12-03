# T05 — 现有 importer 与内存 SQLite 实际消费

状态：COMPLETED_SCOPED。实际消费对象是 `0.1.2-hsk-integrated-b16`，不是旧的、manifest 不符合 DB01 Schema 的 R01 产物。

## 实际消费结果

- 使用既有 `tools/knowledge_import/importer.py`，未修改 DB01 schema/importer/runtime。
- 显式 `research` 模式导入 3 个 pinned evidence dependencies 与 1 个 Chinese package，共 4 个包。
- 仅使用内存 SQLite；4 个连接均 `integrity_check=ok`、`foreign_keys=ON`、`query_only=ON`、0 FK violation，database path 均为空，所有连接关闭。
- Chinese package：7,055 records、10,591 typed refs、10,329 local ref targets、262 external dependency refs。
- 关系数据：296 Relations、2,209 Claims、32 ConditionSpecs；本版 51 条新增关系及其 51 条 Claim 均保持 CANDIDATE。

## 查询见证

- 51/51 新增关系从 SQLite 读取后正向查询成功。
- 25 次对称关系反向查询成功；26 次有序搭配反向查询正确返回 NO_MATCH。
- 4 类代表关系分别验证上下文不匹配、缺失和未知；结果分别为 NOT_APPLICABLE、HOLD_MISSING_CONTEXT 和 HOLD。
- 错误端点、未解析 Sense、未支持关系类型被拒绝；held competitor 阻止 FOUND；共享 ConditionSpec 中的冲突 Claim 返回 HOLD_CONFLICT。
- 51 个 ConditionSpec→Claim 引用全部验证；查询未修改数据库（total_changes delta=0）。
- 二次执行 builder + verifier 后，包及构建/结构验证结果字节一致。

## 边界

这是候选研究模式的导入与查询消费验收，不是发布授权或专业资格。rights=HOLD；official HSK membership=UNKNOWN_HOLD；independent external professional acceptance=NOT_PERFORMED；learner outcome validation=NOT_TESTED。无持久 SQLite 文件，无 release 标签。
