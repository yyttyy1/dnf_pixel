# 平刃横扫 · 冻结对照版 188bedc

原始 v03 骨架和相机，动作独立生成在此目录。`horizontal-draw.blend` 的 SHA-256 为 `188bedcc53aee32d6b859d9cfc090788baca9a25b95fa891b56c8fb4e906987e`。本版供新旧比较；握腕修订独立保存在 `v04/`。这是一份可编辑的三维动作研究稿，尚未接入 Unity 或作为像素成品。

`attack.gif` / `slow.gif` 为主视原速和四倍慢放，`top.gif` / `top-slow.gif` 为俯视，`top-clear.gif` / `top-clear-slow.gif` 在俯视隐藏头部便于看手。`attack.apng` 保留 249 ms，GIF 以 10 ms 为单位将该帧呈现在 250 ms；每轮尾部额外停 800 ms 后重新开始，不倒放、不回正。`sheet.png`、`sheet-top-clear.png`、`direction.png` 和 `compare-249.png` 依次可看主视、握法、角度和原反馈截图对照。`frames/` 内为 Blender 直接渲染，`solo` 为旧要求的单手辅助对照，不参与任何主片。旧 `study*` 为早期试验，勿拿来判断本版。

正前为脚下固定 +X，向自身右 +Y，+Z 向上。左、右掌首帧在胸部局部侧向 −5.45、−11.66，剑尖指后；249 ms 命中轴向 −12°，约 256.5 ms 越正前，约 373 ms 越正右，490–520 ms 右腰稳住 +100°。最终肩 +55°，剑相对胸前 +45°，握点中心 (6,19,42.63)。骨盆高度 36→34→36，前脚向前迈 5。采用参考组实际看过的 92–93 秒所述先送柄、短暂缩投、快速展开；收势按用户指定设计。无特效。

实测 `rig-check.json` 147 个关键/播放/加密样本，刀长 80，最小离地 39.7155，双掌接触柄，无不应有的武器干涉。逐毫秒烘焙与指令位置最大误差 0.0572，主视及俯视检查了每组各 30 张无裁切。独立复核确认 521 姿双掌未脱柄，但主视 249 ms 左掌露出约 21%，315–328 ms 有严重投影遮挡；176–222 ms 两腕绕柄相对转约 52°，故保留此版作为对照。

在本目录运行 `& 'D:/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 --python animate.py -- --final`，再 `python -X utf8 -B preview.py` 可重新生成；重建会更新文件与指纹，当前已冻结，勿在原地重建。Blender 5.3.1 后台已保存源，Pillow 13.0.0 校验所有回放时长。上下文 token 用量或压缩阈值不可读取，无法精确判断 90%；本分工仅写 action/，全局交接由主会话统一保存。
