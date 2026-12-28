# 暮铃镇 · 南门脚点进圈

基准 `.agents/tmp/polish-join05/freeze-bdjv0ulr/Project`。可独立覆盖该版的 12 个 C# 文件位于本目录 `overlay/Assets/Campaign/Runtime/`，交 `PolishJoin06` 合流。循原有角色和地图流程；未新增存档字段。

- `TownWalkV02` 提供 `GateX/GateY=720/764`、`GateRadiusX/GateRadiusY=46/18`，绘制及触发共用。新建、回城和白石返回脚点 `(720,716)`。脚下圈中心在初始屏幕 `(640,520)`，下沿 `556`，脚点初始屏幕 `(640,424)` 距触发边界 60 屏幕像素。旧 40 像素交互表排除 gate，南街阵 `south_ring` 与回埠落点保持独立。
- `WorldDriver.Frame` 仅在镇内未组队、输入允许移动且角色从圈外迈入圈内时执行 `game.OpenSite("gate")`，打开后清理步态和按键。保持站立、关页后按 Z、暂停、回档或从菜单返回均不构成进圈。关页后离开再进才重开。页面确认仍由原有 `TownInput` 调用 `PickSiteRow`；单独的传送页绘制由 `PolishTravel06` 提供。
- 删除靠近南门的按键提示、金点脚印及旧门牌引导，街道任务卡保留任务进度。玩家主动打开地图或任务手册时，寻路终点使用相同椭圆判定。补遗中的补打改为追踪任务并在进圈时高亮。删除 C4-04 后原门上的三连箭头图层，保留两侧路灯和门外其他场景进度。底图核对见 `.agents/tmp/polish-portal06/gates.png`。
- 独立编译 269 件实际源码及本组检查入口通过。`broken`、`repaired` 两张原始地图的 `(720,602..764)` 均连续可走。
