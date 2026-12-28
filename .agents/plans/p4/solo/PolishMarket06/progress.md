# 暮铃镇 · 集市交易实机记录

2026-12-28 按钮居中首轮：`preview-4_55ky50` 联合清单 `6ea22a628815f39460947f50e2bb2c7aa8f0a9ea57d5c7421a06c60da9b4464d`，272 份源码，沿用核验过的 04 QA 壳。`Flow.cs` 在每阶段 age 43 同步写游戏原图；`record.py --trial .agents/tmp/polish-join06/preview-4_55ky50` 产生 `preview-uvkdlcu_/` 27 张实机原图及 `test-al72rhl6/暮铃镇-商城与拍卖-六版预演.mp4`，视频 `fd280720670376b02e46c1388dc2b6fd24599423b5c32e7f80c57515e3ffb0d5`，证据 `3b45aeb665a39e89566c9f396dc6286dd29c4116df175f1877862572c0770ef3`。2,838 帧 47.3 秒全片解码，17 次反馈同步，12 张导出帧与游戏原图 RGB 逐像素一致。选中卖材料见 `0502-MATERIALS.png`（7.67 秒开始），交易弹窗见 `0302-CHECKOUT.png`、`1708-QTY.png`、`2198-REPRICE.png`。鼠标 `mouse/probe-8gmech03` 共 51 项通过；普通、悬停、按住三态见 `tab-states-8gmech03.png`。标准按钮居中，数字页最下方整行礼包文字轻微偏低已反馈。此片只作预演，正式版仍待通知。

上海 2026-12-28，`D:/dnf`，`master`。本组独占 `.agents/plans/p4/solo/PolishMarket06/` 和 `.agents/tmp/polish-market06/`。旧版与冻结工程只读。`mouse/` 子目录由指针验证组维护。测试只用 `p4-sword-qa/journey-69ivvbe8/profile-readc4` 的隔离副本，不写用户档、原包或外部服务。

`Market.cs` 只输入默认按键并读回操作结果。`Flow.cs` 采集 Unity D3D11 的 1280×720 画面、菜单、库存、账本和音效事件。`preview.py` 校验并复用 `PolishMarketVideo/flow.py` 与 `movie.py`，采集时只在本地 QA 副本替换应用身份、自动按键适配器、时间与录制驱动。每次复制新的角色副本，正式实录读取冻结工程的全量源码与已核验同版资源。`record.py` 逐帧核对账本、千分位、弹窗、购买、寄售、撤单和外观，使用项目原声事件同步回混并解码全片。Win64 采集中使用隐藏子窗口，不操作前台鼠标或键盘。

预演：`preview-os7nfr7u` 使用 `polish-join06/preview-x65cmnp9` 的 270 份交易合稿源码与 `run-polish04` 已验证资源（raw `0ab2d1ab4c98803b2f5e5754b018d59aa7f6a7e7e4e5cd8794741447e6113db4`）。2,838 帧全部核对通过。商店 54,000 → 买 2 份矿石支出 4,800 → 49,200；随机礼包支出 2,000 → 47,200，抽到星裂后手动启用。拍卖行初次弹窗后 Esc 返回，余额和持有不变。重开购买 2 份矿石支出 3,600 → 43,600；单价 1,000 寄售 2 矿再撤回，最终 16 矿。`0120-SHOP.png`、`0307-CHECKOUT.png`、`0405-PAID.png`、`0669-DESIGNS.png`、`0870-GIFT.png`、`1304-AUCTION.png`、`1713-QTY.png`、`2203-REPRICE.png`、`2333-POSTED.png` 均为该隔离预演的原始帧。正式实录以新构建为准。

```powershell
python -B -X utf8 .agents/plans/p4/solo/PolishMarket06/preview.py .agents/tmp/polish-join06/preview-x65cmnp9
python -B -X utf8 .agents/plans/p4/solo/PolishMarket06/record.py --preview .agents/tmp/polish-market06/preview-os7nfr7u
python -B -X utf8 .agents/plans/p4/solo/PolishMarket06/record.py <run-polish06 已通过 validated.json 的 raw.sha256 摘要>
```

若仅编码中断，使用同一正式命令追加 `--take .agents/tmp/polish-market06/take-实际目录`，重新验证后从已有无损录像继续。token 用量或压缩阈值不可读取，无法精确判断 90%；主会话统一交接。

鼠标验证：`mouse/probe-ocjxntdc`，04 隔离子窗口和 `preview-obfjcra4` 合稿，49 张鼠标检查截图，首次点击、加减/最大、Esc/按钮取消、底层格与侧栏阻断、礼包、拍卖购买和寄售撤回全部通过。该条路线拍卖买入 2 轨铜（6,000 金），最后是 41,200 金、11 轨铜、14 矿。详见本组 `mouse/` 记录。

716 出生、去 Z 最新预演：`python -B -X utf8 .agents/plans/p4/solo/PolishMarket06/record.py --trial .agents/tmp/polish-join06/preview-umbwt31h`。联合清单 `1305b09fc3d0442911b67a5546c67eb1e21867be7ffc388fa1aad491e7a8cf07`，272 份源码＋04 资源。无损源 `preview-_mj10r2l`，成片 `.agents/tmp/polish-market06/test-1dhj8eua/暮铃镇-商城与拍卖-六版预演.mp4`，视频 SHA-256 `30fd620c42f01748b488f57f75756ada5b6296c4659b77d98ab6819ba69a44e7`，证据 `32c727eab61ec2a39484fd4caf96b1ef6eec2863bf0900db20fb6f6a68d75199`。全片解码与核对 47.3 秒 2,838 帧，131 处 RGB 抽检最大通道平均误差 3.341，17 个同步反馈，2,270,400 组 48 kHz 双声道采样，峰值 −12.432 dBFS，0 静音包。目视检查 `0115-SHOP.png`、`0302-CHECKOUT.png`、`1299-AUCTION.png`、`1708-QTY.png`：默认 Z 仍可操作，提示已移除。1.22 秒商店、3.47 秒数量、10.37 秒数字、16.20 秒星裂、20.95 秒拍卖、27.02 秒取消、30.05 秒购买、38.10 秒寄售、42.55 秒撤回。此片只作预演。
