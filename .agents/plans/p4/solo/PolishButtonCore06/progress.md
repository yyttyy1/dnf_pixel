# 第六版 · 公共按钮字面居中

父本 `.agents/tmp/polish-join06/preview-umbwt31h/Project/`；改稿仅 `overlay/Assets/Campaign/Runtime/Adventure/TownFrames.cs`，SHA-256 `3e76d0acc0129fc5d1dcac8e14a5725906e63fcee6a2e7b59cd6eb33a16ea972`。交由 `PolishJoin06` 和其他按钮组共同验证。

1280×720 Unity 原帧中，以主字可见像素包围盒和按钮外框中心比较，排除底部外投影：`.agents/tmp/polish-market06/test-1dhj8eua/0115-SHOP.png` 中四项商店页签（17 号）偏下 3 px，左导航（20 号）偏下 4 px；`0302-CHECKOUT.png` 的加减（17 号）约 3.5 px，`1299-AUCTION.png` 的禁用上一页（16 号）约 3.5 px。`.agents/tmp/polish-qa06/preview-yxp7_wyf/fresh-clear.png` 返回按钮（22 号）偏下 4.5 px，`fresh-gate.png` 出发（28 号）偏下 5 px。

`ButtonTextLift(size)` 按字号的 18% 取整；`ButtonText` 使用适配宽度后的字号，对文字和文字阴影统一上移。不改按钮背景、图标、点击矩形与按下时 2 px 位移，普通 `Text` 不套用。禁用与自绘按钮由其他按钮组复用。已核对父本 diff，尚待合流组编译与实拍组测量新截图。

token 用量或压缩阈值不可读取，无法精确判断 90%。
