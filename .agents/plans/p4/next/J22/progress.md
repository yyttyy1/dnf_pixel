# J22 · v0.8 名册与双人直连大厅

**开发验收通过，可接 J24。** 只读 J16 `built-input.sha256` = `f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60`。用 152 份源文件在私有目录重建、正向应用 [J22.patch](J22.patch)、检查反向可应用，按 J16 Windows64 编译引用和宏完成 C# 9 联编。仅有 M4Game 三处既有 CS0169；未启动 Unity 或 Player，未改根工程或玩家档。

## 操作与恢复清单

| 路径 | 期望与结果 |
|---|---|
| 街道 → 名册 / 双人大厅 | 鼠标沿用冒险册页签；键盘默认 F2 / F3。遇改绑让出原键，分别查 F6/8/10/12 和 F7/9/11，无空键则隐藏对应提示。站点、设置、暂停或输入法组字时不抢键。已验站点、F2/F3、两键改绑与 F6/F7、模拟换图拦截。 |
| 名册 → 编辑 / 确认 | 沿用原名册的上下 / Tab、Enter、鼠标。新 Esc 先清草稿并退浏览，再退街上；离页也清表单。已验创建中 Esc 的状态回退，不替代 J20 真实角色切换、写锁或双损测试。 |
| 连接表单 | Tab / Shift+Tab 在昵称、端口、房名、地址四框循环；Enter 建房，Shift+Enter 加入，鼠标对应两按钮。已验中文组字不误提交或退页、非法端口、空房名和错误地址。 |
| 重名、准备、开战 | 以 01 房主 / 02 队友与「你」区分重名；Enter 或按钮准备及取消，只有双方已准备的房主可 Shift+Enter 或点击开始。已验同名、取消、客机无开战按钮、失焦不送操作。 |
| 满房、关房、重连 | 实际第三端被拒，前两席不变。首客进入后监听已关闭，无法确知满房或关房，提示两种可能及检查地址端口后重试。房主关闭后客机退表单，原地址可用；原两端可重新组队且准备清零。 |
| 返回与隔离 | Esc 练习 → 双人房 → 连接表单 → 街上；鼠标可返回、离房、关闭房间、切页。双方均能退，离房后恢复原后台运行选项。仅直连双剑士练习；无房间浏览、自动续局、正式掉落等空入口。大厅只取 `RosterName` 显示名，练习与网络四源可独立编译，无战役存档或奖励依赖。 |

## 复跑与边界

工程根运行 `python -B .agents/plans/p4/next/J22/Validation/check.py`。可选 `--only campaign` / `recovery` / `duel` / `input`。每次在 `.agents/tmp/p4-j22/check-*/` 新建副本，先逐一核对 152 份输入。完整运行 `check-ci_anxz3`，见 [结果](Validation/results.txt)、[五份输出指纹](changes.sha256)。

- [InputReplay](Validation/InputReplay.cs) 用真实 `TownAtlas`、`LobbyPage`、输入配置、传输与会话，模拟 IMGUI 事件、外围战役、名册字段和战斗视图；只在 UI 测试副本将默认绑定地址限制为 `127.0.0.1`。验证按钮坐标与事件流，未验实际字体、输入法时序、屏幕显示或接入 J42 后的真实场景。
- [LobbyRecoveryReplay](Validation/LobbyRecoveryReplay.cs) 用真实 TCP 三端回环验证错误恢复；[LobbyReplay](Validation/LobbyReplay.cs) 用原会话、传输、双钟规则和同步层，实测五轮、双向帧、双方返回、战中断线重组、2 次破盾、422 + 438 伤害、1865 tick、重试满血和客机返回。时长受系统调度影响。J24 续做互换房主、抖动、救援和断线复验；实体双机和真人试玩后置。

## 合入与回退

1. 从 J16 复制独立工程。在副本目录用 `git apply --no-index --check <J22.patch绝对路径>`，通过再去掉 `--check` 应用。补丁 SHA-256 `25aea88b8dfb726b38c8afca854a66013999e742e90b7bf9dcf28b111f930bd7`。仅改 CampaignHud、TownAtlas、LobbyPage、LanPeer、CoopDuel；既有 `Update → TickAtlas`、`DrawAtlas → DrawLobby`、销毁断开链无需重接。J20 的 RosterHud 保留原字段，未覆盖该文件。
2. **先 J22，再 J42**。J42 的应用脚本检测 `partial void BlockAtlasShortcut(ref bool blocked);` 后接入候钟埠和换图期间的拦截。J43 / J26 须复核 F2/F3、可见按钮与返镇恢复。J24 可直接用独立 J16 + J22，不需等其他包。
3. 回退时若已接 J42 先撤该接线，随后 `git apply --no-index --reverse --check <J22.patch绝对路径>`，检查通过再去掉 `--check` 反向应用；或重建独立 J16 副本。没有配置表、协议、存档格式或资源迁移。
