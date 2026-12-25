# A 铃庭环街 · 可编辑组装草稿

打开 [tiled/DuskTown.tmx](tiled/DuskTown.tmx) 时，整份 `tiled/` 保持相对路径。原生像素 640×360，正交 80×45、每格 8 px。选稿和美术验收分开，当前缺项与最近验证记录见 [progress.md](progress.md)，机器数据以 [provenance.json](provenance.json) 为准。`town_preview_1280x720.png` 为默认叠图最近邻 ×2；`exports/` 只含实际非空文件，缺件时不可作为 Unity 运行图。

在工程根目录运行，依赖 Python、Pillow、Tiled 1.12.2（默认 `C:/Program Files/Tiled`，可传 `--tiled-dir`）。

```powershell
python -B .agents/art/maps/dusk-town-rework-v1/production-a/assembly/assemble.py
python -B .agents/art/maps/dusk-town-rework-v1/production-a/assembly/assemble.py --strict
python -B .agents/art/maps/dusk-town-rework-v1/production-a/assembly/review.py
python -B .agents/art/maps/dusk-town-rework-v1/production-a/assembly/assemble.py --export-only
```

- 默认从上游重组，先在本目录临时副本校验，再交付。`--strict` 在缺任一组、空层、漏底、少状态时失败，保留原件。`--export-only` 跳过重组，只验当前 `tiled/` 并复导；源项目手改过时拒绝自动覆盖。若要恢复自动组装，先独立存档手工稿，再由上游重建新的组装目录。脚本不写 Unity、配置、共享 TMX 或兄弟组目录。
- 沿用 `../../tiled-scaffold/tiled/DuskTown.tmx` 的图层编号和 5 组对象，仅作布局参照；所有占位 GID 清零。`../terrain/DuskTown-terrain.tmx` 含 00–06，首 GID 1、外部 `tilesets/terrain.tsx` 与 `tiles/terrain.png`，无翻转、偏移、间距。保留地表 GID；若 06 的建筑阴影与地面图块同格，按原生像素 Alpha 合成该格，另入建筑集。后续 firstgid 随图集实际 tilecount 递增。
- 其余各组交 `../<组名>/placement.json`，顶层数组，记录形如 `{"file":"parts/roof.png","layer":"07_buildings_back","x":53,"y":40}`。`file` 相对于所在组，透明 RGBA PNG，原生整数左上坐标；使用完整层名。先按 06–21 层序，再按 `buildings → workshop → shops → landmarks → bridge → props → states` 和数组先后顺序叠同层；后一项在上。06–09 进入 `buildings.tsx → landmarks.png`，10–14 为 `props.tsx → props.png`，15–21 为 `states.tsx → states.png`，8×8 无间距，按 RGBA 去重。保留各组 PNG 便于后续改动；TMX 逐格可编辑。
- `bridge` 提供断桥及 15；`shops` 提供仓库、旅馆及 18；`states` 提供 16/17/19/20/21。19 为门灯，20 不重复门灯，21 当前为事件环境变化。默认 00–14 可见，15–21 与核对对象隐藏。七个状态各自单独导出，按 [蓝图](../../production-blueprint.md) 命名，19 输出 `town_lamp_gate_on.png`。八图齐全时，`variants/` 按底图→桥→二选一钟→门灯→街灯→营业→救援顺序合成七张静态检查图，非实机截图。
- 对照 CSV、C#、TMX 对象与双态泛洪；Tiled 自身导出 JSON 核对图层、坐标和所有 GID，图块回拼与原分层 RGBA 逐字节一致。`tmxrasterizer.exe` 将原件、仅复制 `tiled/` 的独立副本各导一次，要求结果逐像素一致；Pillow 与 Qt 合成对比按预乘通道检查，单层容差 1、底图最多 5。逐项 SHA-256、非透明范围、源清单、空层详见清单。导出通过不等于建筑穿插、提示遮挡或游戏验收通过。
- 接入前执行 `--strict`，再跑 `review.py`（核对图用本机 `msyhbd.ttc`）。后者重读所有上游和组装文件哈希、真实像素轮廓、交互和 HUD；按角色预览生成 `layout-guide.png`、`stations.png`、`review.json` 与 [八图清单](runtime-manifest.json)。清单按 C# 排序值排列，`fileSha256` 是文件哈希，`rgbaSha256` 是解码像素哈希。后续任何复导都要重跑 `review.py`，并与清单中的 `provenanceSha256` 核对。`--export-only` 仅在手调地图时使用；正式接入由主会话保留原 `.meta` 执行。
