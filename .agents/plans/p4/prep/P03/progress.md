# P03 · J21 铜铃跟队动作补包 · 2026-12-26

三只伙伴各补跟随、集结回位、收势，每段 8 格，合计 **72 格**。已在独立目录定稿，待 J21 接入。[左右同屏 GIF](preview.gif) · [1× 逐格图](frames.png) · [逐拍表与各格姿势](timing.json) · [设计约定](DECISIONS.md)。GIF 左列面右、右列面左，连续播放旧待机 → 四圈跟随 → 集结 → 旧攻击 → 新收势。地面滚动刻度仅供检查步幅，预览固定脚点，不模拟试炼中的横移或特效。

| 图集 | 跟随 | 集结 | 收势 |
|---|---|---|---|
| [炉火狐 ember](Resources/P4/familiar_motion/ember.png) | 对角小跑，焰尾拖后 | 竖耳、抬爪后坐再回正 | 低头眯眼、尾焰回弹 |
| [雾铃鸮 mist](Resources/P4/familiar_motion/mist.png) | 探头前飞，腕带翼梢 | 远翼抬起、近翼侧收再展平 | 闭目合翼、减振归悬 |
| [矿甲犰 stone](Resources/P4/familiar_motion/stone.png) | 重爪交错，晶甲随重心摆 | 仰盔收前爪再踏回 | 鼻盔压低、甲尾卸力 |

## 画面接点

按 `Team[0..2] = ember / mist / stone`，新资源路径 `P4/familiar_motion/<id>`，与 `P4/familiar/<id>` 两行旧图并存。仅在接入时将本包 `Resources/` 对应内容放入目标 `Assets/Resources/`。RGBA 512×192，Point、无 mipmap、无压缩、NPOT 保持原尺寸；8 列 3 行，格 64×64，左上起脚点 (32,56)，鸮自带离地量。沿用 `DrawPet` 的 `Rect(x-48,y-84,96,96)` 与 `Sheet(tex,rect,col,8,row,3)`；左向只反转当前格 UV `(col+1)/8f, (2-row)/3f, -1/8f, 1/3f`，不反序。

`FamiliarTrial.Hz=120`，列、行均从 0 起。以下只供显示层选帧。

| 行 | 各列起拍 | 结束 | 已有信号与接法 |
|---|---|---|---|
| 0 follow | 0、6、12、18、24、30、36、42 | 48 拍循环 | 伙伴自身锚点连续移动时用。建议按累计路程取列：源像素每 4 / 4 / 3 px 一格，96 显示格先换回 64；瞬移跳变不累计。朝向按实际行进方向。 |
| 1 rally | 0、6、12、18、24、30、36、42 | 50 拍一次 | `Burst>0`，列 `min(7,(50-Burst)/6)`；回位指身体收拢归正，世界坐标由宿主决定。`Cast` 会被召唤、续约共用；不用它触发。 |
| 2 recover | 0、4、8、12、16、20、24、28 | 32 拍一次 | 原攻击第 7 列播完，`LastHit==0` 且 `e = pet.Period - pet.UntilHit - FamiliarTrial.Strike` 在 `[0,32)`，取 `e/4`；收完可接旧待机 0 或跟随。 |

当前 [FamiliarTrial](../../summon/Runtime/FamiliarTrial.cs) 的 `Rally` 是即时共鸣合击，`Burst` 为事后表现；无独立召回、寻路或落点字段。[SummonHud.DrawPet](../../summon/Runtime/SummonHud.cs) 里狐 (608,282)、鸮 (419,204) 固定，犰 (Position+88,268) 跟人，不能统一套主人 `Movement`。重叠建议：不活动隐藏；原起手/命中 `UntilHit<=30 || LastHit>0` 优先，其次集结，再按是否移动选跟随或收势，最后原待机；一次段取当前拍，不补播、不延后旧命中。重试或退出清显示相位。合流前仍由 J21 决定手动指令及真实位移。

## 复验和来源

以 [项目原创画笔](../../familiar/paint.py) 为唯一造型源，[poses.py](poses.py) 读取原笔画并逐关节重新定姿，[build.py](build.py) 管出图及逐帧校验；原画源及输入输出图集指纹记入 `timing.json`。仓库根，Python 3.13.2 + Pillow 13.0.0，已运行：

```powershell
python -B .agents/plans/p4/prep/P03/build.py
python -B .agents/plans/p4/prep/P03/build.py --check
```

原 48 格回绘一致；新 72 格逐种裁去空边后彼此及对原图无重复。二值 Alpha、留边、原色、地面 y=56、鸮离地、支撑爪位移及图集解码通过。GIF 回读 64 帧共 3780 ms，颜色、时长与循环标记匹配；已看 1× 图及 4× 双向接点。另静态核对独立包与根工程试炼信号，按 112/135/174 拍周期演算，扣旧攻击 60 拍和收势 32 拍后各余 20/43/82 拍，首召 42 拍无误触。未启动 Unity 或 Player，未验证实际叠放、输入和碰撞。

D:/dnf · master@0ae590c。仅写本目录和 `.agents/tmp/p4-prep-p03/`，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%。
