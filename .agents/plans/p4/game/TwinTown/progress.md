# TwinTown · 双职三案城镇移植

2026-12-28 上海，`D:/dnf`，`master`。实物 `.agents/tmp/p4-game-twintown/merge-m3pygf0l/{Walk,Solo}/Project`。仅离线源码，未启动 Unity 或 Player，未改既有成品、角色存档、上游和巡检。双职实拍与真实操作尚待同版验收。

| 入口 | [EchoJoin](../EchoJoin/progress.md) 父本与回退（各 2,065 项） | 三案移植（各 2,077 项） |
|---|---|---|
| 开发 Walk | `d0f3c5619f6aa0e39d10aa84796bf20956319de7adc4d67c8d5f3041d95dd501` | [4d97a42401bd3d0fd87dc372901b2346ed2e71501a73ecd33bf331a93851b68f](Walk/candidate.sha256) |
| 单机 Solo | `986ced499d90ae36a9f04369e3b904988d4051d0c9f243b342fc519e554cdbc4` | [f74c4cb07721a084712034b713798241282711a850b43cd92f37afe3e3e2b82f](Solo/candidate.sha256) |

`port.py` 锁定 [TownJoin 二稿](../../solo/TownJoin/progress.md) 29 件 `795a805c…` 和剑士原 17 件清单 `adf9383d…`。两树各替换 17 件，新增 6 个脚本及对应元数据。9 个与剑士基准不同的文件从各自双职原本选择性移植。`TownStyleCaption` 供风格页、纸墨与战徽提示共用，五景存档和三种界面的本次切换分开。地图标题、图例、镇景 Mod 与返回键分别在横坐标 164–439、453–705、718–910、928–1109。保留双职名册、试衣镜、六组任务、J/K 双入口、灯会、狩猎与回响修正；战斗、练习、渡船、候钟埠和组队不走通用城镇菜单皮肤。开发本保留大厅与寄售，单机仍关闭对应入口。两树的 [25 项入口差异](entry.sha256) 与原版文件范围相同。

`replay.py` 两套清单和上游复核通过，四程序集分别 1、382、49、10 源，各四条已有 CS0169。每份候选用独立 `before/` 中原 17 件还原到同层 `rollback/Project`，新增 12 件不列入原清单，实体读回两份父本的全部摘要一致。`check.py` 对同版 Solo 运行原版 TwinBuild 增量与入口检查、Win15Ready 资源检查，1,060 个 GUID、199 张 PNG、116 WAV、五景、双职图集和场景关联符合原清单加 6 个 GUID。未将旧菜单驱动或旧包实拍记为新版结果。

```powershell
python -B -X utf8 .agents/plans/p4/game/TwinTown/replay.py
python -B -X utf8 .agents/plans/p4/game/TwinTown/check.py .agents/tmp/p4-game-twintown/merge-m3pygf0l
python -B -X utf8 .agents/plans/p4/game/TwinTown/replay.py --undo .agents/tmp/p4-game-twintown/merge-m3pygf0l
```

默认读取 `.agents/tmp/p4-game-echojoin/merge-w5n0bz4i/`。可用 `--source` 指向拥有相同 `Walk`、`Solo` 清单和项目的另一份只读复建。每次输出另建目录；第二、三条复核或再次独立回退时使用要验收的合流目录。交 [TwinBuild](../../solo/TwinBuild/progress.md) 以 Solo 目录和表内清单指纹进行独立构建预检，再验两职业名册、城镇切换、六组任务、两排快捷入口、寄售封口及终局。

token 用量或压缩阈值不可读取，无法精确判断 90%。此页为独占区阶段交接。
