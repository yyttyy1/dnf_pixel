# J38 · 红发召唤师 C3 ｜2026-12-26 上海

**走、跑两稿分别待审。** 只有原 6 秒站街「对暗号」已获用户确认。基于本项目 [C3 分层模型](../../../../art/production-v1/summoner-v01/C3/C3.ora) 和 [原待机](../../../../art/production-v1/summoner-v01/C3-idle-v01/review/signal.gif) 重摆。未改原稿、根工程或 J16，未启动 Unity / Player。下列是离线动作与本项目地图试摆。

| 送审 | 左右两轮 | 逐帧 | 设计 |
| --- | --- | --- | --- |
| 走路 | [轻步](review/walk.gif) | [原大](review/walk-1x.png) · [4 倍](review/walk-4x.png) | 低持星钥，空手摆动，轻抬脚，双辫与裙摆慢一拍。每脚承重 5/8 周，每半步 14 原像素。 |
| 跑步 | [疾跑](review/run.gif) | [原大](review/run-1x.png) · [4 倍](review/run-4x.png) | 前倾压低，星钥上提向后，兔子拉开跟随距离。每脚支撑 3/8 周，第 4、8 帧腾空，每半步 24 原像素。 |

[站走跑及转向](review/transitions.gif) · [暮铃镇同尺](review/town.gif) · [镇内 1×](review/town-1x.png) · [无杖与遮挡](review/wardrobe.png)。左右按相同原画重摆，发夹、前后手、杖的遮挡深度按侧别处理。面朝左时右手处于后景，收步时经过正面回同一斜站。透明 APNG：[右走](review/walk-right.png) · [左走](review/walk-left.png) · [右跑](review/run-right.png) · [左跑](review/run-left.png)。

## 接入给 J20、J21、J23、J46、J48

- [atlas.json](atlas.json) 按 `clips[名][序号]` 取 `slot,ms,dx,grip,gesture,weaponTip,weaponBow,weaponAngleDeg,weaponTurnDeg`；[图集目录](Assets/Resources/P4/J38/)，Resources 路径 `P4/J38/`，8 列、左上起排，`x=256*(slot%8), y=192*(slot//8)`。无再次镜像；Unity UV 的 y 为 `1-(y+192)/图高`。Point、无压缩、关闭 mipmap。镇内绘制 112×84，街面脚点 (56,79)；对照 J16 的 `TownMotion`，需新增职业分支，不能复用剑士的帧号和反转 UV。J20 待机头像取 `idle.png` 左上原点 (98,90,64,64)。
- `motion.png` 2048×768，依次右走、左走、右跑、左跑，每行 8 帧，均 100 ms/格、800 ms/轮；`idle.png` 2048×1536，原待机 60 格，末 4 格空白；`bridge.png` 2048×1536，10 段衔接 64 格含端点。以上为持杖人物、无兔和光点。契灵、光点单独对应 `spirit.png`、`fx.png`，待机和衔接分别加 `idle-` 和 `bridge-` 前缀。
- 原杖可换：按图集前缀 `idle/motion/bridge`，依次画 `-behindweapon` → `-weapon`（或替代杖，空手则跳过）→ `-infrontofweapon`，再单独画契灵和光点。勿把新杖叠在已持杖 `Full` 上。`weaponAngleDeg` 为画面从上方顺时针至杖齿的绝对角，`weaponTurnDeg` 为从本方向原杖绕 `grip` 顺时针转角；朝左先重排杖模板再转。`nearHand` 固定指持杖右手，`farHand` 为空闲左手。`Hand.png` 是原手指遮挡的独立副本，已含在前景。
- [每帧示例](frames/run-left/01/anchors.json) 与同目录 `source.ora`、7 组真透明部件、`BehindWeapon/Weapon/InFrontOfWeapon`、`Unarmed`、`Hand`、`Full`。精确叠放看原 ORA 的 14 层或上述三层，五件衣物组跨深度，不能按文件名平铺。地面 (128,179.5)，pivot (128,192)，32 PPU。`nearSole/farSole` 记靴底下缘，`y-1` 是最后的不透明行。`dx` 是从上一姿势切入时的有符号原图步移参考，循环第 0 格来自第 7 格。按实际位移推进相位，不能在已有运动逻辑上再加一次位移。
- 衔接见 [clips.py](source/clips.py) 和 [73 格路线](source/review.py)。下标从 0 算：右起步结束对右走 1，左起步结束对左走 0；右走 4 / 左走 0 可接加速、停步或转向；加速结束对右跑 0 / 左跑 4；由此接减速回同侧步行支撑点。转向可反放，结束落对侧支撑点。端点重合只播一次。右向回站后 5 格仅兔子绕头回位，切勿锁输入等兔子；快速转身和中途松键的时序、碰墙与纵深速度留 J23 同版联调。

## 复验与边界

仓库根 `python -B .agents/plans/p4/next/J38/source/build.py`；可加 `--atlas-only`。Python 3.13.2、Pillow 13.0.0，本地微软雅黑。源模型、原图和地图均只读，输入见 [inputs.json](inputs.json)。[检查结果](checks.json) 与 [文件清单](outputs.sha256) 已回读，2,239 项哈希吻合。原站街 60 帧 × 人物、兔、光三层逐像素复现，32 移动帧、64 衔接帧共计 156 套；逐帧验证二值透明、ORA 叠回、换杖前后景复合、掌杖与杖齿、鞋底与连续承重位移、兔和光点不盖人。四个循环在 800 ms 重采样等于 0 ms。GIF 与 APNG 回读通过。街面 y=463 所有试摆脚点可走，静止召唤师高 36 px，剑士高 48 px。像素对齐结论只覆盖导出帧与对应步移；实机缩放、手感和战斗技能不在此结论内。

回退：取消候选职业贴图分支及该目录的复制，无玩家档或共享表变更。工作区 `D:/dnf`，master `0ae590c`，本分支未提交。token 用量或压缩阈值不可读取，无法精确判断 90%。
