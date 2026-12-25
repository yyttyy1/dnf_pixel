# 复验说明

工程根目录，Python 3.10+、Git、PowerShell 7.1+：

```powershell
python -B .agents/plans/m4/reward-controls/verify.py --check-neighbors
```

实测退出 0：两行 `REPRO`、每版四行 `PASS`、一行 `PASS file-level check`。仅复现原版传 `--before-only`；无需相邻包时不带参数。`verify.py` 复制所需 .cs 至本目录独立 `run-*`，创建隔离 Git 工作树；`Run.ps1` 用独立 PowerShell 进程编译原版及变更后代码。仅读真实 `Assets/Data/CombatConfig.json`，测试键位文件在临时目录内，角色只用内存，结束自动清理。`working/` 是便于审阅的忽略副本，不是复验输入。

- `Host.cs` 替代 Unity 渲染、声音、设备和时钟；`Probe.cs` 注入对象依赖，不运行 Game.Awake。击杀固定站位的敌人，用真实 Tick/掉落；战败用开启 AI 的敌人。写入计数、`clear:{原种子}:1`、`floor:1`、Lv.2、铁矿×3、`encounterCounter=1` 独立检查。满包时没有写入尝试，放弃后仅一次保存未领奖励的原档。
- U3 `layout/blocked.json` 的操作区是 `[256,512,376,44]` / `[648,512,376,44]`；核对 1280×720、640×360、1920×1080、1024×768、1720×720 的等比缩放和居中，检查文字矩形和按钮两两无交叠及间隙点击。打开真实设置页后，测试点 `(410,530)` 被改键按钮覆盖，HUD 无按钮。未测字体像素、Unity 热控捕获、Play Mode 或实体键鼠。
- `--check-neighbors` 仅抽取 `settlement.patch` 的 AdventureSession 和 `dev-panel/integration.patch` 的 M3TownGame/Hud，再检查本补丁能否套用。尚未执行章节发奖、旧 M3 首领额外世界状态事务或跨进程写盘。正式汇合时建议单独开发档复测：写失败后先按改绑键并点重试，确认只出现一次保存尝试；恢复后重试一次，切换楼层、回镇重开核对物品，再以满包走明确放弃。原版 M2 同点事件优先级需实机记录具体回调。
