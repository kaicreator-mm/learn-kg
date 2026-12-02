# B10 — 补齐常用多义词义项与词汇入口

## 本轮交付

基于 B08 的完整快照，实际新增 9 条规范记录：

- `坐` 新增“乘坐交通工具出行”义项，保留原有“使身体处于坐姿”义项。
- `看` 新增“用视觉观看电视节目或影片”义项，保留原有“阅读文字材料”义项。
- `址` 增加 Unicode U+5740 字形身份；只说明它出现在 HSK level-4 词项“地址”中，不声称独立汉字等级成员资格。
- `地址` 增加词项与 `di4 zhi3` 读音，但来源 `word.json` 的词性为 `undefined`，因此 Lexeme、Reading、Claim 均为 HOLD，不创建 Sense，也不作为搭配边端点。

B10 全量快照：6135 records / 8499 typed refs。类型数量：656 HanCharacter、1082 Lexeme、1086 Reading、1086 Sense、72 Construction、2121 Claim、16 Topic、16 Requirement。

## 搭配和词项消费

- 26 组有例句证据的动宾/目标搭配，其中新增 `坐车`、`坐地铁`、`看电视`、`看电影` 四组；共 86 条项目原创例句佐证。
- 4 个已存在的整体词项单独登记：`打电话`、`睡觉`、`上班`、`开车`。不拆成未经证明的单字关系。
- `告诉我地址`保留为 HOLD 待处理，因为“地址”尚无可用 Sense。
- 25 组 B09 语义关系候选全部重绑到 B10 的精确 Sense 引用。

## 实际验证

Importer 实际导入 `chinese@0.1.1-hsk-integrated-b10` 成功；对 `坐`、`看` 的新旧义项、`地址`词项/读音、`址`码点执行 7 项实际 SQL 查询。SQLite integrity、foreign key、query-only、连接关闭均通过。侧车解析 164 个类型化引用；141 个证据记录、8 个来源文件、131 个不同来源指针和 130 个不同例句文本通过验证。

## 资料边界

`word.json` 上游 Drive file ID `1airaI3OX5vpxOb0nwszqMpTCDuztDmUp`，SHA-256 `d192c9cf3c4009334863e9cd2c2c76f2c29e3e80e79224669d85b727d5624f7d`，source index qualification 为 `BYTE_IDENTITY_ONLY`。地址词性字段缺失，未推断为已接受词性。

例句佐证是项目已有教学材料中的出现记录，不等同自然语料词频或官方 HSK 频率排名。Rights HOLD、official HSK membership UNKNOWN_HOLD；未作独立专业验收，不构成版本发布。

## 执行优化反思

本轮优先补充会解锁多个常见搭配的两个多义词用法，而不是大量新增孤立词条；对“地址”保留词形和读音、但因 POS 缺失而 HOLD；对已存在的整体词项不做错误拆分。后续优先把已有 72 个语法构式与这些可验证的词汇槽位/交际任务连接，避免重复建词和扩大低频边界案例。
