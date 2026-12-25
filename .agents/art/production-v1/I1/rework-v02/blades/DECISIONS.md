Deliverable ui · I1 v02 / 四件武器与同姿佩戴
Anchor none

FRAME 24×24 的透明图距四边各 ≥1 px，原框 32×32 内偏移 (4,4)，最近邻 1×、2×、4×。手持图在 256×192 原格内，脚下 pivot (128,192)，源像素 32 PPU，另比城镇 0.44×、战斗 1× 和放大稿。
OPENING VIEW 同一把武器看原框内的新旧图案和新稿实握。图标统一朝右上；手持角度从原待机主手向右下出锋，越长越展向前方，尖端不沉入画幅底边。
INPUT 用户要求四把重做，允许太刀及略长刀身。只读 Item.csv、U1.1、I1 v01、outfit-motion-v01 第 38 格 (i00) 与 IdleV2 原图；不作选稿。
VIEWS 原待机、旧制短剑、巡林人短刃、暮铁长剑、断门锋。四条设计线依次为红布结旧银直刃、叶翼弧刃、蓝穗月镡长太刀、赤晶厚脊破门刀。短剑仍较另外三把短。突出剑尖、护手、柄装的变化，缩小后保留成片明暗。
CELLS 固定 i00；主握 (111,149)、护手 (114,154)、原锋 (136,183)。以原护手到锋尖约 36.4 px 为量尺，计划约 39–48 px。左向校验 x′=255−x。
PARTS 上游四个非武器可见层合成底稿。旧剑去除后，单独在旧剑遮住的腿和布料位置补底，不改任何已显露的身体像素。绘制独立武器整件及可见蒙版，原手指压柄。单独导出无字图标、编辑稿、放大与原比例对照。
LOOPS 无。MOTION none: still；保留原帧信息，无时间轴编辑。
PALETTE 面板暗蓝井底 #1A2036，图标采用 U1.1 色板。银钢面取亮白、灰蓝、高光；铜合金取褐金与米黄；赤布、草绿、蓝青、赤金作四柄标识。手绘明暗，外缘 1 px，主体高光留连续像素簇。
FORMAT 手排像素格与 Aseprite 静态分件；按 pixelcore formats §7 直接检查 UI 色板，纸样为本地合成，不启动运行时。45 分钟以内。BANNED 不用外部图案、无新增装备或数值。QA 四组名称及 ID、框与边距、灰度与轮廓、原手遮挡、无残剑、最远端与镜像、二次读回。

## pixelcore 纸样记录

Handed over early at min 18 of 45 (40 %), NOT DONE. Open: 1 (lever plain: flat 57 % vs 22 %). Reason: User requested 4 separate item PNGs plus same-pose review, not a textured backdrop. U1.1 requires neutral matched slots; manual inspection and independent mask, ID, Aseprite plus 1x/0.44x readback are complete.

工具比较的是整张带文字的检查纸样；两张纸样保留同一角色、相同槽框及纯色背景，未满足场景图的整页平坦面积建议。实际四件像素稿以 U1.1 图标接口及遮挡重组为验收依据。未据工具评分代替用户选稿。
