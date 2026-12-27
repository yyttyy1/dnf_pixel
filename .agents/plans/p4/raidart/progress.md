# 30 · 双钟回响，抹平者真身

2026-12-26，`D:/dnf`。本组更新 [CoopDuel.cs](../duel/Runtime/CoopDuel.cs) 的 IMGUI 显示及 [eraser.png](../duel/Resources/P4/duel/eraser.png)。按主会话授权覆盖双人战场的原借用形象。原 `duel/progress.md` 关于守门人代用的描述指的是旧版。未改 BellRaid、BellLink、对外接口、数值、存档或输入。双钟联战依旧是独立练习。

与单人终局组约定使用银裂面具、金色断环、紫黑袍和双悬钟臂。读取房主快照：抬槌红眼从红带锁定持续 144 tick，360 tick 周期落槌，前 18 tick 为原红带余波，48 tick 回摆；两人破盾后 8 秒橙核张开，碎环散开，抬槌未中断。金框两侧箭头标示缺位，到位转绿，双方存活且分别在框内中心两侧时出现「夹击」。无额外命中、硬直或暂停。

1280×576 PNG 以 Point、无压缩、NPOT None 导入，8×6，每格 160×96，脚锚 (80,90)，按 2 倍绘制在 (450,265)。六排为闭盾待机、闭盾锁定、闭盾落槌、破盾待机、破盾锁定、破盾落槌。使用 pixelcore 对轮廓、部件、受力和持帧的建议，交付按项目所需由 Python/Pillow 逐像素构建，不含 WebGL 运行时。`python -B .agents/plans/p4/raidart/forge.py` 再生贴图与[战场试摆](preview.png)、[六段演示](motions.webp)，为离线动画，未模拟完整 HUD 与网络时延。

参考原则：2021《像素勇士传说》2.0 的手动走位与引怪（17173，2021-12-06，`dnf.17173.com/content/11242021/090145873.shtml`）；雾神团本的时间轴应对（官方 `www.dfoneople.com/news/updates/4165/System`）与 Nabel 对可格挡招的明确预警（官方 `www.dfoneople.com/news/updates/4537/Content`）。用于区分红带危险与橙核输出窗，造型、像素与动作由本组原创，未引入外部素材。

48 帧透明边界、每行动作区分及导出回读通过，Unity 2022.3.62f3 自带 Mono/csc 引用原 M4 DLL 编译三份联战运行脚本通过。未运行 Unity 或 Player，跨机实战下的可读性与实际遮挡需合流后检查。token 用量或压缩阈值不可读取，无法精确判断 90%。
