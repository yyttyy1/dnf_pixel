# 伤害数字负距版 · 商城与角色回归

独占 `PolishLookQA04/` 和 `.agents/tmp/polish-lookqa04/`。使用新建的私有 Win64 D3D11 子窗口、独立产品身份和测试档，输入通过适配层、名册按钮回调和窗口点击进入。宿主包和旧测试档只读，测试 DLL 仅放在私有副本。程序从已通关的 `polish-qa/rewards-gbvpu280/profile-extend`（120 金，另有一位初始角色 0 金）和 `polish-qa/trial-n410d443/profile-reopen`（30 金）复制两套测试起点，不改金币或抽取结果。

- 旧版预演 `preview-all-boq1o2c2`：第一版资产 + 第三版源码，非正式负距包。键盘开包顺序为街机、珠露、星裂、炽锋，120→100→80→60→40，集齐后拒购，六套逐一启用。F2 名册切至初始剑士，四套仍锁定、余额不足拒购，可启用免费霜棱；再切回原角色仍为街机。重启后 8 个文件逐字节一致。两份角色完整存档字段差异与预期相符。30 张图，证据清单 `6e9a422b6a7b1a266160c72ac2e559c76b215acc618749f7b076e1bc9aecb422`。
- 第四版入口检查 `run-polish04/polish.sha256` 摘要 `08056f034dd792e160fe93874753a74fac0dda55332b0f855010743ad91ff916` 及对应 `inputs.sha256`，37 件全部匹配。正式验收还需构建组确认的 `raw.sha256` 文件摘要。

执行命令（工程根目录，替换 `<raw>` 为经确认的摘要，`<trial>` 为首个命令生成的 `trial-all-*` 目录）：

```text
python -B -X utf8 .agents/plans/p4/solo/PolishLookQA04/verify.py --raw <raw>
python -B -X utf8 .agents/plans/p4/solo/PolishLookQA04/Mouse/pointer.py <trial> <raw>
python -B -X utf8 .agents/plans/p4/solo/PolishLookQA04/battle.py <trial> <raw>
```

鼠标检查 17 个画面与状态。对战检查同一首胜档分别使用默认和开包后手动启用的数字打 C1-02，比较各击的时间、位置、数值、种类、连击、渲染像素和战后存档；独立战斗自然生成的结算请求 ID 允许不同，但两份均须是 C1-02 回执。
