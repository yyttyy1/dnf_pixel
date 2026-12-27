# 暮铃镇 · 双职业离线试衣镜

2026-12-26 上海，D:/dnf，master@0ae590c，未提交。仅写本目录和 `.agents/tmp/p4-fitting/`；未运行 Unity 或 Player，未访问游戏档。token 用量或压缩阈值不可读取，无法精确判断 90%。

- [玩家页](index.html)：直接用 Edge 打开。斜站起步，点击左右按钮或按左右键依次看右侧、背面、左侧、正面，支持逆转。双职业可试四把武器、空手和六种皮肤颜色，剑士另有两件上衣。页内切换职业保留双方各自的搭配、方向、呼吸相位，刷新重置。玩家页没有开发入口。
- [开发 / GM](gm.html)：保留剑士横斩、召唤师走跑、双职业站街；播放、暂停、拖动、前后帧、命中帧、¼ 速、转身、握点放大、全身 / 去武器 / 仅武器。站街用相同的五档方向，其他动作看左右两向。
- [合成与时序](DECISIONS.md)：沿用 `../../next/` 中角色索引及 `J55/palette.js`，留在原目录结构内使用。浏览器无需本地服务器、读盘授权、网络或禁用安全策略。`standing.js`、`actions.js` 内嵌原分件的无损裁片，按原坐标还原后调用 `J55.apply`。美术变更后在本目录执行 `python -B pack.py`（Pillow）：站街 983 条路径 / 481 块，其他动作 554 条 / 428 块。背景和标题灯来自项目 `.agents/art/maps/dusk-town-rework-v1/production-a/` 的 `layers-v02/variants/clock-all-inn.png` 裁区 (510,212,896,478) 与 `props/parts/bell-lamp.png`。

`node check.mjs` 已用本地 Edge 独立临时配置、`file://` 实跑通过。两职业各五向六色，60 组实际画布颜色差异和 Alpha 保持；每向四种武器与空手均有区别，剑士双袖不同；快切、回转、相位及换角隔离、玩家无调试控件。GM 验证命中帧、逐帧往返、握点变化、横斩镜像、拖动、分层、空手、站街、走跑、¼ 速时钟。320 / 375 / 1280 CSS px 页面无水平溢出，未捕获脚本异常。仅为离线自动检查和截图复核，未做真人手感或游戏内验收。

本机截图：[玩家](../../../../tmp/p4-fitting/player.png) · [剑士右侧](../../../../tmp/p4-fitting/sword-profile.png) · [召唤师](../../../../tmp/p4-fitting/summoner.png) · [375 宽](../../../../tmp/p4-fitting/small.png) · [320 宽](../../../../tmp/p4-fitting/mage-mobile.png) · [GM](../../../../tmp/p4-fitting/gm.png) · [GM 窄屏](../../../../tmp/p4-fitting/gm-small.png)。
