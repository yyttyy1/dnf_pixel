# WalkJoin · 双职业剑士行走比例

2026-12-27 上海，`D:/dnf`。依用户最终范围，仅换人物比例。双职开发副本 `.agents/tmp/p4-game-walkjoin/merge-6uaqzqcb/Walk/Project` 共 2,065 项、1,054 个唯一 GUID；[清单](candidate.sha256) SHA-256 `7a0430658ed83edd2faee68b3c67015d103378004f3298741388b78ca8acf0b7`。这是离线开发副本，未启动 Unity 或 Player，未操作原候选、成品或用户存档。

[对照图](proportions.png)：上为原 Summit，中为修正比例，下为修正后「赤枫行」。直接读取图集和染色数据，同倍率、同脚点合成。空手站街高 108 源像素，步行 106–110。行走速度、镜头、召唤师、战斗、存档和所有游戏源码均逐字节保持 Summit。

- [父本 Extend15/Summit](../Extend15/Summit/candidate.sha256) `89b72fa0e651c57fef5fc880bf634e92c5e385d0810826e3b7216fbdd3aa9772`，2,065 项。与五景 `c86bbd65…` 1,557 项逐文件核实，原 `j51/town` 7 项同源。新图与 [WalkArt 定稿](../../solo/WalkArt/SHA256SUMS) 7 项相同。
- [增量](delta.sha256) 共九件：图集索引、六页 PNG 及 [P34 原工具](../../prep/P34/cloth.py) 重烘焙的剑士城镇染色索引和内容。染色格号依赖该版图集，九件须成组使用；按旧 `town` 图集摘要制作的外部局部补丁需匹配新摘要。五景单职业原本无这两份染色数据。
- [像素检查](pixels.txt)：3,625 格、595 组衣料、222,975 个染点，与六肤色原像素相符。290 有效动作 × 6 肤色 × 2 袖口全部有可见染色、透明度一致，头脸上 49 行与对应肤色 J56 站姿或右向逐像素相符。
- [四程序集](groups.json) 通过，仅有四条原有 CS0169。用合成档走 [换装和移动](wardrobe.txt)，每职业 841 次 10 ms 采样，步行、跑步、转向、停步的动作、位置、镜头与原版一致，召唤师同时对照各图层编号。两职业 [菜单与手记入口](links.txt) 585 项、[手记](pace.txt) 4,898 项均与父本一致。见 [摘要比对](verified.txt)。这些是托管录制与图集检查，实机和真人仍待另验。

从工程根用 `python -B -X utf8 .agents/plans/p4/game/WalkJoin/` 后接下列脚本名（路径直接相连）和参数。输出一律在 `.agents/tmp/p4-game-walkjoin/` 独立新目录：

1. `layer.py replay <Summit的Project>` 只用本次归档复建；`layer.py undo <Walk的Project>` 从九件原件回退。实测 `replay-0_11tl_x/Walk` 与新清单一致，`undo-6_bgf8gf/Summit` 与父清单一致，均按实际文件全量核对。`layer.py merge` 可从本机两份只读父本和 WalkArt 重新烘焙，再执行完整往返。
2. `verify.py` 先录父本，`verify.py <Walk目录> <base-…目录>` 再录新本并校验。此轮 `base-lqdn0k72` → `qa-1y338t74`。`Stride.cs` 只供独立录制器使用。
3. `atlas.py <Walk的Project>` 重读图集与成衣像素并出图，此轮 `pixels-renxj5y9`。证据文件相对本目录，见 [evidence.sha256](evidence.sha256)。

本页兼分支交接；token 用量或压缩阈值不可读取，无法精确判断 90%。
