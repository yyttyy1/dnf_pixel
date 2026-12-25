# U4.1 离线检查表

| 检查 | 结果与证据 |
|---|---|
| 九点 × 双态 | [断桥](checks/broken.png)、[修桥](checks/open.png)。9+9 站位逐个比对 `hud-trial/results.json` 最近可达锚、`unity-trial/walk.tsv` 与 `hud.tsv` 文案和框。钟楼 (586,164)，桥前 (124,248)，桥后 (108,248)。左上原点，地图 y=360−游戏 y。 |
| 南门 | [四站](checks/gate.png) 用 `unity-trial/player` 相机原图。脚点地图 y 为 307、308、324、326，对应设计 y 为 616、444、444、隐藏；框 508×46，横向与角色完整画布相交且 y≥308 才抬升。所采点无提示框压脚。全图各态 874 个风险脚点是 `hud-trial` 既有结论，U4 未重跑全图。 |
| 六设施 | [对照](checks/facilities.png)。道场新档 1 房与已开 3 房；公告新档、获绳、桥路已通、钟路救援；[休整前](preview/inn-before.png)与[营业后](preview/inn-open.png)；工坊和仓库直接合成 U3 透明内页 `[36,76,1208,588]`；山门只列已开放路线。 |
| 修复和传送 | [对照](checks/routes.png)。`bridge`、`clock` 各有 `short` 缺材料、`confirm` 可确认、`locked` 反选锁定、`done` 已修。只在 `unselected` 且持绳时可确认；默认焦点取消。传送点 `teleport.mountain_road` 或 `teleport.old_tower` 随路线显示，共用进入按钮，无额外传送操作。 |
| 救援 | [裂墙和公告](checks/clue.png)、[同站双路线](checks/lamps.png)。两路均能触发。普通只亮门灯，救援点亮全街和归灯层，(562,274) 原提示消失。揭晓词只在 `board-hidden`；NPC 后置，未新增。 |
| 返回 | [旧门铃、重练和返回](checks/return.png)。只展示正常战败/成功交接，非完整 U2 战斗界面。结算受阻状态另见 U3 和 M4 方案。 |
| 文案 | [原版长文](checks/long-copy.png) 660 宽试排；[最长提示](preview/open-clock.png) 右 Shift 键帽 128 + 间距 16 + 文字 270 = 414，内宽 476。自动核对 U4 1004 行间的相交、图标盖字、文字出界，372 个字符常规/粗体均不缺。U3 以内由原包自行验字。 |
| 窗口 | 1280×720 原尺寸；[1024×768](checks/gate52-1024x768.png)、[1920×1200](checks/board-hidden-1920x1200.png)、[1680×720](checks/open-clock-1680x720.png)、[640×360](checks/routes-clock-640x360.png) 等比居中。缩放图是合成后的离线重采样，640 下正文仅 9 px，阅读偏吃力，待实机评估低分辨率策略。 |
