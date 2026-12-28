# 暮铃镇 · 第四版实录用 Win64

2026-12-28 上海，`D:/dnf`。独占 `PolishBuild04/` 和 `.agents/tmp/polish-build/run-polish04/`。只读父本 `run-battle01` 的源码、依赖和缓存；未启动 Player。根据协调人新安排，本版用于同源实机采集，**成品 ZIP 由第五版提供**，本版不重复发布。

[构建入口](digits.py) 复用第三版的字形和程序集检查，绑定第四版冻结清单及 `.agents/tmp/polish-film04/` 对应的实拍证据。父本输入 `36b62f7ea68ec0cd3cc7ab41ba2989b2940e45fb23a24c6acdef6eac2b55e37f`；父本包 `39e43e19d7d0dcf6b67717db529184fb005e994e2591b7e35822e554afdc5732`。已核 19 个离线包 6,443 件，独立 Unity 缓存 5,057 件。

`PolishJoin04/SHA256SUMS` 摘要 `08056f034dd792e160fe93874753a74fac0dda55332b0f855010743ad91ff916`，37 件哈希通过。较三版只改 `ArtDigits.cs`，摘要 `654df16e3b772cd56e1079b8332da9ece690252bc5c47d6cf5c9dbaed6aaa617`。合流组预编译程序集的 `Advance()` 检出按 `11 × size / 16` 取整及 3 个调用点。独立项目 1,598 件输入，摘要 `2081ed2a5263c036048d1b6ace94ff77c71cb51c3f8dcfed80cf4721acbf92fc`。

```powershell
python -B -X utf8 .agents/plans/p4/solo/PolishBuild04/digits.py prepare run-polish04
python -B -X utf8 .agents/plans/p4/solo/PolishBuild04/digits.py build run-polish04 --approved 08056f034dd792e160fe93874753a74fac0dda55332b0f855010743ad91ff916
python -B -X utf8 .agents/plans/p4/solo/PolishBuild04/digits.py restore run-polish04
```
