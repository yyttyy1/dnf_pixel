# 战斗遮挡 · 2026-12-28

以 `.agents/tmp/p4-battlebuild/run-battle01/Project/` 为只读父本。`SHA256SUMS` 列出本组 6 件，清单 SHA-256 `e0d804c494abbeb16fa0525ef540dc1062a666fcc864f1f1f7f5772035f8ef22`。`CombatSliceView.cs` 与其它组按父本三方合流；其余新增文件单独复制，需以新资源构建播放器。

参考 Neople [Character Silhouette](https://www.dfoneople.com/news/updates/3258/Convenience-Improvement)（2023-02-21）及[实机图](https://static.dfoneople.com/publish/bbs_data_st1_neople/images/pds/4f20d3fd3b/image.png)。仅借鉴被盖部位剪影的表现手法，不推定原作内部实现，也不代表 90 级时代规则。未取用外部素材。

* 原有脚底深度 `round(Y) * 3 + 1`（敌）与 `+ 2`（人）保留；同一地面像素行优先玩家，跳跃不以空中 Y 抢层。`CombatSliceView.Draw` 在 `DrawHero` 后启动 `CombatSilhouette.Begin`，每次 `DrawEnemy` 后执行 `Apply`。不改判定、镜头、动作、影子和预警。
* 配套 `PolishMotion` 的 `LayeredHeroSprites.SilhouettePart(int)` 必须一并合入。取身体、手、两袖及武器渲染器（含变形 Mesh），不取刀光、拖尾等特效。对前排敌人仅在包围盒交叠时生成当帧一张 512² 单通道 GPU 遮罩，停用或无交叠直接恢复原材质；无显存回读，不要求纹理可读。
* `Resources/CombatSilhouette.shader` 的写入变体对人物当帧有效像素求并集，显示变体仅在怪物着色时叠加冷蓝深色和约 1 逻辑像素的内侧亮边。怪物透明区、与主角无交集的像素和背后敌人均沿用原彩。多前排敌人共用遮罩，由最终可见怪物的 alpha 自然裁剪。退场 `Dispose` 释放命令、网格、材质和渲染纹理。无图形设备时维持原排序；图形设备不支持或资源缺失将提示 `CombatSilhouette shader unavailable`。

验证：`.agents/tmp/polish-depth/compile-yto4f36v/` 使用冻结版 Windows Player rsp 和 `PolishMotion` 已落地脚本，Roslyn 退出 0，日志为空；`.agents/tmp/polish-depth/hlsl/report.json` 使用系统 D3DCompile、Unity 2022.3.62f3 的真实 include，写入和显示两变体的顶点、片元均通过，0 警告。父本无新增 GUID 冲突。未启动 Unity 或 Player，仍需验证 ShaderLab 导入、变体收录和实机表现，尤其守晷人旧 #142、重叠进出、同排、镜像、跳跃、暂停和退场。

本组只读父本，未改真实档、巡检或分支；token 用量或压缩阈值不可读取，无法精确判断 90%。统一交接由主会话完成。
