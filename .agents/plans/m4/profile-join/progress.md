# 四章同档：成长和持久化联编已通过（隔离候选）

2026-12-25，`D:\dnf`，`master` / `ffbfc53`。范围仅 `profile-join/`。未向正式工程、场景、玩家档或其他候选包写入，未提交。对应版本详细计划 §6.1 成长和构筑、§6.2 保底、§6.3 存档；不是 Unity 或整版退出验收。

```powershell
python -B .agents/plans/m4/profile-join/verify.py
```

已执行 `--write` 记录证据，再执行上述默认命令，均退出 0。依赖 Python 3.10+、Git 本地历史、Node、PowerShell 7.1+。默认从空临时树重建，复查 `evidence.json` 的实测输出、数据桥哈希及 54 份联编输入/产物摘要（不存档案、视频或 GUID）。上游变化时先核对差异，确认后才用 `--write` 更新证据。测试只在此包新建 `run-*`，临时档显式传路径，测试结束自动清理。

## 下游接口

```python
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

m4 = Path('.agents/plans/m4').resolve()
with TemporaryDirectory(dir=m4 / 'profile-join', prefix='run-') as d:  # 下游改为自己的目录
    tree = Path(d)
    for name in ('profile-join', 'battle-join'):
        runpy.run_path(str(m4 / name / 'assemble.py'))['install'](tree)
    # 此时由调用端编译 Assets/Scripts/{Combat,Progression,Input,World}/*.cs 或再叠 trial-gate。
```

- `profile-join/assemble.py:install(tree)` 要求 `.agents/plans/m4/<调用包>/run-*` 空目录。复制 `data-bridge/candidate` 的 Config、Planning、Tools 和 Assets/Data；应用上游规则差分时只取 Assets/Scripts 部分。先在现有 `level-cap` 上合 `skill-unlock`、`slot-adapter`、`settlement`、`save-v3`、`capacity`、`workshop`、`regional-claims`，再接 `skill-loadout`、`skill-runtime` 和 `skill-combined/entry.patch`。`stage()` 是内部中间态，不能用它代替 `install()`。完成后本包 `profile.patch` 和 `c1-grants/grants.patch` 均已套用，已含 ChapterRoomAdapter 和 RegionalClaims。
- `battle-join/assemble.py:install(tree)` 接入 C1–C4 实际房间、路线图和敌人，内部调用本包 `lock_route(tree)` 补 `route-lock.patch`，勿重复套用。C1 与旧入口走 `AdventureSession.Active`；C2–4 和试炼走 `ChapterRoute.Phase`，Fighting / Defeated / Trial 共用 `SetBattleActive`，退场释放。`TrySetSkill`、穿脱和预设切换受同一把锁保护。C1 也取本次入场的技能快照，供 `BuildCommand` 使用。`WorldService.Progression` 仅内部可见。
- 首章 `AdventureSession.OpenChapter` 传十条首章台账和三线步骤；保留 `mixedItems` 形参以兼容，传 `Array.Empty<string>()`。由 `FirstClear` 保底、同池非保证行抽选，C1–C4 同走 `ChapterClaims.Pay`。`RegionalClaims.Open` 使用四十条合表台账、地区和节点数据。图纸从 `clear:<node>` 投影，补领仅消耗同一经验键。
- 统一 `SaveEnvelope.CurrentVersion = 3`、一个 `ProfileStorage` 和一个 `ValidateProgress`，同时校验等级经验、升阶、各预设十二槽和已装配技能。批量新增实例按实际数量检查档内格数，默认 24；工坊先检查空位再扣料（现有配方只扣材料堆）。`capacity` 的 M2/M3 背包分页差分取单独 HUD 部分，走实例容量；此处只编译规则，未验证 Unity 界面。
- `LegacyBridge.Prepare` 在显式开章时同笔补空 `build_c`，保留已有预设、当前选择及实例引用；不重抽旧楼层。若有 `floor:1/2/3` 且未记实战标志，按新表减历史必给数量，分别补铁 3 + 木 5、无物资差额、蜡印 2 + 轻履 + 巡林人短刃；用收据而非剩余库存计算，防止消费后重发。已记实战的测试档视为物资已付。旧 XP 仍用原桥的 60/90/120 基准扣差。无凭据不推断旧消费。

## 实测

| 路径 | 结果 |
|---|---|
| M3 v2 → v3 → 工坊 | `855361f` 历史写档器生成 20 件、已修桥和救援的合成档。独占 `.tmp` 使迁移失败，内存及主备字节未改；重新读档开章后 `.bak` 保留原 v2。270 + 190 + 80 = 540 XP，20 → 22/42，铜丝绳未重发，旧饰品映射至项链，蜡印制作后 23/42。多次重开没有重领。 |
| 新档桥线 → 标准补打 → 首领 | 真战 C1-01；勘察写失败后重开同号领 690 XP，补打 02/03 合计 0 额外 XP、正常首胜包，重复 03 无新增。桥线 04 实战获得蜡印，工坊制两件，选 C 预设后重开 Lv10 / 1880 XP。旧层、旧世界入口、旧会话快存、工坊与世界交互不能重复支付。 |
| C2-01 → 工坊 | 实际轨盾卫战斗，24/24 拒绝整单。用测试占位物模拟整理一格后锁 `.tmp`，仍未落账；独立读取确认主档不变，原路线同一凭据再试只领 1,524 XP、肩甲 1、轨铜 2 和长裤图纸。满包制作、写失败均不扣料；新服务重开同号成功，肩与下装穿戴并重读。 |
| C2-02 → C2-A → 装配 | 实战后交付前技能不可装，交付时到 Lv20，选 A 后 Lv23 / 9035 XP。腰带和 F 槽旋风落盘，C2-03 与回访 C1-02 都见相同技能快照及战斗锁。 |
| 统一语义校验 | 分别造结构和校验和均有效、但经验越界 / 错误升阶 / 非当前预设错槽 / 未到等级装配的四份 v3；均拒写且坏主档读取回退有效备份，原主备保留。 |

区分两类重试：战斗凭据由当次路线对象保留，未实现进程退出后自动恢复未提交战斗；勘察、工坊实测用新服务重开并提交同一请求号。填包和整理仅测试夹具，不是玩家仓库操作。全程三构筑回放、试炼、地图与人工手感另行验收。自动审批拒绝递归清理四个开发副本（`blocked by policy`），`run-base/`、`run-edit/`、`run-source/` 和 `run-src/` 已由本包 `.gitignore` 排除，复验不读取这些目录。

token 用量或压缩阈值不可读取，无法精确判断 90%；按独占目录约定由主会话统一交接。
