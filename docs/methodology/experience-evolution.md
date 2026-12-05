# 经验提炼与方法论维护

## 三类资产
1. 实践经验：保留真实案例、失败现象、原始证据、原因、改进、验证、限制及待解决项。记录在相关版本，不能脱离历史事实。
2. 方法论：抽取可重复使用的决策原则、处理步骤、输入输出、验收及适用边界；统一维护在 main 的本目录。只对方法做抽象，不把特定词条、批次、目录、数据类型硬编码进通用方法。
3. 执行实现：在实际构建器中应用适用方法。高频且已验证的机械检查可自动化；专业判断仍依据证据。无需先引入新的经验数据库或进化引擎。

## 每批处理
开始前阅读适用方法，结束后检查实际结果是否产生新的、可迁移的认识。已有方法有效时仅记录本批采用或有价值的验证证据；无新发现不制造经验。发现失败，定位原因后提出有界修订，并用真实后继任务验证。经新学科验证后才扩大跨学科适用性；未验证的迁移保持建议身份。

经验提炼至少具备：问题和来源证据、原因、可执行方法、适用条件、验证方式、反例或限制（必要时）、当前证据状态。修订方法时写明为何变化及受影响范围。版本分支保留引用的方法 commit，避免移动引用改变历史验收含义；本目录为唯一项目级方法入口。

## 既有经验到方法的追踪

