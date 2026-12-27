# 暮铃镇 · 六位村民 v01 ｜ 2026-12-26 上海

12 款全身待机静态候选，供本聊天逐人看图。用户在制作中补充「村长剑士设计成中年人形象」「村长按50岁的形象设计」，据此两款村长约 50 岁，村庄剑士为中年。仅记录制作要求，不代表任何一款已通过。没写选稿回执、没有入图、功能接线或扩动作。

[总览](sheets/overview.png) · [原大](sheets/native.png) · [01–02](sheets/group-01-02.png) · [03–04](sheets/group-03-04.png) · [05–06](sheets/group-05-06.png) · [等比街景](trial/streets-2x.png) · [原大全镇对照](trial/town-1x.png)

|编号|A|B|笔触源|
|---|---|---|---|
|01 铁匠|红巾、厚手套，肩扛锻锤|火红马尾、铜护镜，钳夹烧红的铁坯|[forge.py](source/forge.py)|
|02 吟游诗人|羽帽、飞披风，横抱琉特琴|长辫缀羽、短外套，竖弹里拉琴|[music.py](source/music.py)|
|03 杂货铺老奶奶|银髻、圆眼镜、时果篮|花头巾、拐杖和背架，递小瓶|[shop.py](source/shop.py)|
|04 女魔法师|折尖帽、卷发、弦月杖|双环髻、短披肩、星盘法书|[mage.py](source/mage.py)|
|05 村长|镇铃徽、霜鬓和短髭，出示封印公文|侧分、半框镜与短须，抱镇簿提钥匙|[council.py](source/council.py)|
|06 村庄剑士|红缨钢盔、络腮胡，执铃盾与直剑|青衫高束发、灰鬓，横鞘按剑|[guard.py](source/guard.py)|

项目内参照：`maps/dusk-town-rework-v1/production-a/` 的 `districts-v02/world.png`、`stroll-v02/views/01-gate.png`、`09-turn.png` 和 `swordsman/2026-12-25/H11/`，以 `.agents/art/` 为根。人物从透明像素网格独立绘制；地图只用于试摆，步行图只核对脚点。无外来角色或贴片。[工艺说明](DECISIONS.md) · [输入指纹、脚点、尺寸](manifest.json) · [产物指纹](sha256.json)。

`source/layers/01A.ora` 至 `06B.ora` 为独立的 5–7 层 OpenRaster 可编辑源；`sprites/` 对应 12 张透明 PNG（64×64，脚底下缘 32,58），子目录 2x/3x/4x 单人放大。`sheets/lineup-1x.png` 至 `lineup-4x.png` 为同基线透明横排。试摆 1 世界像素对 1 角色像素，街景对照整体放大 2 倍，影子与标识单独合成。

从工程根目录以 Python + Pillow 和 Windows 微软雅黑运行 `python -B .agents/art/production-v1/npc-v01/source/verify.py` 可重绘并核对。实看了原大、放大、总表、分组、镇内全图和街景。修正锤头与头巾穿插、琴架挡眼、拐杖压鞋、钥匙齿、剑长和试摆遮挡。12/12 透明单人图仅 0/255 Alpha，无裁边和孤立块。已核对分层叠回、放大逐像素、总表与分组主体、全镇脚点及人物像素。每人可见高度含头饰 44–56 px，镇内边缘亮度差达到 0.08 的相邻边占比 96%–100%。未测实机。

前段运行 pixelcore 的 `round --start` 时误在根目录启动了绘图计时，工具同时写入系统临时指针。后续停用该流程；交付前只读核查该根 `.t0` 已不存在、临时指针已不指向该文件。未运行游戏或调度任务。token 用量或压缩阈值不可读取，无法精确判断 90%；本阶段只在此保留进度。
