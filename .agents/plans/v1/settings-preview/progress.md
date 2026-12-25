# 统一设置菜单 · 离线预览

2026-12-25 上海，`D:/dnf`，`master` @ `ffbfc53`。独立界面候选，未提交。按[版本计划 §6.5、§8](../../../../docs/版本详细计划书-v1.md)、[设置契约](../../m4/play-settings/contract.md)和[音频设置汇合候选](../../m4/play-audio-join/README.md)制作。

双击 [index.html](index.html) 即可操作，保留同目录的 `menu.css`、`menu.js` 以及在仓库内的相对位置。页面只读引用[用户通过的暮铃镇 v02 全景](../../../art/maps/dusk-town-rework-v1/production-a/districts-v02/world.png)（[回执](../../selections/town/progress.md)）。边框、按钮和图标为本页原创 CSS / 内嵌 SVG，未导出为正式素材。

- 打开即为镇内设置。方向键上下移动，页签上左右切换，滑条上左右每次调 5，Z 确认，Esc 返回，M 只切换音效。也可用鼠标拖动和点击。取消或保存后焦点回原入口；再按 Esc 暂停，选择「游戏设置」可从暂停页重新进入。
- 声音和显示共享草稿。音量默认 80 / 60 / 80，保留各轨静音前的数值。试听仅在主动点击时用 Web Audio 合成一次短噪声敲击，音乐显示混音值，无音乐播放。显示试用仅模拟 4 档尺寸和 2 种模式。保留后仍须保存，超时、失焦、窗口大小变化或主动还原仅撤回本次显示。取消或写失败恢复进入值。
- 按键按 [M4 动作表](../../../tmp/m4-play-world-join/Project/Assets/Scripts/Input/InputActionCatalog.cs) 展示 17 项，包括 F/G/H，数字 1–6 预留。录入时物理 Esc 取消；冲突可交换、覆盖或取消。导航缺键时启用方向键、Enter、Esc。按键独立即时保存，音画取消不会撤销按键。三页默认仅作用当前页。

## 回放与证据

在仓库根运行 `node .agents/plans/v1/settings-preview/replay.cjs`。回放需要本机 Edge 与 Playwright（本机已有，脚本也可用项目可解析的安装），使用隔离临时浏览器上下文并关闭网络。双击体验无需安装依赖。可在本地页面地址后加 `?fail=preferences&after=1` 让第二次保存音画失败，`?fail=input` 让首次改键保存失败，`?silent` 模拟无法试听，`?pause` 从暂停入口进入。

离线 Edge 1280×720、960×540 共 **9 组通过**，含键盘保存与暂停返回、鼠标拖动与移出、快捷键改绑、冲突处理、静音、按页恢复、失焦事件、缩放回滚和写失败。先保存总量 50%、窗口 1600×900，再注入失败，旧值可恢复且可再次保存。真实等待超时后回到此前保留的 1600×900 及「试用显示」焦点。详见[结果](../../../tmp/v1-settings-preview/result.json)、[声音](../../../tmp/v1-settings-preview/sound.png)、[显示](../../../tmp/v1-settings-preview/display.png)、[按键](../../../tmp/v1-settings-preview/bindings.png)、[冲突](../../../tmp/v1-settings-preview/conflict.png)、[倒计时](../../../tmp/v1-settings-preview/trial.png)、[写失败](../../../tmp/v1-settings-preview/rollback.png)。

## 边界与接入

预览的保存仅在同一页面内保留，刷新即清空。没有读写用户偏好或角色档，没有改变系统分辨率，未接 Unity、C#、战斗或正式音频。试音请求通过不代表真人听感；失焦用合成窗口事件验证。未覆盖真实设备、多屏、系统快捷键、重启持久化、磁盘异常、游戏输入隔离或完整战斗流程。

接入组可将声音与显示草稿交给 `SettingsSession`，恢复单页分别用 `PreviewAudio` / `PreviewDisplay`，避免调用会同时重置两页的 `ResetDefaults()`。改键交给现有 `InputRouter`，不要把网页物理键码当作 `InputActionId`；显示倒计时、实际屏幕核验和菜单焦点由宿主维护。唯一汇合组还需在新副本验证真实保存、无设备恢复与人工键鼠试听。token 用量或压缩阈值不可读取，无法精确判断 90%。
