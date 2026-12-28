# 南门、结算与按键 · 06 实机回归

2026-12-28，工作目录 `D:/dnf`。测试只使用 `.agents/tmp/polish-qa06/` 的独立玩家标识、空档与新目录；所有探针只编入临时副本。预演使用已验证的 `run-polish04` 资源和本次传入的 06 源，不等于正式构建。先跑 `verify.py`，子进程完全退出后再跑 `pointer/check.py`，同组只开一个玩家。

- 修正前联合工程 `preview-umbwt31h` → `preview-yxp7_wyf`：`evidence.sha256` 复算 81 项一致，清单 `3feb4e577ca0f41a1763005758769b6a5cb30ec7fb53622a0ac0ff037e07e4b1`。出生/回城 `(720,716)`、踩圈触发 `(720,746.345)`、关闭等待 64 帧、离开再进、首胜 6,000、重启存档、第一章 24,000 和八格奖励通过。旧鼠标 `pointer/rehearse-z_7qpmd8` 用的还是 `(720,648)`，不能当成本次出生点证据。
- `centering.py` 用 1280×720 原图中固定框体裁出字面，不计背景投影、字影及左右装饰，报告上/下间距和中心偏移（正数偏下）。旧图上/下：返回街上 18/10、路线 17/8、出发 26/16、回城 17/8；底栏 5 个图标按钮偏下 3.5–4.5px。
- `GateProbe.cs` 和 `verify.py` 已在首次建档前添加暂停、游戏设置、按键页与按键列表的输入及截图，验证仅交互一行绑定 Z，Esc 逐层返回。其余进度检查不变。

```powershell
python -B -X utf8 .agents/plans/p4/solo/PolishQA06/verify.py --preview .agents/tmp/polish-join06/preview-4_55ky50 --reuse .agents/tmp/polish-qa06/preview-yxp7_wyf
python -B -X utf8 .agents/plans/p4/solo/PolishQA06/centering.py .agents/tmp/polish-qa06/preview-n5ukmbvq
python -B -X utf8 .agents/plans/p4/solo/PolishQA06/pointer/check.py .agents/tmp/polish-qa06/preview-n5ukmbvq 0ab2d1ab4c98803b2f5e5754b018d59aa7f6a7e7e4e5cd8794741447e6113db4
```

正式版须以经验证的第六版 `raw.sha256` 文件摘要运行 `verify.py --raw <摘要>`，再用对应 `trial-*` 目录和同一摘要执行 `pointer/check.py`。

## 按钮联合预演实测

- `preview-4_55ky50` 联合稿 `6ea22a628815f39460947f50e2bb2c7aa8f0a9ea57d5c7421a06c60da9b4464d`，272 份源码匹配，使用 `preview-yxp7_wyf` 的已校验贴图。`preview-n5ukmbvq/evidence.sha256` 摘要 `4a68859ddc0851da3812bcfe1ea57097aad10117579059e1d4eb4f668c7ff9ac`。按键进入/返回、建档、进圈、圈内关闭 64 帧、离圈再入、首胜 6,000、回城出生点 `(720,716)`、重开 5 文件一致、第一章 4 胜共 24,000 金与 8 格奖励均通过。
- 原图 `fresh-gate.png`、`fresh-clear.png`、`extend-C1-04-clear.png`、`fresh-pause.png`、`fresh-sound.png`、`fresh-key-tab.png`、`fresh-bindings.png`、`fresh-book.png`，按键列表仅一行「交互 / 确认 / 拾取 [Z]」。`.agents/tmp/polish-qa06/centering-n5ukmbvq.json` 22 项有效字面中心偏移均在 1 px 内，传送与结算均在 0.5 px 内；返回 14/14、出发 21/21、回城与山道入口 13/12。底栏五个图标按钮上/下差不超过 1 px。
- `pointer/rehearse-wj4c769d/evidence.sha256` 摘要 `f1af26c4635d13aadaae49647213d5f5fd3da2b58fb488aea057afa3ad5ac26d`。鼠标 15 张原图；冒险册、角色、物品、商店、邮箱、回街、旧热区无效、锁定行无效、关页不重弹、踏出再入、出发均通过。两次踩门均为 `(720,746.345)`。
- 本组为隔离玩家中的自动输入和真实界面截图，未做真人手感评估。token 用量或压缩阈值不可读取，无法精确判断 90%。

## 多语言排版与按键分栏后 · 一次键盘回归

- 联合工程 `preview-2e62884j`，清单 `9db8f0db7711f36ca7c9028f810b970f046045a05f5dabae75fc30cd91aab326`，复用 `preview-n5ukmbvq` 的隔离贴图，产物 `.agents/tmp/polish-qa06/preview-3mkf8s6z/`，证据摘要 `573c4b49f96beb4615074aa2b956834426e8885baefdcb2b8b1310f8942ac3f7`。按键开关、两次进圈、回城 `(720,716)`、重启 5 文件、首胜及首章 4 胜、八格奖励均通过，播放器已退出；本轮未再跑鼠标。
- `fresh-bindings.png` 的两栏 19 行，以 37px 行内亮度≥148 的可见字面测得上/下 11/9→10/10；各行字高仍为 17px，亮字像素总数分别与前版一致，键名距右内缘 20px。`.agents/tmp/polish-qa06/binding-3mkf8s6z.json` 记录逐行原始数值。`centering-3mkf8s6z.json` 显示 `fresh-gate.png` 返回 14/14、出发 21/21，`extend-C1-04-clear.png` 结算回城 13/12，底栏五枚和路线与前次结果一致。此次使用默认中文界面。
