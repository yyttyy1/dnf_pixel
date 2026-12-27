# 2026-12-27 · 五景剑士南门人物比例实机核对

两个 Windows 实包均已录制并核验。旧包 `run-uzww46nv` 构建的 137 件与清单相符，清单 SHA-256 `9bfc6268d587e42411b7918209ee40a01fa0b6ad3c03fbcd152c70d517e80615`，生产 DLL `38bf161c7aad7232514eb6f1d2b5554852b36396b1e4acc63cb6dd7403c15b0e`。原始目录及测试副本分别在采集前后校验。

实测在 `.agents/tmp/p4-walkqa/before-csag8a5i/`。`native.log`：D3D11 / GTX 1050 Ti、南门 8 层 2 遮罩、初行剑士 Lv.1。`inputs.json`、`record.json`、`frames.sha256`、`measure.csv` 记录版本、身份、输入和实测图像。独立副本只替换 `app.info` 与 `globalgamemanagers` 等长产品名；真实生产 EXE、DLL 与图集均未改。复用 WinSword/QA 的透明、无激活、穿透、离屏宿主，对已核对 PID 的唯一 Unity 子窗口发按键与跑步按钮消息，`PrintWindow` 取该子窗口客户区。未激活桌面，不读桌面屏幕，不使用全局键鼠，不接触正式档。属 Windows 实包自动输入采集，非真人。

`before.mp4` 1280×720、1 倍时间、无声、30 fps，解码 416 帧；`before.png` 十帧近景。13.85 秒墙钟时间采集 537 张原始 PNG，采样间隔中位约 25.0 ms，最大 50.23 ms。视频按原始时间戳就近取帧，不插值。方向键左行→不中断右行→停→短按右→上/下→斜行往返→点击跑步→左跑到墙→右跑松键减速→停。灯柱相对起点位移推得左边界 −52、回程松键后 +30→+35→+39→+41→+42→+43 地图像素。

仅测画面中央剑士白发亮区（RGB 红绿均 ≥207、蓝 >224，非完整头部轮廓）。0–0.75 s 待机，1.1–1.9 s 左走，2.46–3.17 s 右走，3.55–4 s 停步。对应亮区宽中位 44 / 65 / 65 / 44 px；横移脚点 y=448，到亮区顶部距离中位 92 / 114 / 114 / 93 px。侧身换帧时头身放大、服装和脸型突变可见。

修复版 `run-walk01` 的 137 件与清单相符，清单 SHA-256 `cd9acb9409789633d085efb58418549385c9259a6d6f034cb787879de3a32d56`，生产 DLL `1425512efab26caa475a5d160d596c85d497950d18823e616e6ebc576dd33b2b`。`.agents/tmp/p4-walkqa/after-v_mci4yn/` 留同版启动、输入和图像。D3D11 / GTX 1050 Ti 正常到南门，8 层 2 遮罩，Lv.1。547 张原图，采样间隔中位 25.01 ms、最大 41.46 ms。两次运行输入时间表相同，实际发出时刻最大差 24.799 ms，按真实时间对齐，并非同一游戏帧。

六张连续接触表覆盖新版 547 张采样。上述四段亮区宽中位 44 / 46 / 46 / 44 px，脚点到亮区顶中位 92 / 94 / 94 / 93 px。全片亮区宽 44–46 px，横移前 4.6 秒脚点到亮区顶 92–95 px。2.13 s 换向、3.45 s 收步，4–9 s 点按、纵移、斜行；9.44 s 点跑步，10.73 s 碰墙，13.33 s 刹停回待机。原先头身急增与服装突变不再可见；两向跑步、贴墙和松键减速时均保留短白发、蓝白衣和剑。回程松键后灯柱偏移 +31→+35→+38→+40→+41→+42→+43，区别于撞墙即停。只代表实拍的采样及初行剑士。

`.agents/tmp/p4-walkqa/review-lkovzxcr/` 成片 `south-gate.mp4` 原画 1280×720、`walk-comparison.mp4` 并排固定 3× 近景 1440×664，均为 1 倍时间、H.264/yuv420p、无声 30 fps，均全解码 416 帧、13.867 秒；`frames.png` 十帧对照，`review.sha256` 复核索引。已通知龙归档。

```powershell
python -B -X utf8 .agents/plans/p4/solo/WalkQA/record.py --case .agents/tmp/p4-walkbuild/run-walk01
python -B -X utf8 .agents/plans/p4/solo/WalkQA/report.py before-csag8a5i after-v_mci4yn
```

token 用量或压缩阈值不可读取，无法精确判断 90%。本组只写 `solo/WalkQA` 与 `p4-walkqa`，总交接由龙汇总。
