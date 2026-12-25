# U3.1 · 暮铃镇仓库、工坊与首通结算

2026-12-25 · v01 离线样稿待审，未接入 Unity。打开[本地图册](review.html)，用下拉列表或左右键看 26 个状态。图册只切换实排图，不操作装备或存档。

| 场景 | 看图 | 核对内容 |
| --- | --- | --- |
| 仓库 | [新档](preview/starter.png) · [空](preview/empty.png) · [满一](preview/full-1.png) / [二](preview/full-2.png) / [三](preview/full-3.png) / [四](preview/full-4.png) | 初始预设 A/B 都引用同一件旧制短剑；四个实际槽，Lv.2 开饰品。预设 B 与 20/20、空档另用压力样例。|
| 换装 | [长剑](preview/storage.png) · [等级不足](preview/locked.png) · [战靴](preview/trade.png) · [佩饰](preview/charm.png) | 一次对比同槽两个实例，基础属性差额含累计强化，规则效果分列；已穿戴时显示实际构筑效果与卸下的差值。|
| 制作 | [材料齐全](preview/workshop.png) · [制成放入背包](preview/craft.png) · [材料不足](preview/short.png) · [满包](preview/cap.png) | 原表 3 配方、4 材料。图纸制作过、等级锁、材料不够、无背包位分别显示原因。配方未解锁与成品穿戴等级分开判断。|
| 强化 | [无武器](preview/no-weapon.png) · [必成](preview/upgrade.png) · [成功](preview/upgraded.png) · [失败](preview/failed.png) · [50%](preview/risk.png) · [上限](preview/cap.png) | 武器 +0→1→2→3，成功率 100/75/50%，攻击逐级追加 2/4/7。材料不足不消耗，失败只扣本次材料。|
| 掉落 | [一层](preview/first.png) · [二层](preview/gate.png) · [三层](preview/clear.png) · [同种两份](preview/double.png) · [重返](preview/repeat.png) | 首通经验 60/90/120；保底加一件随机实得。第一层含暮铃铜丝绳，第三层随机也可能是守门残片。重复通关不再发奖。|
| 受阻候选 | [背包满](preview/blocked.png) · [未保存](preview/retry.png) | 未成功写盘不展示入账。重试与放弃回镇分区，改键示例为右 Shift，详见接入边界。|

## U4 / 接入方

[共用坐标](layout.json)，左上原点，矩形 `[x,y,w,h]`，右下不含。1280×720 中 `[36,76,1208,588]` 保留镇内上下栏，上层只允许当前弹窗响应。仓库与工坊直接用 [storage.png](preview/storage.png)、[workshop.png](preview/workshop.png) 原比例覆盖 U4 的暗化镇景做审图。两页是同一 Lv.3 角色制作后、制作前。其他窗口 `s=min(W/1280,H/720)`，剩余区域居中。U1 装饰按 1 源像素 = 2 设计单位，最近邻；中文字按当前窗口重新测量。

- [layout/storage.json](layout/storage.json)、[layout/workshop.json](layout/workshop.json) 等逐页记录无字分层、九切、I1 原点、操作矩形和动态文字。`layers/` 中 640×360 RGBA 原图按底面 `base` → 九切边 `border` → 交互表面 `state` → 图标 `icons` 叠放；最后才绘制 `type`。相同图层按像素哈希复用。示例 PNG 与检查图带字，仅供审图。九切拉伸请用 [U1 原件](../U1/CONTRACT.md)，不拉伸整张合成图。空槽无品质框；I1 24² 图放入 32² 框偏 (4,4)，位置表中的 xy 为双倍设计坐标下的框原点。
- 左中右宽 320/384/416，间隔 16。每页 5 项，行高 64，间距 8。背包含已穿戴；翻页定位到该页的选中实例，首尾翻页键禁用，单页隐藏。`item_N` 是样例库存索引，实接必须绑定 `instanceId`，不能按物品种类判断穿戴。`selected.png` 和青色表示已选，金色外角才是操作焦点；灰色锁按钮不接受输入。`targets.units` 为设计矩形，`targets.hit`、`type.ink` 为基准窗口的左右上下界 `[左,上,右,下]`。键盘移动与跳过禁用控件待实接。

## 接入边界

- 这是现行 20 格 / 双预设 / 四槽的改版排版。分页、同槽差值、强化详情和预判禁用属于设计建议。M2 的强化针对选中实例，M3 工坊默认当前武器，不能暗换实例；“强化详情”仅打开核对页，点“强化至”才提交。模拟空档、满包、高级、极值和重复物品用于测版，不宣称三层可打出 Lv.10、+3 或 2,147,483,647 份材料。
- 第一层清场后通常 850 ms 换房，只给无按钮提示，持续阅读和遮挡待试玩。第二层图演示普通路线尚缺 +1 标记的情况。图示升级按普通路线；实际取 `RewardSummary.levelBefore/After`。结果只消费已提交的 `LastReward`，不能在 HUD 重抽。现有摘要按名字输出字符串，正式接图建议将结算行的 ID、数量和来源一起传给 HUD，避免第三层同种残片误合并；受阻或重进禁止沿用上一次奖励。
- 原 `M2AdventureHud.DrawCombat` 在 `RewardBlocked` 下重试与重练区域可能重叠，旧 `Retry` 也先于受阻判断。候选 [blocked.json](layout/blocked.json) 仅保留重试 `[256,512,376,44]` 和放弃 `[648,512,376,44]`。实际用改键标签，默认 R。已同步 `m4/reward-controls`，候选未接入；满包时卸下装备不会腾位置，转存路径另待处理。

## 制作与复验

按 `docs/美术并行排期与提示词-v1.md` U3，提示摘要：复用铃庭铜扣、四槽空位和品质框，旧剑与新剑并看，材料按份显示，已选与可操作分开。见 [DECISIONS.md](DECISIONS.md)。输入为项目 U1.1、I1、M2/M3 HUD、Progression 服务与七张正式表，来源指纹见 [report.json](checks/report.json)。仅本机系统调用微软雅黑常规、粗体，沿用 [U1 字体来源与使用范围](../U1/README.md)；无随包字体或外部游戏图。Python 3.13.2、Pillow 13.0.0；上海时间 2026-12-25 13:40–14:01，约 21 分钟，费用 0。

工程根运行 `python -B .agents/art/production-v1/U3/source/render.py`。改 [场景样例](source/scenes.py)、[仓库](source/storage.py)、[工坊](source/workshop.py)、[奖励](source/reward.py) 或 [分层](source/plates.py) 后重建。新增场景同步修改图册目录。1280×720、1024×768、1920×1200 各渲染 26 态并加测 9 个随机落点；各 989 段文字、152 控件、187 槽，未检出文字裁切、文字与物品相交、控件互叠。303 字符两字重均无缺字。55 张无字图层读回重叠加动态字，与 26 张基准图逐像素一致。[小窗满包](checks/full-4-1024x768.png) · [大窗工坊](checks/workshop-1920x1200.png)。非整数倍率的像素宽度可能不均。未验证 Unity 字体、导航、命中、存档或人眼阅读时长。