原始记录：[B21AL 经验库 KCE-001–010](https://github.com/kaicreator-mm/learn-kg/blob/f294cc6eafa5525c017f1f691ec48b639bff3e8c/docs/design/knowledge-construction-experience.json)；[B21AL 交付](https://github.com/kaicreator-mm/learn-kg/issues/134#issuecomment-7432989051)；[B21AL 实际导入收据](https://github.com/kaicreator-mm/learn-kg/blob/f294cc6eafa5525c017f1f691ec48b639bff3e8c/docs/implementation/v0.1.1/full-source/b21al-import-receipt.json)。

| 经验 | 抽取方法 | 证据边界 |
|---|---|---|
| KCE-001 来源重复 | M01 内容身份与来源归属分离 | 来源对账实践；不证明专业事实 |
| KCE-002 映射覆盖不等于完整 | M02/M06 多维覆盖 | HSK 实际账本 |
| KCE-003 同形错误义项 | M03/L01/L03 语义身份及端点 | 名词“结果”仍待补齐 |
| KCE-004 角色筛选消歧 | M03/L03 先按角色筛选 | B21AL 形成习惯实际查询通过 |
| KCE-005 对称端点顺序 | M04 关系方向与表示 | B21AH 修正后实际查询；仅适用对称关系 |
| KCE-006 端点不足 | M03/M04 需求驱动补齐 | B21AK 三项缺失名词义关系实际通过 |
| KCE-007 临时状态丢失 | M07 可恢复交付 | 历史恢复经验；每个新快照单独核验 |
| KCE-008 观察与解释混淆 | M01/M02/M06 证据分层 | B19D 原PDF视觉及字节未独立验证 |
| KCE-009 原标签与用法 | M01/M02/L02/L04 原貌和规范语义分离 | 原始行及候选校验，非全面专业核定 |
| KCE-010 结构与学习成效混淆 | M05/M06 分层验收 | 导入与关系查询有证据，学习成效待验证 |

当前方法建立在 HSK 实践上，部分方法为基于经验提炼的通用设计原则，并非已经在全部语言和学科证实。后续扩展需按 M08 通过实际任务检验。保持 HSK 为当前唯一具体学科。

## B21AM 方法增量
[KCE-003 后继验证与 KCE-011](https://github.com/kaicreator-mm/learn-kg/blob/3014345f67d460ad20e9eb5f2f3f38c725943bdc/docs/design/knowledge-construction-experience.json)：区分成员覆盖和已有语义深化；通过不同读音来源成员隔离以及同读音复用既有身份的真实导入验证。新增90个来源成员但91个义项，错误义项两次NO_MATCH。更新 M03、L02，其他方法不重写；专业及跨学科验证仍待完成。

## B21AN 方法增量
[KCE-012](https://github.com/kaicreator-mm/learn-kg/blob/f5de3c55dc205bf7cf2c19236f48f883c6b07f5e/docs/design/knowledge-construction-experience.json)：按知识语义类型选择表达及验证方式，区分文本用法框架、普通搭配和正式关系。77个框架类义项的154个片段与64个其他义项的128个搭配示例实际SQL读回验证。更新M02/L03；不声称已验证新构式、语法执行或跨学科消费。

## B21AO 方法增量
[KCE-013](https://github.com/kaicreator-mm/learn-kg/blob/a0f3f8a9d49597348bd859474a588577416b43bd/docs/design/knowledge-construction-experience.json)：区分来源身份、原始表示、规范表示与项目解释；117个来源成员原始字段与前序一致，7个编号、6个缺失原词性、4个同形异音成员关联实际通过。更新M01/L01；不以编号或词形机械决定语义身份，不声称专业或跨学科验证。

## B21AP 方法复用
[KCE-013 后继验证](https://github.com/kaicreator-mm/learn-kg/blob/630f280cf6044964d290f5bc3c42f5fbd30faede/docs/design/knowledge-construction-experience.json)：141条原始来源记录不变；四项来源词性与项目候选分类差异及一项原词性缺失分别标注并实际回读。HSK1–4来源成员映射完成，但分类争议和专业核定仍未结束。补充M01边界，不重复新增经验编号。

## B19E–B19G 方法增量

来源证据及候选方法：[B19E](https://github.com/kaicreator-mm/learn-kg/blob/763cd02c7e014f1a40950a40d2905ceea026688e/docs/implementation/v0.1.1/full-source/b19e-learning-method-candidates.md)、[B19F](https://github.com/kaicreator-mm/learn-kg/blob/31077d5eaee60346cd3b391d40e57ceb4bb49c1d/docs/implementation/v0.1.1/full-source/b19f-learning-method-candidates.md)、[B19G](https://github.com/kaicreator-mm/learn-kg/blob/e86d2b294b87f0964c4534f8599c00e996af628f/docs/implementation/v0.1.1/full-source/b19g-learning-method-candidates.md)；[累计经验](https://github.com/kaicreator-mm/learn-kg/blob/e86d2b294b87f0964c4534f8599c00e996af628f/docs/design/knowledge-construction-experience.json)。

六份研究原PDF实际下载字节与Drive SHA256一致，70条有界研究主张及对应来源链实际导入并读回；其中4条统计描述或口径差异保持HOLD。提炼并补足 M04/M05/L04：必备要求与个人目标分离，分类、先修、关联与任务能力映射分离，参与、输出、掌握证据分离，失败归因与针对性反馈复测。复用 KCE-001/008/010/012，不增加重复经验编号。已验证的是来源知识及实际导入，不是实际学习任务或干预效果；图表未独立目视核验，不能将候选方法、样本相关性或模型估计直接定为确定性学习规则。保留现有通用方法结构和实施边界。

## B19H 方法增量

[来源研究及学习方法候选](https://github.com/kaicreator-mm/learn-kg/blob/edb57d8f5cfd2330f0a7f88c31bca0cb79e3f646/docs/implementation/v0.1.1/full-source/b19h-learning-method-candidates.md)；[经验库](https://github.com/kaicreator-mm/learn-kg/blob/edb57d8f5cfd2330f0a7f88c31bca0cb79e3f646/docs/design/knowledge-construction-experience.json)；[实际导入收据](https://github.com/kaicreator-mm/learn-kg/blob/edb57d8f5cfd2330f0a7f88c31bca0cb79e3f646/docs/implementation/v0.1.1/full-source/b19h-import-receipt.json)。两份PDF字节与Drive哈希一致，24条有界研究主张及证据链实际导入读回，5400成员账本不变。复用KCE-001/008/010/012，完善M02/M05/L01/L04：区分规范知识、情境实现与实际证据；保留原始材料身份与核心语义，按真实学习目标派生表达及适度调整难度。验证层次和方法不强制新增数据模式。研究理论、教学建议与专业语音规则、真实语音评分、材料改编效果分别评价；尚无学员实际任务或跨学科验证。排除同文件中无关论文摘要；未独立目视核对图表。

## B19I、B19J 后继方法及经验

[B19I 正式版本交付](https://github.com/kaicreator-mm/learn-kg/commit/8c821b341d69511f6af44b529197f596c0d445ba)：两条构式及三个汉字的实际 SQLite 读回，五个受控任务和20项合成响应验证通过；实际学习效果尚未验证。前次发布阻塞已解决。

[B19J 实际观察及经验](https://github.com/kaicreator-mm/learn-kg/blob/1b79f8b5ced5685cb62714696cb08243ae7d9bf0/docs/design/knowledge-construction-experience.json)：全活动包来源对账发现B15/P4与B19I的语法教材论文为同一字节身份；已有62条来源记录实为61种文件身份。新辅助词表word.json的SHA256独立核验，11094条原始来源成员首次SQLite全量读回，5400主词表账本保持不变；跨表匹配仅是形式与规范化拼音对照，未建立语义等价或等级迁移。KCE-001/002/013/007补充经验，完善M01/M06/M07/L01。首导入收据的原始源哈希字段错误复用配置哈希，知识及来源记录实际身份正确；后继修复已经完成：[B19J 知识交付](https://github.com/kaicreator-mm/learn-kg/commit/c25e31297a5503d43d672350a80f6f0eb891bcd5)；[经验闭环](https://github.com/kaicreator-mm/learn-kg/commit/1e386bd5cff18cae41641a337abf51c650e02cfc)。原始输入及配置哈希分别核对，两次修正后实际构建完全一致，知识清单未变；Drive完整回读后首次解压超时中断，重新解压至新目录并逐项校验146文件、90来源证据通过。S01固定历史库存与活动来源全量对账：1443种原始文件身份、62种活动来源字节身份全部匹配（根目录14/18、研究26/570、真题22/855）；身份匹配不等于全内容已提取，未匹配亦不证明未读。M01补充库存与来源证据对账，后续先查旧知识来源指针再选择高价值资料；无需新建库存系统。保持13项经验，不新增重复编号。


## M09 考纲/课程标准与教材驱动的覆盖规划（Owner 2026-12-05）

适用于新学科启动及既有图谱补齐；本条为基于 #134 实际来源对账与成员/语义分离经验的规划方法，尚未经过新学科验证。采用自顶向下定义覆盖，自底向上实际提取，双向对账。不是按书籍数量、记录数量或论文数量决定完成。

1. 启动先确定目标学习者、课程/考试体系、版本、能力层级及范围。获取官方考纲、能力/课程标准、官方推荐或权威对标教材、目录及配套教师/练习资源；无正式考纲的领域以课程标准、职业能力标准或代表性课程体系替代。对每项保留发布者、版次、日期、URL、合法获取状态、文件哈希、页/章节定位。下载可合法取得的完整材料；未获取全文不记为已阅读，商业教材不默认可免费下载或再发布。
2. 分别建立规范要求矩阵（能力/知识/任务及其分母）与教学单元矩阵（教材章课、语言点、例证、练习、先修、进阶）。教材不是规范本身；分版保存，避免旧版等级自动迁移。先形成有来源的分母与关键教学路径，再生成/细化实施 Task DAG；可先建获取/索引准备 DAG，缺源记录而非猜测。其他规范、工具书、真实试题、研究用于补齐和核验，不得改变官方要求的身份。
3. 按等级 × 知识类别 × 典型任务形成有界交付批次；优先基础、高频、先修与真实学习消费，已获取的切片可滚动实施。先修关系须有证据，不以教材顺序机械等同逻辑依赖。分开知识图谱、课程组织、能力评价及学习方法。
4. 双向映射已有知识与要求；状态至少区分未取得、已取得未处理、部分语义覆盖、已覆盖待专业核定、已核定、实际消费已验证、HOLD。逐项列缺口及补充任务，不重复已有效证据。来源覆盖/要求覆盖/教学深度/专业正确性/实际消费分别结账；不得以匹配词形、文件哈希或SQL成功代替语义与教学验收。最终交付仍按原承诺范围对账。
5. 经验保留实际证据及局限，复用 KCE-001/002/010/013；在真实后继交付与其他学科检验本方法后再扩展适用性。不要求新增运行时、复杂图谱管理系统或审核层级。

#134 直接证据：[B19J正式收束](https://github.com/kaicreator-mm/learn-kg/issues/134#issuecomment-7437603526)：62种活动来源字节身份对历史库存匹配，基础14/18、研究26/570、真题22/855；新版考纲与等级标准等仍待核对历史直接来源指针。不能推断未匹配=未读，也不能推断匹配=全知识覆盖。当前引入考纲/教材优先级是为改善规划与调度，并非证明已补齐知识。保持 HSK 1–6 主、7–9 辅，不提前开启其他学科或版本。

**B19K 实践证据：** [R3 主 DAG、目标矩阵及知识交付](https://github.com/kaicreator-mm/learn-kg/commit/a0ab35079b22117e280f9aea94ccd42f2aabe547)。实际读取完整版考纲PDF5–47页，136任务标题与B17一致、589条能力描述取得定位；旧活动包63项，补齐73个UNMAPPED成员并实际SQLite读回136/136，两次构建一致。简版11000词汇及4288汉字行实际重验一致，语法表当前解析失败；GF0025官方文件与三个Drive异名文件字节一致、260页扫描正文待提取。新版教材仅目录已核验，未取得全文，不生成虚构章课。R3保留21个既有主节点，加入六级目标工作包与基于实际章节的任务生成规则；阶段可用切片继续，不重做历史成果。KCE-001/002/010/012更新，保留13项经验；验证的是目标分母与实际来源登记及恢复，不是完整语义、教材覆盖或学习者成效。与通用方法的学科启动原则和语言方法统一使用。
