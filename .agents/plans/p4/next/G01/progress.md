# G01 · 武器成长（v0.71，2026-12-26 上海）

**离线交易联验通过，交 J07 合流。** `D:/dnf`，`master`，HEAD `0ae590c`。只写 G01，未提交，未接触玩家档。[逐笔期望与实测](results.csv)取自 G02 → G01 → J03；两次双包结果与之逐字节一致，合存一份。每轮 127/127 行的矿/木/残片/绳、炉阶、保底、工坊序号均匹配。

| 合成回放 | 行数 | 脚本输入指纹（SHA-256） |
| --- | ---: | --- |
| G02 → G01 → J03，`run.py --with-trail` | 127 | `6bb114ed1ca9da7015d160bd79401e60bc8250990e4157fe926bb0e386004a5d` |
| G02 → G01，`run.py`，当前包重跑 | 127 | `cf80fc8da1eed3ba6a66cd103e0be845c276d0b9894160b8405ca56198de17cf` |
| G02 → G01，早期双包，收锤阶数与提示文案修正前 | 127 | `08f057c1d40d0b0c4aea820a1d35529aa8b1296ba7a1d4d19b071cf3684caa86` |

- 关闭可选掉落。盐 19 的普通、桥、钟三路均先做四件，+2、+3 各败一次；共 3 次付费、2 次免费收锤到 +3。换武器、换预设、重读均保留保底，攻击累计 +2/+6/+13，不叠旧实例。盐 1 的桥路先强化，3 次即成。四组都到 90 级、14 配方与两次肩甲升阶；普通路余 `1/3/0/1`，桥钟余 `0/0/0/0`。
- 首胜留料不足、战斗中与未来序号均被拦截。锁写两次后内存和磁盘未变，重读沿用同一请求；即时重放及普通路追加 129 次装备请求后重放首笔均未重扣。

**复验与限制。** 工程根运行 `python -B .agents/plans/p4/next/G01/run.py --with-trail`，去掉末项复验双包。需 .NET 8、Unity 2022.3 引用与 `.agents/tmp/p4-baseline-1226/` 锁定输入。指纹覆盖解压并应用差分后的 C#、Campaign.json 和 [ForgeChecks.cs](ForgeChecks.cs)。战斗清场为注入事件；夹具仅补齐基线 `ShowBoss1`、`TickAtlas`、`ReloadRoster` 缺口。未验证完整工程、Unity 页面与真人操作。

**接入与回退。** J07 在独占副本依次应用 G02、`python -B .agents/plans/p4/next/G01/apply.py <副本根>`、J03。脚本自动复制 `Runtime/` 两份新增源码，并局部修改 `ProgressionService`、`CombatBuildFactory`、`CampaignHud`、`ForgePage`；`changes.patch` 仅供审阅，不重复应用。依赖 G02 的 `weaponForge` 与 `LegacyForge.TryQuote`；由 J07 补 meta、合 J04 并复验。回退从锁定副本重建，成对撤 G01/G02 和依赖它们的 J03 适配；隔离 v4 档，按 [G02 回退说明](../G02/progress.md) 恢复原版本副本。

token 用量或压缩阈值不可读取，无法精确判断 90%。
