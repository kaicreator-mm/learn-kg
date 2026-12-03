# T02 — 最小关系语义与 IF01 endpoint 合同增量

状态：COMPLETED_SCOPED。IF01 v2 与 DB01-FORMAL-02 已完成候选验证；实际 B16 package 消费已由 T05 验收，累计独立增量复审留在 T06。

## 结论

T01 已确认 25 组语义对比和 26 组搭配候选均为 HSK 1–3 的项目候选数据，不是已资格化的 canonical Relation。现有 DB01 Relation/ConditionSpec 字段足够表达本版内容；不改 canonical.schema.json，不改 importer/runtime。

需要的共享合同变更仅为：在 DB01 mapping-contract.json 的 relations 中增加四种 Sense→Sense 端点类型，并将 IF01 版本提升到 v2。领域语义由本目录的 relation-vocabulary.json 约束，不把 HSK 专业含义泛化为通用词典本体。

## 四种新增端点类型

| relation_type | endpoints | pair mode | required context field |
|---|---|---|---|
| antonym_in_dimension | Sense → Sense | 对称，按 stable_id 规范排序，只存一条 | semantic_dimension |
| near_synonym_comparison | Sense → Sense | 对称，按 stable_id 规范排序，只存一条 | comparison_context |
| usage_contrast | Sense → Sense | 对称，按 stable_id 规范排序，只存一条 | contrast_function |
| collocation_component | Sense → Sense | 有序，保留 B10 component 顺序 | collocation_pattern |

所有记录仍使用 schema 固定的 direction=DIRECTED、automatic_inverse=false、automatic_transitive=false。前三类在查询时可匹配两个端点顺序，但不生成逆向记录；搭配只匹配正向顺序。

## 现有类型处理

- scope_topic 继续只表示 SourceMembership→Topic 成员关系。
- necessary_prerequisite 与 recommended_sequence 保留现有端点合同；本批 HSK 证据不支持新增正向边。
- converse_in_context 在 IF01 v1 中只有 Sense→Sense 端点定义，没有语义定义。不能按名称推断其语义。买/卖保留为 usage_contrast，context field 为 CONVERSE_ACTION。

## 有界条件查询

只允许四个上下文字段：semantic_dimension、comparison_context、contrast_function、collocation_pattern。每个 ConditionSpec 使用一个或多个 EQ clause，combination=ALL，unknown=HOLD。没有数值范围、表达式、规则链或递归推理。

- 缺少必要上下文：HOLD_MISSING_CONTEXT。
- 字段值不匹配：NOT_APPLICABLE。
- 精确匹配：CANDIDATE_CONTEXT_MATCH（不提升资格状态）。
- 来源冲突：HOLD_CONFLICT。
- 错误端点种类：REJECT_INVALID_ENDPOINT。

## 证据与来源

每个新 Relation 至少有一个新建 H03 Claim。Claim/Relation/ConditionSpec 的 provenance 直接保留 B10 sidecar 的 SHA256 与 JSON pointer，并保留 sidecar 中每个原始项目例句的 source_path、source_sha256 和 JSON pointer。H03 没有现成 Locator；不为项目原创文件制造虚假 Locator。

## 必要回归

1. DB01 mapping contract 结构验证，确认 relation type 数从 12 增至 16；不改 schema 和 importer。
2. 新增 DB01-FORMAL-02 delta receipt，继承 DB01-FORMAL-01，避免覆盖历史收据。
3. IF01 verifier 绑定 DB01-FORMAL-02，接口版本提升至 learn-kg-if01-2，生成新的 interface-contract 和 validation-receipt。
4. 新增 v0.1.2 针对性关系合同验证，后续由 T03/T04 使用；不重复 90 个 reference path 的历史完整矩阵。
5. 所有验证完成前，T02 不标记为完成；接口仍是 candidate，不是 G04 freeze。


## 实际验证结果

- DB01-FORMAL-02：4 个新增 Sense→Sense 端点类型；mapping contract 结构验证通过；canonical schema 与 importer 未修改。
- IF01-FORMAL-02：interface version learn-kg-if01-2；16 个 endpoint type；90 个引用字段路径；40 条正向合成记录、107 个 typed refs、17 个负向拒绝案例。
- v0.1.2 relation contract verifier：PASS_SCOPED；2 个对称查找、1 个有序查找、12 个条件测试。缺失上下文 HOLD，值不匹配 NOT_APPLICABLE，匹配仍为 CANDIDATE。
- 实际 v0.1.2 B16 package import 与 SQLite consumer 已由 T05 完成限定验收；独立复审、专业资格和学习者效果仍未完成。
