# B09/B10 研究侧车文件完整性修复

日期：2026-12-03

## 发现

在 v0.1.2 前置检查中发现，GitHub 分支中 B09/B10 的六个支持文件曾通过受限内容传输写入，文件内容被截断。受影响文件：

- B09：`semantic-b09/build.py`、`semantic-b09/semantic-relations.json`、`semantic-b09/collocations.json`
- B10：`basic-b10/build.py`、`basic-b10/semantic-relations.json`、`basic-b10/collocations.json`

这些文件属于非规范研究侧车，不是 v0.1.1 B15 canonical package 的输入，因此没有改变 REL01 已验收的 6,919-record package；但它们不能作为 v0.1.2 的可靠输入，必须修复。

## 恢复来源与完整性

从 Owner Drive 原始归档恢复，并逐文件与归档字节比较：

- B09 archive SHA256：`858e1a7a11e38b250933318352aac2220dfb7b8596addcc394df911beac168aa`
- B10 archive SHA256：`40c3d7aef8bf54368e72ec78005e19d6cb675ce3a9ed7c60962c2731cf73a869`
- 六个受影响文件均与归档逐字节一致；两个归档中的所有文件均无差异。
- B09/B10 四个 JSON 侧车现在均可完整解析。

## 修复后的有效证据

- B09：25 个语义关系候选（11 antonym、7 near-synonym、7 usage contrast），22 个搭配候选。
- B10：25 个语义关系候选已重绑到 B10 Sense refs；26 个搭配候选、86 条搭配例句佐证、4 个新增搭配、4 个整体词项、1 个 HOLD 搭配。
- B10 侧车验证：141 条证据记录、8 个来源文件、131 个不同来源指针、130 个不同例句文本；164 个 typed sidecar refs 已验证。
- B10 successor verifier 实际运行通过。
- B10 侧车中的 25 组关系端点和 26 组搭配组件全部按稳定 ID 解析到 v0.1.1 B15 package；缺失引用 0。
- 8 个来源文件 SHA256 与 sidecar 声明完全一致。

## 边界

这些仍是候选侧车，不是 canonical Relation 记录。IF01 目前只登记既有关系类型；B09/B10 不曾扩展 relation vocabulary。B09/B10 语义候选尚未取得专业接受，不能因恢复文件而自动准入。

B09 原始 verifier 未在本次运行：当前 GitHub 分支没有完整 B08 baseline package；B10 successor verifier 已使用仓库内完整 B10 snapshot 成功验证 B09 的重绑定候选。后续 v0.1.2 直接以已验证的 B10 successor sidecars 为输入，不重扫原始 B09 数据。

本修复不修改 v0.1.1 Chinese package、schema、IF01、importer 或 runtime；不改变 REL01 的候选交付裁决。这是修复受影响交付文件，不是新增审核 gate。
