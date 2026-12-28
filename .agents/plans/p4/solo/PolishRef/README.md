# 角色遮挡参考 · 端游实机静图与本轮验收

2026-12-28。只看公开的实机示范图、开发者说明；下列链接用于核对，没有取用外部图像、代码或游戏素材。只确认这些版本可选的画面表现，不能据此主张 90 级时期已存在此功能，也不推断客户端内部算法。

## 实际看到的表现

1. [韩服 2022-10-25 开发者笔记，第三回](https://df.nexon.com/community/news/devnote/2726840)：开发者提到大体型怪物和特效让玩家难以判断站位及动作，明确说明人物与怪物等对象重叠时，只有交叠处显示剪影，露出部分维持原样。还提到队友特效、可选的自身特效、跳跃位置提示、普通/霸体/无敌轮廓区别。当时该功能默认值为 0%，即关闭。
2. [国际服 2023-02-21 更新](https://www.dfoneople.com/news/updates/3258/Overview) → [Convenience Improvement → Character Silhouette](https://www.dfoneople.com/news/updates/3258/Convenience-Improvement)，在 Key Input Improvement 下方。定位按官方静图小标题，无视频时间码：
   - [After](https://static.dfoneople.com/publish/bbs_data_st1_neople/images/pds/4f20d3fd3b/image.png)：火岩怪身体掩住角色头、胸和画面右侧的腿。遮住区内仍可见带细亮边的暗色姿态，隐约透出怪物细节；画面左侧露出的小腿仍是紫色。怪物没有整只变淡。Before 图在本次浏览中不可读，未把它当作实证。
   - [Normal](https://static.dfoneople.com/publish/bbs_data_st1_neople/images/pds/6a1303c2ab/image.png)：怪物身体中空部位可以看到原色手枪、裤腿；脚和上身与怪物相交的部分有剪影。[Super Armor](https://static.dfoneople.com/publish/bbs_data_st1_neople/images/pds/5a6a4bc225/image.png) 与 [Invincible](https://static.dfoneople.com/publish/bbs_data_st1_neople/images/pds/1d816ca478/image.png) 边缘颜色或亮度不同。
   - [跳跃示例](https://static.dfoneople.com/publish/bbs_data_st1_neople/images/pds/347e1a56c4/image.png)：玩家越过怪物弧状躯干，鞋尖局部呈剪影，地面正下方另有环和方向标，人物离地高度和站位区分开来。
   - [图形设置](https://static.dfoneople.com/publish/bbs_data_st1_neople/images/pds/99f5aeea78/image.png)：角色剪影与怪物剪影分开调；这张图上是 77% 和 0%，不是推荐照抄的参数。官方文字还说明可选择是否包含自己的特效。

这些图足以判明玩家被前景怪遮住时的局部画法。未直接核实多怪同时遮挡、玩家与怪物同脚点换层、特效透明阈值、遮挡启动延迟或国服当前默认设置。下述行为是《暮铃镇》的自主方案，而非对端游实现的断言。

## 给《暮铃镇》遮挡组的建议与验收

- 保留脚点前后关系。依项目当帧人物及有效武器形状合成一个轮廓，只在实际盖住它的前排怪物像素上补单层暗色剪影与窄亮边，透明孔洞内保留原画。多个遮挡体取并集，人物换装各层间不反复描线，避免刀光和脚影被并入剪影。避免整怪变淡、玩家无条件置顶、仅以矩形相交着色。
- 复拍第四章守晷人开场约 2.08 秒、旧采集 #142「破势命中」及相邻帧。按技能事件对齐，检查前排小怪与首领挤在一起时能否连续读到剑士的头、躯干、朝向、挥剑侧，也能识别敌人姿势。多怪重合处不积黑、不重边。
- 对照脚点交换前后、身处前排、只碰包围盒、完全分离、怪物死亡、左右转身、跳跃。玩家在前或无遮挡时不应多出剪影。跳跃时保持脚底投影在地面；是否另加标志由本作决定。预警、刀光、命中文字的可读性单独验收。

项目基准已只读核看：`Builds/暮铃镇-战斗三案实录-20261228-150135/画面评估/破势命中.png`、`run-battle01` 下 `Adventure/CombatSliceView.cs` 与 `Features/j50/LayeredHeroSprites.cs`。此项仅作前置研究，已传达给主协调与遮挡组；没有编译、修改代码或声称新画面已通过验收。
