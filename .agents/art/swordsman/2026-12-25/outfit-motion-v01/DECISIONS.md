Deliverable character
Anchor none

FRAME 256 × 192, 32 PPU, pivot (128,192), floor y=179.5. Character sheet, fixed pixel grid, transparent RGBA. Proofs show 1×, nearest 0.44×, and 4× inspection.
OPENING VIEW IdleV2 斜侧 / B1 侧面慢走近右脚着地 / 前压跑右手后带剑。沿用项目原帧与 H11 霜蓝阔袖、嵌金宽脊剑。保留原动作，不使用新的运动骨架。
VIEWS 朝右，翻至左侧的像素列为 255−x。原装、阔袖、宽剑、两件同换四列，另查近臂与刀柄局部。
CELLS w00…23 / r00…13 / i00…05；过渡另页，按 motion-link-v01 的同名 id 寻址。
PARTS Head, Expression, UpperBody, LowerBody, Weapon，外加同名可见蒙版。上衣、剑换件以完整件配可见遮挡。IdleV2 需从扁平原图标注，隐藏区只补握柄。
LOOPS 原帧走 24×50 ms、跑 14×30 ms，待机 700/180/400/70/110/220 ms；过渡按动作端指定顺序，不改时钟。
MOTION 唯一驱动为原肩肘与剑的护手到尖端。主手护腕优先，另一手不握剑。袖口在肘外，金槽沿刃面，鞋底固定。
PALETTE H7/v02 原阶及 H11 铜、亮金。保持 IdleV2 原图颜色。展示底色单合成。
FORMAT PNG 图集、脚点握点与帧索引、离线 JS、静动预览、复跑证据。BANNED 不碰正式工程和上游；不做旧动作或考试件。QA 重组差、原图差、遮挡、握点、脚底、换装缩小差、循环。
