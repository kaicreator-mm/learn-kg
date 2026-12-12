# HSK 1–4 portable V2 — internal research

[Drive archive](https://drive.google.com/file/d/1kersTLLagp0zI8Ku46rk98rfZBcyqe4J/view)

SHA256: `1c5aed6326029970c7f6456a6f4cec9fe37c71df56688786a0e21081e4672ad0`

解压后使用 Python 3.10+，无第三方库、GPU 或外部数据依赖：

```sh
python r5_d1234_portable_v2.py selftest
python r5_d1234_portable_v2.py summary
python r5_d1234_portable_v2.py lookup --form 啊 --level 4
python r5_d1234_portable_v2.py task --level 4 --task 30
python r5_d1234_portable_v2.py fixture-route --id R4C4.T30.D01.FIX01
python r5_d1234_portable_v2.py member-route --id H04.B21Q.P395R11.MEMBER
python r5_d1234_portable_v2.py grammar-list
```

查询 grammar-member、grammar-exercise 可用 --id；施测者视图可用 --facilitator。学习者视图只为展示隔离，非安全访问控制。复习导航不用于正式考试提示。

保留B024基础包38文件，增加已验证的23个四级语法成员46练习、B026词义支持；不含B023未验证资产、五六级数据及原教材音视频。内部研究候选，专业、学习效果、公开发布资格未授予。旧归档不覆盖。
