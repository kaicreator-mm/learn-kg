# B16A — S01 递归库存复用及范围对账

Issue #134；2026-12-03；状态 PARTIAL_CONTENT_QUALIFICATION（库存历史快照已验证，本轮内容处理未完成）。

## 实际核验
读取 Owner Drive [2026-12-02 S01](https://drive.google.com/drive/folders/1hJBZIjRjMxTNDc1GN2VeKyF3hHhH2Vb9) 的 manifest、summary、files、sources、exam-groups 文件，按实际下载字节本地 SHA256 核验。四个数据文件均与 manifest 匹配：
- summary.json 1773 bytes / 7a2406ec4819a50ad9c330420f8b020463ed2dace793fdcf17a6f1513dbbc07d
- files.jsonl 1581127 bytes / 39223126c6e41fd595816da41dd3270717aee919059fed5ccc178f6a937ca9d2
- sources.jsonl 841051 bytes / de94eabcb2065f22dde7d8e72e4d202dfb90f8e797addebd7ca4e46c8018259d
- exam-groups.jsonl 121481 bytes / 0e0c15d8e839762150a0053166d1a405422a9f174c3e893e5702befd51f9e037

README 未下载/核验（非结构化索引输入）。1533 文件记录/1444 源哈希组包括 1 个旧项目交付文件；原始资料 1532 文件记录 / 1443 唯一 provider hash 组。全部 files.source_id 均在 sources 中；195 exam group 路径唯一；195/195 组的文件计数与 files 对账一致。2026-12-03 初始目录盘点的 18 根 PDF、1 ZIP、1 JSON、570 研究 PDF、195 真题目录总数与 S01 一致（不宣称所有子文件当前仍逐字节相同）。

| 类别 | 文件出现次数 | 唯一 provider hash |
| --- | ---: | ---: |
| 根目录标准/指南/数据 | 20 | 18 |
| 研究 | 570 | 570 |
| 历史真题 | 942 | 855 |
| 总计（不含项目成果） | 1532 | 1443 |

真题各等级文件数：1=158, 2=149, 3=149, 4=143, 5=148, 6=195。研究优先级仅为文件名分类：P0=149,P1=164,P2=257；不是研究质量或权威性。先读取 P0 高相关来源，所有研究最终均有内容处理结论。

## 重点异常
三个名为国际中文教育中文水平等级标准、国际中文教育-中文水平等级标准、国际中文教育中文阅读分级标准的 PDF 在 S01 中具有同一 provider SHA256 e451fdf0899d9267bbd122db66e7e75bdd2851ad1e6732e47b6e960290d73a63。应实际读取文件内容确认真实文献身份，不能按文件名当成三个不同标准，也不能自动认定阅读分级标准已具备。

## 使用与剩余工作
S01 已涵盖所有195组历史真题的子文件清单及来源身份，直接复用，不重复做195次目录查询。源文件 provider SHA256 不等于本轮实际下载字节验证；按真实读取批次校验。ZIP 内部清单仍待解析；各 PDF 页/章节、可读性和 B01–B15 实质内容处理对账仍待完成。既有研究5篇、真题3组、能力描述及其他历史成果按 exact provenance 复用，不能把全部文件误报为未读或已处理。优先 HSK1–6，7–9 辅助。语言方法层为副产物。