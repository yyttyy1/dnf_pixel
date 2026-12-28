# 商店与拍卖 · 鼠标回归

按钮修正终轮：`preview-e6j9jb0l`，联合清单 `81c1741bdf4e3fe5b1f27568cc3ab88666a6d5e59639f413a78963a7d4844db7`。中文实机 `probe-d14yt22i` 51 项全部通过、保存退出 0，证据 `0ed18e5b37d4949d540002554ba7c1e6d519b595d0e72e8f05b82c5f8c84102b`。`19-gift-list.png` 原大 1280×720 图内框 y=465–524，取各段主体亮字（G>145、R>85）高度，礼包标题、说明、价格、购买的上下留白分别 20/20、22/22、21/21、22/21；此前偏下 4、3、3、3.5 像素，本轮 0、0、0、0.5。对照 `.agents/tmp/polish-market06/gift-alignment-d14yt22i.png`（上旧下新）及同名 JSON。三态 `tab-states-d14yt22i.png`。本轮只跑中文指针回归，未重录键盘视频。

按钮居中首轮：`python -B -X utf8 .agents/plans/p4/solo/PolishMarket06/mouse/pointer.py .agents/tmp/polish-join06/preview-4_55ky50`，`probe-8gmech03`。保留原有 49 项操作，另采选中买入的悬停、按住两张原图。51 项完成，保存退出 0，证据摘要 `ee426f5dc3b849091522b64b5db3984dbb4b909b010d537dc2fd20922b6b3938`。键盘录像与指针用同一份源码清单 `18205b24e1fa44248be328f741db5b223c01c8e9f9c3e40caf4945f7edc42b4c`。禁用减号、最大值、防穿透、确认只扣一次、Esc 取消、寄售和撤单正常，最终 41,200 金、14 矿。

`pointer.py` 用 `WinSword/QA` 的隔离驱动、`WalkQA/native.py` 对指定窗口截图，并以 PID 核对后的隐藏 Win64 Unity 子窗口接收 Windows 鼠标移动、左键按下及抬起消息。只有两次 Esc 走按键适配器。`Pointer.cs` 只观察页面、报价、背包和余额，并在指定时发送 Esc；不直接调用交易逻辑。测试种档为 `p4-sword-qa/journey-69ivvbe8/profile-readc4` 的独立复制，Lv.35、540 旧单位、暮铁矿 12、轨铜 9；开局按 54,000 金显示。使用 `polish-market06/qa04` 隔离玩家壳、专属应用标识和用户目录。截图和日志在 `.agents/tmp/polish-market06/mouse/`，属于六版源码实机预演，并非正式六版包。

运行：`python -B -X utf8 .agents/plans/p4/solo/PolishMarket06/mouse/pointer.py .agents/tmp/polish-join06/preview-obfjcra4`。脚本按首次点击、加减、最大、取消、Esc、确认的顺序操作；弹窗期间另点左菜单、返回和其他格，报价、余额、库存必须不变。每个点击仅一次，若存盘较慢则等待状态刷新，不补发点击。

初次预演 `preview-x65cmnp9` 的 `probe-wmq6a3hq`：已见 54,000→49,200→47,200；商店及拍卖均关闭弹窗后恢复列表。首笔拍卖确认时画面尚在保存，快照未能读到新状态，后续从独立存档读到余额 412 单位和轨铜 11，符合购入两份。此轮不算流程完整通过。
