# 暮铃镇 · 数字外观（Win64）

2026-12-28 上海，`D:/dnf`；本组只写 `PolishBuild03/`、`.agents/tmp/polish-build/run-polish03/` 和验收后全新 `Builds/暮铃镇-剑士单机版-时间戳-数字外观` 目录与同名 ZIP、摘要。复用 [第一版构建脚本](../PolishBuild/polish.py)，[本版独立入口](digits.py) 绑定 `PolishJoin03`，不启动 Player，不写用户档。

`prepare run-polish03` 已退出 0。只读父本 `.agents/tmp/p4-battlebuild/run-battle01/Project/`，源码清单摘要 `36b62f7ea68ec0cd3cc7ab41ba2989b2940e45fb23a24c6acdef6eac2b55e37f`，原版包清单 `39e43e19d7d0dcf6b67717db529184fb005e994e2591b7e35822e554afdc5732`。Unity 2022.3.62f3 可用；已核对父本和隔离源码，19 个离线包 6,443 件，已复制私有导入缓存 5,057 件。已试生成说明并预检 6 组共 72 个字形。正式校验将逐项对照 Player 程序集的字形、名称、购买、启用、存档校验、预览及绘制接口。

以下命令均以 `python -B -X utf8 .agents/plans/p4/solo/PolishBuild03/digits.py` 为前缀。先以 `inspect run-polish03 --approved <SHA256SUMS文件摘要>` 检验冻结清单；获龙放行后以 `build run-polish03 --approved <同摘要>` 构建并验证，待 `raw.sha256` 落盘即告知实拍组。`restore run-polish03` 将归档复原到该组 `run-polish03/restore-*/`。同版实拍后经龙确认方可 `publish run-polish03 --approved <同摘要> --qa <polish-film/take-...目录>`。

只读首稿 `.agents/tmp/polish-join03/preview-rzhzoypb/` 清单摘要 `15f4ec8431a1c268ea1c9b41c75f71ac491c9ec5b3141d3c377cf6eeea43460f`，37 件通过预检。其预编译 DLL 内 6 个风格名、72 个源码字形、预览/购买/切换/存档/绘制共 12 个接口调用均通过。此为只读预演，未用预稿启动构建。

token 用量或压缩阈值不可读取，无法精确判断 90%。项目交接由龙汇总。
