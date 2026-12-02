# B15 — HSK 1–3 定向研究论文筛选

B15 实际下载并阅读五篇预选研究论文，完成文件字节哈希与 Drive S01 provider metadata 对账，并对 79 个 PDF 页面生成可重复的 pypdf 5.9.0 文本哈希。

## 内容分层

- P1：日本母语初级汉语学习者口语语块输出；仅作为特定群体的有界关联证据。
- P2：现代汉语虚词知识库建设方案；只复用其知识组织建议，不增加 schema/importer。
- P3：「了」习得研究综述；记录四类偏误及「了1/了2」习得顺序尚无定论。
- P4：14 套辅助性语法教材的讲解模式；仅作为可迁移的语法呈现方法。
- P5：任务分解教学；保持在通用学习知识边界之外，暂缓至 v0.1.3，不进入 HSK 包。

## 交付与验证

- B14 精确基线 6,907 条记录完整保留；B15 增加 12 条记录，合计 6,919 条 / 10,335 个 typed refs。
- 新增 5 个 Source、5 个 Locator、5 个候选研究 Claim、1 个 Topic 和 1 个 Requirement。
- P3 的两个「了」研究 Claim 通过既有 `Construction.claim_refs` 关联到三个既有「了」构式，共 6 个 typed links；没有新增 Relation 类型。
- 实际 importer + SQLite in-memory 消费验证：四个依赖包共 6,935 条记录；38 个记录表逐包计数；6,935 条 SQL 记录计数与 round-trip 检查；FK violation 0；integrity_check=ok；query_only 读回 true；连接关闭验证通过。
- 构建与结构验证重复运行，输出字节一致。无持久 SQLite 文件。

所有研究 Claim 保持 CANDIDATE；Source/Locator 的 rights 和 qualification 保持 HOLD。五篇预选文献不构成系统综述。没有创建 TaskSpec、Goal、学习者成就、评分阈值或官方 HSK 成员资格。

私有 Drive file ID/path 仅保存在 owner-local Source-Index 的 source-catalog-private.json，不提交 GitHub；公开 source evidence 不包含 Drive file ID/path。原始 PDF 不包含在仓库或归档内。
