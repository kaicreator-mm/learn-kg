# B15 研究筛选与集成交付结果

## 来源核验

- 实际读取：5 篇 PDF
- PDF 总页数：79
- 实际下载字节 SHA256：5/5 与 S01 Drive provider metadata 一致
- 页面文本 SHA256：79/79；pypdf 5.9.0 重复提取一致
- 私有 Drive file ID/path 仅存 owner-local catalog；Git 中不含私有 ID/path、原始 PDF 或全文

## 内容裁决

- P1：日本母语初级汉语学习者语块输出；仅作特定样本的有界关联证据，不作因果推断或跨母语泛化
- P2：现代汉语虚词知识库建设方案；作为知识组织方法参考，复用现有 schema
- P3：「了」习得研究综述；记录误加、遗漏、错序、误代四类偏误；「了1/了2」习得顺序没有定论
- P4：14 套辅助性语法教材讲解模式；仅作可迁移的呈现方法，不代表学习效果或官方 HSK 分级
- P5：任务分解教学；作为通用学习方法，留待 v0.1.3，不进入 HSK 专业包

P3 的两个「了」研究 Claim 已通过现有 `Construction.claim_refs` 绑定到 H04.B02.G14、H04.B02.G19、H04.CORE.G15 三个既有构式（6 个 typed links）。这让构式消费者可从构式直接追到研究 Claim、Locator 和 Source；没有新增 Relation 类型或 schema。

## 包与实际消费验证

- B14 精确基线：6,907 records
- B15 successor：6,919 records / 10,335 typed refs
- 新增：5 Source、5 Locator、5 candidate Claims、1 Topic、1 Requirement
- B14 所有 6,907 条记录语义保留；仅增加上述 6 个明确的「了」研究证据引用，并将内部 Chinese typed-ref 版本重绑定至 B15
- 4 个依赖包合计 6,935 records；38 个 SQL record tables 逐包计数；6,935 行 SQL 计数和 canonical round-trip 检查
- FK violation：0；integrity_check：ok；foreign_keys：enabled；query_only：read-back true；全部连接关闭
- 构建与结构验证重复执行，结果字节一致
- SQLite 仅使用内存数据库，不产生持久 DB；release authority 仍 fail-closed

## 保留的限制

- 正式 HSK 成员资格：UNKNOWN_HOLD
- 来源权利：HOLD
- 独立专业验收：NOT_PERFORMED
- P1/P2/P3/P4 的出版方/同行评审资格按来源分别标注，不能由文件哈希替代
- 不修改 schema/importer，不创建 TaskSpec/Goal，不发布原始 PDF/全文/试题正文
