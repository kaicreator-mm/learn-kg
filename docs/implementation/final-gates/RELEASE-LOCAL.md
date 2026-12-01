# Learn-KG v0.1.0 — Owner A 本地交付版

本版实际交付知识图谱，而不是学习应用。独立 G05 #125 comment7315016803 已通过，G05 正式登记在 version/v0.1.0@93593ac23e2d44b4a860ea503cd710131193bf6f。仅方案 A 的公共学习知识 + HSK 有限工程与只读参考。原始四项 P1 范围内关闭；其他学科、真实听说、实际学习效果、生产测评与正式 HSK 成员资格仍明确延期或 HOLD，原始全 CQ/LC 0/26、0/12 不伪造 PASS。

## 交付文件
learn-kg-v0.1.0-owner-a-local.zip，642042 bytes、41个文件，SHA256 a1a4af105a6634dfbdcb28be5f1be7359eeed11ecd4a5a4e859e4e473c157eeb。547规范知识、1440参考记录、73个有限文字任务、1521类型关系、两条带来源署名音频。包括 JSONL/JSON/Markdown、schema、内存导入器、只读消费入口、版本与验收清单。无需持久 SQLite；Python 3.12.3 / SQLite3.45.1 已验证，现有 importer 依赖 jsonschema。解压后查看 core-usage.md、delivery-version.json。使用 reader.py --request request.json（subject HSK, mode RESTRICTED_RESEARCH, op task/record/reference/pair, exact typed ref；pair 另需 consumer），或直接阅读 JSONL。非生产评分引擎、非一般可执行流程。

实际 Gateway transfer job_01M8S1X24J00RS676TM1ZN6MR8 成功，artifact fil_01M8S1X7B300V0Z9QX62648NJT 哈希一致，业主通过对话收到约24小时有效下载链接；用户实际保存未确认。ZIP 不上传公开 GitHub Release，临时传输链接不写入仓库，不在 aliyun-sg 持久保存。原始表达仅在实际拥有权利的范围内供本地使用，第三方摘要为限定本地参考，未获得公开再分发许可。两条原始 Ogg 保留 Wei Gao, Vion Nicolas — The Shtooka Project, 29 October 2006 署名及 CC BY 2.0 France https://creativecommons.org/licenses/by/2.0/fr/ 与实际来源。没有原始私有 HSK 数据、其他学科包或持久 DB。正式发布裁决为 OWNER_LOCAL_ONLY，不是公开开源授权。

## 版本与恢复
源码版本保留在 version/v0.1.0 的非强制更新历史和 source-only tag v0.1.0-owner-a-local；实际构建快照固定为 60679a0f43b5faf6658b08e70bd5196051124068 / bd5230f3ae96995123514838155918ae0eaed6fa。恢复脚本 recover_local.py 从该快照及真实 GitHub comment JSON（id,body,html_url）重建，不需要跳板机保留任何临时目录。实际从独立验收快照副本重建成功 job_01M8S22Z5N00C3J975XM02400M，恢复 ZIP 字节哈希完全一致。历史 G04 验证的隔离文本 manifest 恢复仍有效；不是生产系统或历史公开发行版回滚。任何重新分发或新许可需要真实权利，不以 tag 或技术验收推导。使用同环境 Python3.12.3、jsonschema 与原 ZIP 压缩实现恢复；不同压缩环境若 ZIP 哈希不一致，不得声称恢复为完全相同字节。

获取 exact #125 源码（GitHub checkout 60679a0f43b5faf6658b08e70bd5196051124068 或该 commit 的 tarball 解压）。用 gh api repos/kaicreator-mm/learn-kg/issues/comments/ID --jq '{id,body,html_url}' 保存实际收据：
owner118.json=7309878492, review106.json=7292602989, review117.json=7309583676, review119.json=7310486819, review120.json=7310852303, review121.json=7311525991, review122.json=7312143276, review50.json=7253164193；另以 review-ID.json 保存 7255329421、7256961676、7257796775、7262122992、7274717843、7279238059、7280866050、7281986884、7282656735、7283061156。
python3 recover_local.py --source /path/to/exact-125-checkout --receipts /path/to/receipt-jsons --output /path/to/empty-dir
脚本使用临时副本，不修改原始冻结源码，核验历史关键哈希和完整最终 ZIP SHA。若恢复失败则保留旧包，不替换。release-manifest.json 是最终版本与本地使用边界，REL01 receipt 仅批准上述实际文件，未扩大现行许可。
