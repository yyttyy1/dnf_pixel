# J48 · C3 星钥短杖抽换｜2026-12-26 上海

可直接双击 [星钥试装](index.html)。选择站立、行走、奔跑和朝向，拖动进度条停在任一帧，再点四档杖或卸下，动作相位保持。看同步对照：[12 秒动图](review/staves.gif) · [原大](review/native.png) · [握点 4×](review/grip-4x.png) · [城镇比例](review/town.png)。列从左到右为练习短杖、巡林短杖、暮铁杖、断门杖、卸下。静态图从上到下为斜站、右走、左走、右跑、左跑。

## 合流接口

- [index.js](index.js) 提供 `window.J48`，内容同 [index.json](index.json)。从 J48 目录解析 PNG 相对路径，按 `body → weapons[visualId].image → hands` 在同一原点依次绘制。重新合成时清空上一帧。`hands` 也含当前姿势位于武器前方的衣裙、头发、精灵和 FX，使用此层时不要再叠一次 J38 兔与闪光。
- G08 `itemId` 直接对应 J46 `visualId`：`worn_staff` 复现原星钥，`watchman_staff` 青叶半环，`tempered_staff` 蓝晶月牙，`gatebreaker_staff` 赤晶双环。`none` 为全透明 PNG。四杖分别有独立轮廓；[绘制源](source/staves.py) 以同一握点旋转。向左时持杖右臂转入后景，按 J38 每帧 `focus` 的深度插入，不翻转合成图。
- 主表按 `action + side` 筛选，`ms` 从 0 起，`durationMs` 每格 100。左右 `side=1/-1` 各有待机 60、行走 8、奔跑 8 格；两向待机沿用 C3 唯一斜站。`id` 区分方向，`key` 对应 J46，待机方向别名共用 `key`。[bridge.json](bridge.json) 另有 J38 起停、加减速、转向 64 格，按 `clip` 选用，衔接端点见 [J38](../J38/progress.md)。
- 256×192 左上原点，`ground=[128,179.5]`、`pivot=[128,192]`，`gripMain` 持杖点，`gripOff=null`，`gesture` 为另一手。每件 `tip=bow` 为星冠中心，`teeth` 为前端钥齿；卸下时三值为空。坐标已应用握点及角度，不需要额外变换。
- [原始透明层](layers/) 包含全部动作的独立后层、武器和前层；[五份分层 ORA](source/models/) 保留 C3 内部零件和四杖，默认练习杖可见，隐藏全部武器即卸下。其余姿势可由 [生成源](source/build.py) 和只读 J38 源重建。

## 复跑与范围

在 `D:/dnf` 使用本机 Python 3、Pillow 13、Node 24 和 Edge，按顺序运行。浏览器脚本可用 `CHROME` 指定本机 Chromium 路径。

```powershell
python -B .agents/plans/p4/next/J48/source/build.py
python -B .agents/plans/p4/next/J48/source/check.py
python -B .agents/plans/p4/next/J48/source/review.py
node .agents/plans/p4/next/J48/source/browser.mjs
python -B .agents/plans/p4/next/J48/source/manifest.py
```

[核验](checks.json)：主表 152 行、衔接 64 行、156 个不同键、569 张去重透明层。216 行 × 5 状态共 1,080 次合成，全数与 J38 图集核对后层、前层、练习杖和卸下结果；握点被前层覆盖，四杖露出的轮廓各不相同，精灵与 FX 无交叠。5 份 ORA × 5 状态回读一致。动图 120 帧逐像素回读通过。Edge `file://` 实测主页载入 442 张 PNG，暂停后 30 种选择均保留所选帧，恢复播放通过，0 脚本异常与失败请求。临时截图在 `.agents/tmp/p4-j48/preview.png`。

[输入指纹](inputs.json) · [输出清单](outputs.sha256) · [PixelCore 规格](DECISIONS.md)。只写本包与指定临时目录，`master@0ae590c`，未提交。已交龙、J46、J49；本包只验证离线角色层，Unity、存档换装、实机表现及真人美术验收由合流处理。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在此交接。
