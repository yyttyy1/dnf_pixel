# M5-A · 双人创房演示

[打开离线界面](../../../tmp/m5-m5-room-create-ui/index.html) · [桌面截图](../../../tmp/m5-m5-room-create-ui/list-1140.png) · [窄屏截图](../../../tmp/m5-m5-room-create-ui/list-390.png)

直接用浏览器打开 `index.html`，无需启动服务。固定为双人、第一章 01 演示入口；没有真实发现、监听、联机、战斗、结算或存盘。房间、密码与准备状态只存在当前页面内，整页刷新恢复三间示例房。

1. 房主：创建房间 → 输入名字和可选密码 → 确认创建 → 队友加入 → 队友准备 → 准备 → 确认开始。修改设置会清除双方准备；队友离开会清空队友席位并取消房主准备。关闭房间后回列表。
2. 客机：第一间公开；第二间同名但编号不同，演示密码 `1234`；第三间已满。选择加入，尝试错密、重试、准备、取消准备、退出。大厅的演示按钮可触发房主关闭；列表的演示选项可触发过期房间或下一次连接失败。
3. 支持鼠标和 Tab / Shift+Tab、Enter、Esc。独立桩通过只读 `CharacterSelection.current()` 形状取当前角色；没有预置接口时使用虚构的“晚风”剑士。未加载任何待选外观或真实角色数据。

## 复验

在工程根目录执行 `node .agents/tmp/m5-m5-room-create-ui/verify.mjs`。本地 Node 24 与 Edge 无头模式验证；可用 `M5_ROOM_BROWSER` 指定 Chromium 可执行文件。仅验证器与自己的临时浏览器实例通过本机调试通道通信，候选页面没有网络请求。输出 [verification.json](../../../tmp/m5-m5-room-create-ui/verification.json) 和两张截图。若本地临时文件丢失，可复制本目录 `candidate/` 中的文件至 `.agents/tmp/m5-m5-room-create-ui/` 后复跑。

详见 [状态表](state-table.md)、[错误与流程矩阵](error-matrix.csv)、[进度与限制](progress.md)。
