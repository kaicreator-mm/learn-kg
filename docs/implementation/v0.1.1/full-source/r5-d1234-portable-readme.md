# HSK 1–4 内部研究查询包（R5 / BATCH-022 内容基线）
 
Drive: [内部研究归档](https://drive.google.com/file/d/1UlpzH8JEbFKM5aWaqvpfi4sRdDF1YWBu/view)

SHA-256: `aa6df7ccc03af17c8f4fdf9cfb2c8e0523a88edabd3d3d973ff9805d5cfb0fca`

解压至独立目录，以 Python 3.10+ 运行（无需第三方依赖、GPU、网络或原始教材）：

```sh
python r5_d1234_portable.py selftest
python r5_d1234_portable.py summary
python r5_d1234_portable.py lookup --form 啊 --level 4
python r5_d1234_portable.py task --level 3 --task 1
python r5_d1234_portable.py grammar-list
python r5_d1234_portable.py grammar-member --id H04.B17B.G001.MEMBER
python r5_d1234_portable.py grammar-exercise --id R5.L4.G001.CONTRAST.E1
```

施测者可使用 --facilitator 查看参考答案。学习者视图仅为展示隔离，不是访问控制。
此包保留 10 项能力练习修正及四级 112 项专项语法练习，未包括未验证的 BATCH-023 语法候选。
全部内容仅为内部研究候选，保留专业核定与来源缺口；不授予正式等级资格或公开发布权利。
