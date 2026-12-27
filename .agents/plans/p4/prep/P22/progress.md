# P22 · 共用设置与恢复增量（J34/J35 输入）

2026-12-26 上海，D:/dnf，master @ 0ae590c。交付 [P22.patch](P22.patch)（8 个战役源码文件）、[验证入口](check.py)、[回放](Events.cs)、[引擎事件替身](Offline.cs) 和 [结果及指纹](results.json)。只写本包和 `.agents/tmp/p4-prep-p22/`，未合入根工程，未运行 Unity / Player，未提交。此为离线交付。

- 双人大厅、房间与练习战右上角有“本机设置”，F1 已被改绑就显示空闲 F7/F9/F11，均占用时只留按钮。复用 J22 的 `TickLobby(!PreferencesFrame())` 和 `CoopDuel.Tick(delta,allowInput)`，双方继续处理心跳与战场快照，本机菜单期间只提交空操作；按住攻击关闭时须松键再按。设置内 Esc 只退一层；返回后依然保留大厅原有逐级退出。不会改动单人暂停规则。
- 显示切换请求尚未落到窗口时失焦，也会显式发出回退请求。试用、回焦及保存时更新显示范围，原尺寸不可用时改用安全窗口；试用还原回“试用显示”，保留移至“保存并返回”。不让极小窗口坏值在正常屏幕上通过检查。音效试听检测已有输出状态并提示不可用，写失败停止试听，恢复音画草稿。
- 改键增加鼠标“取消录入”，冲突选择等启动键释放；写入改用独占临时文件、重读比对、原子替换，保留上次文件和多次损坏原件。写锁时遵循《输入方式与改键》和 v1 预览：本局按键可用、磁盘原件保留；返回按键页可点或键盘选择“重试保存按键”，不需再次改绑。取消音画不撤销改键。

## 复验结果

仓库根执行下列命令。脚本按 `candidate.sha256` 校验每个读入的战役 C# 文件，复制到本包全新私人目录；第一条在 J23 上原样接 J22 并沿用 J43 对首章限制的适配，第二条复核包含 J22 的 J43 快照。先正向/反向检查补丁，使用本机 C# 9 编译器和已安装的引用合编战役，再用 Mono 运行事件验证；最后反向应用并比对所有源码字节。日志、合成档、delta.tsv 在对应本地 `events-*` 目录。

```powershell
python -X utf8 -B .agents/plans/p4/prep/P22/check.py
python -X utf8 -B .agents/plans/p4/prep/P22/check.py --stage j43 --pin 628ff87bf52bab4fbdd73646a820e5de28c76dc551ecc9e2036d1510a0276b73
```

| 来源 | 运行目录 | 编译 | 回放 | 反向恢复 |
| --- | --- | --- | --- | --- |
| J23 + J22 | `events-kmvgy_zj` | 164 源 | 104 项通过 | 全部相同 |
| J43 快照 | `events-3i0kxyss` | 169 源 | 104 项通过 | 全部相同 |

两次同一套 104 项，均有 M4Game 原有 3 个未使用字段警告。回放直接调用 `PreferenceStore`、`InputSettingsStore`、`KeyBindingOverlay`、`SettingsSession/Hud`、`CampaignSounds/Mixer`、`TownAtlas/LobbyPage`、`LobbySession`、`LanPeer`、`CoopDuel/BellLink/BellRaid`。实际临时文件写锁、中文路径、重读、连续损坏、已成功提交后再失败，及 127.0.0.1 两席开房准备到 120 Hz 练习战。屏幕、时钟、音频设备、按键与 GUI 点击为合成事件；只比较实际房主收到的攻击标志，不以护盾未破时的挥剑动画判断。未接触真实档。

SHA-256：J23 清单 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22`，J22 补丁 `25aea88b8dfb726b38c8afca854a66013999e742e90b7bf9dcf28b111f930bd7`，J23 compile.rsp `95bfcfdb17de8154eba495043f590e6e190f00e2b5806591ab2f8156c707c330`。J43 清单见命令；只读参考 J25 清单 `5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d`，v1/settings-preview/menu.js `23f3b69c7413a7cf00498cb5a5ea9f0469b4f3c86b9a54bd2a97d602707693b6`。`results.json` 按路径列应用前后 SHA-256。

## 合入和回退

先接 J22/J43（已有 J43 时不再接 J22）及同版合流，J26/J33 锁版后可按 `--stage j26 --pin <SHA-256>` 或 `--stage j33 --pin <对应清单 SHA-256>` 在隔离副本重验。发布数据根由 P30 决定，本包继续读 `M4Game.DataFolder` 下同层 `input.json` 与 `preferences.json`。仅由合流者在候选副本根对本包绝对路径执行 `git apply --no-index --check`，通过后去掉 `--check` 应用；回退加 `--reverse` 先检查再应用。遇上下文变化先重核相邻页签、首章职业锁、J43 脱困及大厅输入，不强套。无新增配置版本、场景或资源，反向补丁不碰个人档。

J34/J35 仍须同版复核正式远征入口、实体双机、角色切换和安装目录只读，真人键鼠、输入法、低帧率、实际多屏切换、缩放与热拔、声卡恢复及听感。回环仅覆盖当前双人练习，未证明未来远征快照；尚无独立主菜单宿主。token 用量或压缩阈值不可读取，无法精确判断 90%。
