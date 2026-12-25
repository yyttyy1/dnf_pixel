# F1 v02 · B1 正侧身四招刀光

基于各 H 包 `clean-b` 实际逐帧透明成图和蒙版重做 v01。角色不重绘；每帧分别生成剑后光、剑前光，前光按当帧头、表情、上身和下身蒙版扣除遮挡，手握区另留 16 px 直径空窗。武器不作为遮挡物。清稿 109 帧全部到位，无缺帧；普攻 200/205 ms 剑尖短暂被身体遮住，两帧在起光前。

先看[开关对照](review/switch.png)、[普攻原速](review/X-native.apng)和[破势慢放](review/S-slow.apng)。其余回放：追斩 [原速](review/A-native.apng)、[慢放](review/A-slow.apng)、[命中](review/A-hit.apng)；破势 [原速](review/S-native.apng)、[命中](review/S-hit.apng)；回风守 [原速](review/D-native.apng)、[慢放](review/D-slow.apng)；普攻另有[慢放](review/X-slow.apng)与[命中](review/X-hit.apng)。开关图每行左边纯人物、右边层叠效果，顺序是 X249、X315、A128.5、S343、D80、D270、D310 ms。

![F1 v02 四招开关与收势检查](review/switch.png)

规格为 256×192 RGBA、32 PPU、脚底原点 (128,192)。参照 [timing.json](timing.json)：按动作 `ms` 取 `ms <= time < ms+hold` 的帧，两层空白时可不绘制；执行顺序 back→人物→front。顿帧冻结动作采样，层随姿势一起停住；命中火花不属于 F1。整体转向时人物与两层同步镜像，像素坐标用 `x'=255-x`，锚点连续值用 `x'=256-x`。终点是独占时间边界，不显示。

动作时间分别为 X 520、A 380、S 600、D 410 ms，命中停留 X 70、A 55、S 90 ms。回放有原速、4 倍慢放、命中额外停留版。所有帧由 pixelfx 零依赖绘制核心离线栅格化，素材为八张透明 PNG 前后层图集，预览为 APNG；不代表已接 Unity 动画或实机材质。

复跑：

```powershell
python -B .agents/art/production-v1/F1/v02/source/build.py
python -B .agents/art/production-v1/F1/v02/source/check.py
```

检查会核对输入 SHA256、四招每帧四个身体可见蒙版不超出人物 alpha、前光不遮身体与双握、APNG 帧数及原速/慢放/命中时长，见 [checks.json](checks.json)。H7 B1 315 ms 与 `clean-b` Full.png 像素完全一致。来源和指纹在 [inputs.json](inputs.json)。项目技能 `pixelfx` MIT；未复制示例角色或既有 VFX。

当前为待主会话审图候选。未接 Unity，未检验最终镜头缩放、叠加材质与完整实机遮挡。新版头发、手套、鞋等若在后续清稿中改形，需重新复跑蒙版遮挡和锚点检查。

## F1 v02 · 分层交付与复验

[帧映射](timing.json) → `actions.X/A/S/D.layers.back` 与 `front` 是相对本目录的两张直通 RGBA 图集路径。逐招使用 `poses[].rect` 的左上角 `[x,y,w,h]` 切两层，256×192、32 PPU、底中 (128,192)。`ms ≤ 动作时间 < ms + hold`，单位毫秒，0.5 ms 精度；`rect=null` 是零时长交接或输入缺失，不作显示。`measured` 是像素下标，`main/off/guard/tip` 是像素中心连续坐标。按 back → 人物 → front 合成，镜像时同步三层；打断立即撤层，顿帧冻结，回风守在 310 ms 撤光。

重建 `python -B .agents/art/production-v1/F1/v02/source/build.py`；只读输入并复验 `python -B .agents/art/production-v1/F1/v02/source/check.py`。检查先独立复算上游指纹，再从磁盘切图，对四个身体可见蒙版及握区查前层遮挡，排除武器遮罩；逐像素重组所有原速、四倍慢放和命中预览。D 没有命中版，比较项为 null。具体时长见 [复验记录](checks.json)。

本次 109 个输入姿势，106 个有时长，3 个零时长；8 张图集，301 个预览帧均与图集重组一致，原预览文件字节无变化。检查口径是四个身体可见蒙版不超出人物 Alpha，并非四者覆盖武器像素。尚未验 Unity、最终镜头和美术观感；角色输入变化后须复跑。仅候选，未提交。
