# R5-D1234 知识与练习双向复习导航

基于 BATCH-024 内部研究归档（manifest SHA-256 `1406832ead90832d7bc82ca73dcad6cf8f5da19a41f55c0f6a875e680dbd4f26`）。

```sh
python r5_d1234_study_routes.py /path/to/extracted-package selftest
python r5_d1234_study_routes.py /path/to/extracted-package fixture --id R5.L1.T01.D01
python r5_d1234_study_routes.py /path/to/extracted-package member --id H04.B21J.V00130.MEMBER
```

fixture 查询实际关联词义及共享词义练习；member 查询直接关联练习、共享知识成员、同形不同身份及四级专项语法练习。
共享知识 ID 与同形明确分开；排序依据共享词义数量，不表示学习难度、因果归因或真实先修关系。
仅用于独立预习、练习后复习；不要在正式评价中显示学习提示。
未关联的四级10项练习保留显式缺口，不用词形相似度制造关系。
原离线包不变，本扩展可单独使用；BATCH-023 未验证内容不纳入。
