# J26 · 双职业开发候选封装 · 2026-12-26 上海

**集成席已冻结开发版与发布模式对照。** `D:/dnf`，`master@0ae590c`，根工程仍 J07。验证席只读取开发版 `T/Project`，其中 `T=.agents/tmp/p4-j26`。两版只收 `Assets / Config / Packages / ProjectSettings / Tools`，按相对路径排序，以 `SHA-256 + 两空格 + 路径 + LF` 形成 `Project` 同级 `candidate.sha256`。

| 模式 | 目录 | 项数 | candidate.sha256 的 SHA-256 |
|---|---|---:|---|
| 开发 | `T/Project` | 2,165 | `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e` |
| 发布对照 | `T/release/Project` | 2,154 | `951819aa3da2fcd8b80f8c0e5279ad5de135cb62fddb27dca48c2ba01bfdb4b6` |

集成边界为 J51 已签的 `.agents/tmp/p4-j51/run-or8efuam/{development,release}/Project` 五目录，各自逐件比对 J50 + J51 后新复制。前者 2,080 项 `a525d2ff…b7aa`，后者 2,069 项 `91d7834e…d00f`。相对起点的完整差分为 [开发 144 项](development.sha256)、[发布对照 143 项](release.sha256)。当前开发验证锁定首行。独立验证结果以 Routes、Replay、Growth、Town、Looks、Pair、Final 各席及龙的验收为准；集成席未代跑、代签。召唤师保留单人测试席，`TownAtlas.TestSeatLocked` 限制大厅和剑技道场，F3 与统一开页入口均保留，仍可单人换装。未验实体双机，未放行混编。

## 接线与检查

1. [compose.py](compose.py)：`J52/join.py` 以 J23 为祖先叠入 J25 终版 `5ed7cac7…102a7d`，两版同一 46 项差分。共享的 M4Game、CampaignHud、TownAtlas、RosterHud、SummonArt、FinaleStage 均走原接线器。再 `J52/apply.py`，仅开发加 `--lab`；开发 2,105 项 `4ba2c7e52259130372de2909340d41c07144af9a7b0825e0e00b728d631e5611` 与上游签收值一致，发布对照 2,094 项 `49f0acb2…6749`。保留真实 HoldTicks、双职业终局绘制和试衣镜。
2. `J43/apply.py --joined` 一次叠入 61 项城镇差分，共享七处接点，接后 2,149 / 2,138 项；按职业替换回响文案，底边分左右栏给南街回阵牌留中间区域。J43 已含 J22、J39/J40、J42（取 J41），未重复贴包。
3. P07 导入 P04–06 真图和播放表。旧 J16 锚点 `monsterFx.Dispose()` 在合流源码前面已有 `summoner?.Dispose()`；只在接线夹具临时还原旧锚点，完成后精确放回原释放语句，再加 `chapterFx.Dispose()`。M4Game 订阅当前 `game.Battle`，CombatSliceView 构造、绘制、隐藏、释放俱全。最终两版 `p07.sha256` 同为 18 项 `83de6951…0f493`；16 个新增文件逐项等于 P07 `verify-cw_ciy3y/changes.json`，另两项为合流后的 C#，以 `p07.sha256` 为准，不直接取 P07 中间接线副本。
4. [freeze.py](freeze.py)：两版 `node Tools/export-campaign.mjs --verify`、`--tables --verify`、`node Tools/export-config.mjs --check` 通过。50 级、16 关、6 试炼节拍。用 J56 编译入口和 J16 Win64 托管引用，两版各 182 份战役源码，仅 M4Game 三条既有 CS0169。GUID 唯一且无缺失或孤立 meta：722 / 715；Resources 唯一键 287 / 283；Campaign 场景 14 个引用均可解析，配置指向 `Assets/Data/Campaign.json`。
5. [effects.py](effects.py)：`T/replay-_2j7b2_y`，冻结版 19 份战斗和表现源、1 份战役表、6 份实图和播放表，另用 P07 原 `Sink.cs` 与 `Replay.cs` 离线替身。`mine 7/68`、`rift 4/42`、`court 13/110`；实跑 `PASS: 24 cue bindings; 220 slices; 3 renderers`。不代表 Unity 实际遮挡、导入或缩放通过。
6. [proof.py](proof.py)：2,152 项逐字节相同，开发多 [11 项 lab 文件](lab-only.sha256)；共有的两份 J56 五向站街 `index.json` 仅相差 `key/grip/off`，去掉这三字段后召唤师 300 帧、剑士 30 帧及其余数据完全一致。开发编译产物含 `ToggleLab / DrawWardrobeLab / TurnLab / 动作检查`，发布对照均不含。没有构建或发布 Player。

## 复查与回退

仓库根使用 Python 3.13、Pillow、Node、.NET 8 及本机 Unity 2022.3.62f3 的托管编译器与 J16 引用。第一条只读核实原件、输入、差分、冻结工程；第二条在 `T/rebuild-*/` 从两份 J51 新建私有目录，接线、核导表、编译、对照锁值、回放图集、重建两份回退包。上游 `tmp` 原件须在本机，缺件即停。

```powershell
python -B -X utf8 -u .agents/plans/p4/next/J26/check.py
python -B -X utf8 -u .agents/plans/p4/next/J26/rebuild.py
```

`T/rebuild-7l4g8lfw/` 已按第二条从头复建，两版 `candidate.sha256`、`replay-8uz552wb/inputs.sha256` 与 `proof-yq9r3_18/` 的两份回退压缩包均逐字节复现，退出 0。

[evidence.sha256](evidence.sha256) 相对本包顶层；[upstream.sha256](upstream.sha256) 31 项相对仓库根；[originals.sha256](originals.sha256) 29 项相对 `T/`，含两版输入、阶段清单、编译记录、P07 及回退。`T/proof-wjp2w1rh/rollback-{development,release}.zip` 已分别在同目录下两处新 `Project` 实际解包，五目录 2,080 / 2,069 项逐字节等于对应 J51 起点。回退时弃用异常副本，取对应压缩包放入新目录，核对 `source.sha256` 后使用。不得逆贴已冻结候选或回滚玩家存档。

仅写本包顶层与 `T/`；无真实档、Unity、Player、发布、提交或其他席目录操作。手感、最终美术、Unity 实机、实体双机及真人仍待后续。token 用量或压缩阈值不可读取，无法精确判断 90%；按本席独占范围在此交接。
