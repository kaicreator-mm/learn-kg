# v0.1.0 阶段计划（DRAFT）

唯一事实源 GitHub；主线 #1，版本 #2，G01 #3。按 ADS v4.19 思路；下列为候选 DAG，未完成 L1/L2 freeze。

| 门禁 | 依赖 | 交付 | 验收 |
|---|---|---|---|
| G01 | INIT | D1边界、D2初步覆盖、D3/D4分解规则、来源范围对照、CQ与案例需求 | 领域分类与范围一次累计独立审核；不靠数量 |
| G02 | G01 | 每域完整 D2–D4、逐原子来源、案例、关系、反例、适用性与遗留账本 | 按完整模块累计独立审核；修订可集中复审，未通过不晋升 |
| G03 | G02全部范围 | 跨域语义去重、依赖、争议、覆盖缺口、能力问题、L1基线 | 跨域累计审核后 L1 freeze |
| G04 | G03 | L2 本体与数据契约、类型检查、查询语义、推理/评测、迁移策略、版本接口 | L2 独立审核；不得用设计替代专业证据 |
| G05 | G04 | 首个真实贯通切片：来源、命题、图元、关系、双向案例、验证脚本与消费样例 | 实际静态/动态验证、负例、查询与独立验收，才裁定版本发布 |

G01 当前：初始文档完成候选；下一批按公开教材/综述/标准对齐 17 域，形成非均匀 D2/D3/D4 初步清单；审查遗漏、交叉主责与 CQ 可判定性。优先 K01/K02/K03/K04 基础知识校准，K05/K09/K10/K11 作为首个跨域候选切片，但切片不代替全域校准。

验收记录写回对应 Issue/PR，独立 Reviewer 绑定 base/head，P0/P1 阻塞，P2 需明确处置；无真实执行不得标 PASS。仅在需要本地独有环境时派本地 Agent。没有必要为每次中间补充触发独立审核。

未来可能采用 RDF/OWL/SHACL、属性图或其他形式，G04 比较表达力、验证、版本导出及消费需求后决定。不在 G01 强制图数据库、LLM、运行时或开发语言。

## HSK 贯通约束（D007）
G01 并行校准 HSK 范围、官方版本、权利及案例需求；G02 每个通用模块尽可能提供适用的 HSK 实例，不强制不适用领域；G03 检查跨域绑定和泛化边界；G04 设计独立 ID、版本映射与学习证据连接；G05 用可核验的初级 HSK 切片验证知识→任务→观察→状态→决策→评价链。具体规模和等级待 G01 来源校准，不要求首版全量词表。

## D009 G01 体系先行
R1结构库存已建立：通用19/110/475，汉语7/39/173，8组组合能力。下一批优先逐模块D2/D3专业范围检查、D4需求分解、源谱系与CQ交叉覆盖，不以文档数量为进度；G01仍OPEN，不派R1中间审核。G02以后按模块完整深化。

## D010 替代原串行限制（当前执行计划）
原 G04/G05 等待 G03 才开始技术与数据工作的安排不再适用于开发阶段。G01–G03 继续知识范围与专业深化；并行 #4 DB01（最小图契约、运行、查询、验证、导出、权限边界）→ #5 HSK01（真实文本抽取与 staging、逐批语义解析）。G04 正式设计冻结仍依赖 G03 与 DB01/HSK01 实证，G05 发布验收依赖 G04 与专业模块资格；开发并行不降低发布门禁。当前仅 R2 私有 staging，未完成生产服务、完整 SHACL、事实审核或 accepted 晋升。详见 [图数据库设计](../design/graph-database.md) 和 [实际导入](hsk-import-r2.md)。

## D011 过程知识并行建设
G01 扩充 P 视图及学习过程能力问题，G02 按模块填充专业来源、适用条件、反例与实际模式/流程实例；G03 检查 K/H/A/P 主责与知识绑定；DB01 设计声明式过程表与版本依赖，不将运行时状态写回知识库；G05 增加 HSK 连贯学习闭环、失败/反馈/补救/延迟复测、暂停恢复与退出的实际验证。不得仅以静态图规模或模板数量作为验收；不宣称合成流程验证等于教育效果。SQLite 分库为讨论候选，当前 RDF staging 仍保留，另行实施迁移。

## D012 当前增量验收要求
G01：对照F01–F08/E01检查K/H/P/A专业覆盖、遗漏及唯一主责；新增CQ15–CQ26，不按数量强制分解。G02：在原专业模块内按F视图补全D4、证据、反例、活动与组合模板；不新增独立重复域。G03：检查多维目标、对象粒度、状态/资源/交互契约、错误诊断、角色与迁移的组合一致性；E01证据门禁。DB01：SQLite分库设计候选须落实生命周期逻辑表、稳定ID、依赖版本、按需路由、跨库引用检查、真实状态与候选/正式知识隔离；此前RDF staging保留为迁移输入。HSK01：在导入基础上提供语义实体、标准映射、学习对象、任务证据、典型错误候选及跨日实例，不把源块/记录计为已资格化知识。G04：累计审核全部设计契约，G05：实际运行LC01–LC12验证矩阵，独立审核后才裁定发布。详见 [验收矩阵](learning-lifecycle-acceptance.md)。本轮为范围与契约文档更新，未执行迁移/流程实验。

