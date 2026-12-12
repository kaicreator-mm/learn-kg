# HSK 1–4 V3 内部研究快照

[Drive archive](https://drive.google.com/file/d/19oxmj8brLDem6gCCAwQUy_WzefcE83YK/view)

SHA256: 73ac750f5cfc83085d15c18bb3698671921dee26442f48eae48be487acf8b42a

解压后使用 Python 3.10+，标准库，无模型/GPU依赖：

```sh
python r5_d1234_portable_v3.py selftest
python r5_d1234_portable_v3.py summary
python r5_d1234_portable_v3.py lookup --form 通知 --level 4
python r5_d1234_portable_v3.py grammar-list
python r5_d1234_portable_v3.py member-route --id H04.B21N.P395R24.MEMBER
```

其余查询与V2兼容。V2全部44文件原字节保留于v2/；统一入口追加B023已恢复四级12成员24练习及B032五成员限定语义投影（4新增研究端点、1替换），不扩大原正式映射。52项语义提案限定通过，专项练习仍研究候选。B031词义练习未纳入此快照，五六级不在交付范围；原教材及发音缺口保留。学习者展示不是访问控制。不得作为正式发布包。
