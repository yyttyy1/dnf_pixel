# J39 · 暮铃镇六人站街待机 · v0.8 第 08 批

2026-12-26｜J19 后开发美术候选已交；逐人动画待审，J43 可离线验图，J26 再在副本接入获准项。静态选稿通过不代替动画确认。未修改共享工程及存档，未启动 Unity / Player，未提交。

[六人 4× 循环](review/actors-4x.gif) · [镇内 1×](review/street-1x.gif) · [无损同尺动画](review/street-1x.png) · [全镇脚点](review/town.png) · [六人原稿与关键格](review/key-poses.png)

| 默认稿及原大循环 | 居民 / 脚点 | 动作重点 | 道具标记最大轴向位移 | 姓名净空 |
| --- | --- | --- | ---: | ---: |
| [01A](review/01A.gif) | 严砧 smith (903,220) | 预抬、肩沉、锤头回弹，握柄和手套共骨 | 4.71 px | 8 px |
| [02B](review/02B.gif) | 栖笛 bard (790,465) | 琴框固定，分两次拨弦后收手，辫尾延迟 | 5.62 px | 9 px |
| [03B](review/03B.gif) | 桂婆婆 granny (600,608) | 一手扶杖，另一手递小瓶，手腕回正 | 4.05 px | 14 px |
| [04A](review/04A.gif) | 璃灯 mage (1244,327) | 转腕带弦月杖，帽尖、卷发先后回摆 | 3.47 px | 3 px |
| [05B](review/05B.gif) | 庄伯 mayor (603,399) | 提簿垂目再抬眼，钥匙摆回 | 3.64 px | 9 px |
| [06B](review/06B.gif) | 青棠 guard (756,676) | 移重巡视，近手按鞘，发带滞后 | 2.04 px | 4 px |

## 交付与复验

- 按上表编号取 `models/<ID>.blend`、`layers/<ID>.ora`、`frames/<ID>/00.png` 至 `23.png`、`atlas/<ID>.png`、`timing/<ID>.json`、`review/<ID>.gif`。横条 1536×64，24 格，每格 64×64、120 ms，整轮 2880 ms。GIF 合并连续停格，按时长展开与原帧逐像素相同。坐标以左上为原点，`footEdge=[32,58]` 是鞋底下缘；`sockets` 是从骨骼投回像素中心的零起始索引，`tip` 用于读动作幅度，非统一武器端点。
- [制作决策](DECISIONS.md) · [槽位、骨骼与动作轨](source/motion.py)。从通过的 ORA 分部取颜色、按内缘距离建厚度不同的封闭体素柱；每套外观独立集合，刚性顶点组绑定共用根及职业骨，正交偏转 24°、俯角 12°。按 Blender 实际求值网格，以镜头中心射线采样每层的几何及材质，按已选稿遮挡顺序合成；`pixel finish` 独立修眼神、弦振、瓶身和月石反光。固定镜头浮雕用于正面斜站，背面未创作，不适合转台。06A 后续另做同一 guard 的盾剑持姿，保留 06B 默认；其余备选未替换。璃灯与可玩召唤师独立。
- 实测重新打开全部六份 `.blend`，共 45 个部件，骨骼绑定、动作 0–72、正交相机、网格变形与闭环一致。25 fps 每 3 格采一姿；第 72 键只查闭环。144 帧均为二值 Alpha、无裁边、鞋及杖尖漂移 0；每套第 0、23 格与闭环键均逐像素等于通过静稿。每个动作标记取整后仍落在对应部件实体上，取整误差最大 0.624 px；该数值衡量标记落点，穿手仍需目视确认。按补丁位置合成姓名板后净空最小 3 个原生像素。预览非实机截图。
- `python -B .agents/plans/p4/next/J39/source/check.py` 离线核对原稿、图集、透明帧、ORA 重合成、GIF 解码、时长与 [SHA-256](sha256.json)（13 个输入，187 个输出，不含清单本身及本说明）。

## J43 / J26

J16 基线 `f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60`，`ResidentStreet.cs` 原文件 SHA-256 `7b7da06d820bfe8cdfeee054e1ce9d09fd6137e45aae0c08247251e3384b2697`。[隔离接入补丁](integration/ResidentStreet.patch) 已用 `git apply --check --directory=.agents/tmp/p4-j16/Project` 核对该基线。后继候选若改过同一入口，先对齐逻辑再接，不覆盖其他分支。

1. J43 按上表及 `timing` 在 J23 副本叠图，核对装修和提示。J26 在其独立副本校验并应用补丁，将逐人获准的 `atlas/<ID>.png` 原名置于 `Assets/Resources/P4/idle/`。J16 既有 PixelArtTextureImporter 覆盖此路径，Point、Clamp、无压缩、无 Mipmap、NPOT 不缩放。需在实际候选检查导入与编译。
2. 每人错相 3 格；缺单图或导入尺寸不对时回到现有 `P4/portraits/<npc>` 四帧，头像仍读 `_face`。保留脚点及人物点击区域；姓名框底部在 2× 画布 `rect.y-2`，空间不足隐藏板、人物可点。复核 HUD 上下缘、交谈、人物遮挡、换角及缺图回退。撤下本包图集并反向撤销同一补丁即可回退，无新档案字段。

## 重新制作

根目录依次执行；实测 Python 3.13、Pillow 13.0、Blender 5.2.6 LTS。默认字体为微软雅黑，其他系统用 `J39_FONT` 指向中文字体。便携工具位于本机 `.agents/tmp/p4-j39/tools/blender-5.2.6-windows-x64/blender.exe`，命令中的 `blender` 可替换为该路径。建模与采样会在 `.agents/tmp/p4-j39/volume/` 记录中间数据。只复验交付时直接运行上面的 `check.py`；重制后 `.blend` 含会话数据，勿以重制二进制哈希替代帧对比。

```powershell
python -B .agents/plans/p4/next/J39/source/prepare.py
blender --background --factory-startup --python-exit-code 1 --python .agents/plans/p4/next/J39/source/blender_j39.py --
python -B .agents/plans/p4/next/J39/source/export.py
python -B .agents/plans/p4/next/J39/source/review.py
python -B .agents/plans/p4/next/J39/source/check.py --seal
```

仅维护本包及专属临时目录。上下文用量和压缩阈值无精确读数；共享交接由龙统一维护。
