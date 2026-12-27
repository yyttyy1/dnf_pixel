# 暮铃镇 · 街道 HUD 对照（2026-12-27）

建议保留 **A 铜铃青釉** 为默认。南门 1280×720，按身份、任务、工具组、交互的外接矩形相加，旧版约 20.1%，A 11.5%，B 14.3%，C 16.9%。含组内空隙与装饰，不计居民名、临时对白；是布局占屏估计，不是像素遮挡率。看过[旧南门](../../../../tmp/p4-walkqa/review-lkovzxcr/south-gate.png)及[同版实拍](../../../../tmp/p4-towncapture/town-41vqu8ev/)的 `day-`、`night-` 三款、`A/B/C-site`、`walk-up`。未操作游戏，未测改键和真实手感。

1. **先让每个动作只出现一次。** B/C 到南门同时写「Z · 进前场」和「Z 查看南门路牌」，站点图证实下一屏还要选择出发。沿用 A 的分工：途中「向下 · 沿金点到南门」，到站「已到南门 · 目标：前场东侧白石」，只有可用按钮显示「[当前交互键] 查看南门路牌」。在街道 `RouteDirections(..., false)` 分支去掉 `JournalInteract` / `RouteKey`，保留地图说明、其他任务的 `Arrival` 和解绑时的「点击」。
2. **动作贴近对象，常用入口保持顺序。** B 的脚边按钮避开人物，保留；右侧自上而下与 A/C 对齐为「换景、跑步、地图、任务、冒险册、设置」，同步点击和提示。C 在 `walk-up` 右下仍有 372×88 的移动、菜单、保存和名册说明，初见后收起，悬停对应按钮再显示；有交互时优先显示动作。
3. **只改一句话就能消除孤行。** `day-A` 青棠提示末行只剩「下。」；可短成「白石旁有巡山偶，先看它脚下。」。保留头像和限时提示，不再占一条通栏。

官方 Steam 商店截图，逐图目视，仅作布局参考：

- [CrossCode 街市](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/368340/ss_4d1c860d8afea533b14a9a353831461c0df1071d.600x338.jpg?t=1788522282)：状态在左上，摊位标识贴近目标，留出主街。
- [Eastward 车站](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/977880/ss_bf8d65929d363f1b62f632d934eda94ef5188049.600x338.jpg?t=1782290198) / [集市](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/977880/ss_ddd76431b1df70e234494c92370e2391680c98ef.600x338.jpg?t=1782290198)：心形和资源分占对角，集市话框靠说话者。
- [Fields of Mistria 城镇](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2142790/9933944638583f30c37fc4a51977de639f86624c/ss_9933944638583f30c37fc4a51977de639f86624c.600x338.jpg?t=1797637383)：底部物品格与右下功能键分组，键名紧贴图标。
- [Sea of Stars 钓鱼](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/1244090/ss_2f011be3599c238ff5d240bdb2bb2879e27271f1.600x338.jpg?t=1796951944)：右下只列当前钓鱼动作；[Stardew Valley 节庆](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/413150/ss_10628b4a811c0a925a1433d4323f78c7017dbbe4.600x338.jpg?t=1786554168)：姓名、肖像、对白同框。这两张只参考对应情境。

宣传截图不能证明游戏默认隐藏任务、热键或有何动画；任务文案取舍来自暮铃镇实拍。外部图只存 `.agents/tmp/p4-townlookreview/`。token 用量或压缩阈值不可读取，无法精确判断 90%。
