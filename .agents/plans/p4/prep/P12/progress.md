# P12 · C3 女召唤战斗机动与受身 · 2026-12-26 上海

**已定稿，交 J52 离线合流。** [原尺寸逐帧](review/native.png) · [四杖与空手 4×](review/detail.png) · [J21 实测坐标慢放](review/motion.gif) · [索引](index.json) · [肤色](palette.json) · [核验](checks.json)。动图按 40 ms/拍放慢 4.8 倍；各栏演示结束后暂留末帧再重放，游戏不加留帧。

| clip 前缀 | 单方向键数 | 120 Hz 采样 | J21 条件与取样顺序（先命中先返回） |
|---|---:|---:|---|
| `down-defeated` | 1 | 持末帧 | `Hp<=0`：直接停在倒地，战败冻结逻辑时钟，画面回到地面。 |
| `hurt-ground` / `hurt-air` | 12 / 8 | 各 44 | `HurtMs>0`：取 `round((360-HurtMs)*0.12)`；`IsJumping` 选空中，否则地面。落地不重置；地面第 17 拍倒下、23 拍撑起、34 拍站起。 |
| `blink-cast` | 12 | 26 | `Blink>0`：`26-Blink`。第 3、4 拍切离，5–11 拍全消失（余 21…15），第 7 拍逻辑移位（余 19），12、13 拍切回，14 拍起完整显现。 |
| `jump-normal` / `jump-wind` | 12 / 15 | 67 / 96 | `IsJumping`：以 `Windborne` 选 560 / 800 ms，`round(HeroFlightMs / 560 * 所选时长 * 0.12)-1`。首拍已推进一次；单按借风印不触发跳姿。 |

均为零基拍，取 `[tick,tick+durationTicks)`，仅在分支有效时夹到范围内。跳高峰值 48 / 104 px。`ms` 和 `durationMs` 对应显示样本，逻辑时长用 `clips[].logicalMs` 与 J21 的实际状态字段；不要延长动作来补浮点尾差。无命中交回 P11 或地面；同帧只选一次，按 `Facing` 选 `-right` / `-left`，不用翻图。双向 12 段共 120 个 `summoner/battle/{clip}/{两位序号}`。`RunId` 变更须清旧状态；暂停与重绘按相同快照取样，不发事件。[离线取样例](source/sample.py) 只读 J21，实际联调由 J52 负责。

## 合成约定

- J48 的 256×192 左上原点、32 PPU、脚点 `(128,179.5)`，导入 pivot `(128,192)`。角色逻辑脚点对准 `(X,Y-JumpHeight)`；阵亡回 `(X,Y)`，地影始终在 `(X,Y)`。若按底部 pivot 摆图，屏幕 y 向下时再补 `192−179.5` 一次。`dx=dy=0`；跳高、受击退 34 px、星隙移都由 J21 负责，图层不再追加。每帧 `joints` 有双鞋底、握点、指挥手与头颈。
- `body → weapons[已装备 ID].image → hands`，含 `none` 的透明武器。二值 RGBA，Point 原尺寸。`gripMain=nearHand` 是物理右掌，`gripOff=null`。`weapons.*.tip=bow` 是冠心，另有 `teeth`。`effect.byWeapon` 空手回退 `gesture`；`star / guard / wind / impact / ground` 独立锚点。无宠物、地影或 FX 烘焙。星隙移双端按 `effect.portalFrom / portalTo` 指定的两组世界字段摆放；不要从当前杖尖反推均已固定的传送门。仅星隙移激活时显示双端，打断、重试即清。`attachedVisible=false` 停挂件；`visible=false` 禁画整组和回退贴图，穿越期不混原试炼半透明体。
- [生成源](source/rig.py) 直接用 J38 / 原创 C3 模型与 J48 星钥笔刷，动作键在 [keys.py](source/keys.py)。[可编辑部件](parts.png) 按 [parts.json](parts.json) 中 `rect=[x,y,w,h]` 裁切、`xy` 原位重组，叠序为 `stack`。还原训练杖原稿后，消隐帧需乘一次 `aperture` 的 Alpha；交付三层已裁好，无需重复处理。
- `palette.json` 与 J55 同结构，蒙版键 `P12/` 加 `body` 或 `hands` 相对路径，`[256*y+x,长度,…]`。初始化 J55 查找表**之前**并入 `masks.summoner`；换肤后再合成。表情、发饰、衣料、武器不随肤色变化。普通指令、站走跑另包。

## 离线复验

在 `D:/dnf` 依次执行（Python + Pillow、.NET 8 SDK、微软雅黑）。

```powershell
python -B .agents/plans/p4/prep/P12/source/build.py
python -B .agents/plans/p4/prep/P12/source/check.py
python -B .agents/plans/p4/prep/P12/source/review.py
```

1. 696 张 PNG，1,306 个原生部件。按部件重新切分、合成与导出层逐字节相同；600 组装备检查掌盖柄、杖头、鞋底、空手残影与越界，完整姿势各杖最小可见像素数 143/158/150/192，消隐切片最少 44，穿越期全透明。六套肤色共 1,440 次图层比对，52,250 个按帧统计的蒙版像素，原色恒等、无表情串色。已看原尺寸、4× 和 GIF 抽帧。
2. [Probe.cs](source/Probe.cs) 用 J21 验收现场 `.agents/tmp/p4-j21/probe-02_24h2w/` 与 J16 的 `BattleHeroPose.cs` 做离线联编，逐项对 `J21/Checks/inputs.sha256` 核对战斗与配置输入，[输入记录](inputs.json)。846 个状态样本，实际敌人投石覆盖全部 26 个瞬移拍，7 拍穿越、19 拍可打断；另测空中转身、空中受击落地、单按借风印、逆序重复取帧、6 类重试（含空中死亡）。完整轨迹在 `.agents/tmp/p4-prep-p12/probe/samples.jsonl`。临时现场若缺失须先恢复相同输入，不能直接拿较早的 `p4-j21/Project` 替代。
3. 仅 P12 与其临时目录；未启动 Unity/Player、未改候选、玩家档或共享记录，未提交。待 J52 游戏内接入、特效层序和实机手感验收。`master@0ae590c`。token 用量或压缩阈值不可读取，无法精确判断 90%；项目交接由龙统一维护。