## D013 实施调度基线（当前）
详细节点、依赖与验收由 [Task DAG](task-dag.md) 和 [JSON](task-dag.json) 管理，Issue #6统一调度。此前G01–G05门禁保留；D014文本为唯一事实源，SQLite为可选导入目标，G04冻结；RDF仅作为既有迁移输入，不再扩大专用RDF实现。首批 S01/DB01/SRC01 可并行，不将规划状态冒充完成。后续以实际证据更新调度及issue。

## D013 R2（当前修正候选）
实施按 [Task DAG R2](task-dag.md)、[实施合同](task-execution-contract.md)、[CQ覆盖账本](coverage-ledger.json)。R1审查REWORK_REQUIRED；R3-R已ACCEPT_SCOPED（#6 7211695681）；原计划历史保留。G01专业范围、模块局部资格、G03闭包、G04契约、G05最终独立门禁不变。

## D014 文本优先交付（新增用户约束）
先生成可读知识文件，支持SQLite导入；不生成/分发SQLite数据库文件。文本为权威输入与发布。HSK01改为真实源字段到可读文本对账，不依赖导入器完成；DB02/DB03开发导入及验证工具，V02用已批准文本和内存SQLite实际验证。持久数据库文件验证未获授权则明确HOLD，不宣称物理保证。D014已纳入正式执行DAG。

## D015 已有成果文档化优先
先固化历史决策、已有专业结构、实际导入/保全证据、未完成事项与导航；[事实与缺口账本](documentation-baseline.md)。已执行SRC01私有可读JSONL归档与全量回读，无SQLite文件；仅保全，未完成HSK01或SRC01门禁。G01/DB01/IF01及正式后续依赖不变，R3-R已裁决；以当前DAG为准。

### Foundation KR01 bounded remediation

The R2 candidate lives in [foundation-r2](../../knowledge/v0.1.0/foundation-r2/README.md). Prior foundation is preserved. See current task receipts and the original independent review comment 7213482417; no independent qualification or publication inferred.

### KR01 R3 residual candidate

R2 independent comment 7214381381: K01/K02/K04 ACCEPT_SCOPED; K03 residual P1 R2-RV04-01, K02 nonblocking P2 R2-RV07-01. R3 artifact 4b35b500aaccac4787c6fb68fa950199ac34a760 preserves prior 53 checks, adds 19; exact GitHub replay clean. All four FORMAL-03 candidate receipts bind new shared version; normalized K01/K04 unchanged. Independent residual review and current tuple rebind still required, no full repeated review. Other READY tasks remain eligible under contract; no downstream issued receipt, SRC01 still BLOCKED.

### KR01 closeout

Independent ACCEPT_SCOPED #6 comment 7214923937 / #2 7214924825, exact HEAD 607a21b9133cdc1bbc1cd45cba5d8f7bf5b06c1b. K01–K04 local qualification receipts registered separately, current FORMAL-03 candidate consumption unchanged. KR01 QUALIFICATION_RECEIPTS (8/8 original, two residual closed, P0/P1/P2=0). Local scope only; K01 optional HOLD, rights, G03 closure, CQ/LC, release remain unapproved.

## v0.1.2 HSK 1–3 语义关系交付状态（2026-12-03）

当前执行以 Issue #130 的精确任务 DAG 为准：[v0.1.2 task DAG](v0.1.2/task-dag.md)、[机器可读 DAG](v0.1.2/task-dag.json)、[T06 累计交付报告](v0.1.2/t06-cumulative-delivery.md)。T01–T06 已完成限定范围技术交付：候选盘点、四类关系合同、B16 可读候选包、25 项有界查询测试、现有 importer 的内存 SQLite 实际消费及字节一致重建。当前包为 `0.1.2-hsk-integrated-b16`（7,055 records / 10,591 typed refs；51 新 Relations、51 Claims、32 共享 ConditionSpecs）。

此状态不表示 HSK 专业资格或发布授权：新增记录均为 CANDIDATE；rights=HOLD；official HSK membership=UNKNOWN_HOLD；independent external professional acceptance=NOT_PERFORMED；learner outcome validation=NOT_TESTED。未生成持久 SQLite 文件。后续首先进行 Issue #132 中绑定 exact HEAD/TREE 的累计独立增量复审；在来源/资格/权利有实际新证据前，不扩展到 HSK4–9 或其他具体学科，也不为填充数量增加关系。
