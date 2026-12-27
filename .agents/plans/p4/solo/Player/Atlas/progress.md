# 单机终局 · P4 贴图导入

上海 2026-12-27，D:/dnf，master@0ae590c。仅离线查资源、给导入器补丁；不启动 Unity 或 Player，不改上游、共享项目、逻辑和存档。由龙在隔离副本重建，运行时由 `solo_finale` 负责。

**已定位：P4 的 176 张 PNG 都被导成 Cubemap。** `Assets/Resources/P4/**/*.png.meta` 的 `textureShape` 全是 `2`，`Assets/Art` 的 60 张均为 `1`。原 `Assets/Editor/PixelArtTextureImporter.cs` 为 P4 设 Default、Point、Clamp、无 Mip/压缩、NPOT None、上限 4096，却没有指定 Texture2D。原 PNG 最长边只有 2048。`FinaleStage.cs:20` 按 `Resources.Load<Texture2D>` 加载，47–51 行遇到缺件或尺寸不符便提前返回；剑士、女召唤的 `finale.log:50` 均有同一警告。警告已能由实包对象类型解释，不依赖无图形设备或画质设置。异常保护另由运行时处理。

**证据。** [before.txt](before.txt) 为两份实际 `Campaign_Data` 的对象表及终局五图。两个旧包 `resources.assets` SHA256 同为 `9c4427208c20bc99dc9abd5686caf0c240b30b19fc517664f83884c42e837a49`；按 ResourceManager 全路径、外部文件号、path ID 逐项关联，176/176 为 classID 89 六面体、0 个 28，176 项尺寸也均不匹配。包内其他文件合计 53 个 Texture2D、0 个 Cubemap（含 40 个内置资源）。完整双包清单 `.agents/tmp/p4-finale-import/before-all.txt`。`offline.log:13688` 终局主图 24 MiB 实为 1024×1024×6×4 字节，不是原 2048×1920。原美术 `finale/paint.py:211–224`、J30/Fix、两份隔离工程五图逐字节一致；`silencer.png` SHA256 `c2cc7fd68d29c8ecc47e4ac2622029e20d3bda5f4eac3f082afa67d909a7aca7`，8×8 格每格 256×240，64 帧非空且左右留边。

**接入。** [Texture2D.patch](Texture2D.patch) 仅在 P4 预处理加 `atlas.textureShape = TextureImporterShape.Texture2D;`。在仓库根对新建隔离工程使用以下命令，替换示例路径。首次导入前应用；已经导入的缓存必须重新导入 P4 并重建，旧 Player 不能靠替换程序集修复。回退仅对该副本再用 `-R`，重新导入并重建。

```powershell
git apply --directory=.agents/tmp/CASE/Project --whitespace=error .agents/plans/p4/solo/Player/Atlas/Texture2D.patch
python -B .agents/plans/p4/solo/Player/Atlas/scan.py .agents/tmp/CASE/Project .agents/tmp/CASE/Project/Builds/Campaign/Campaign_Data --all
git apply -R --directory=.agents/tmp/CASE/Project --whitespace=error .agents/plans/p4/solo/Player/Atlas/Texture2D.patch
```

正反向应用实测：原文件及回退 SHA256 `1e91014d18b36e9d8b8cf84e603e58e08ac9dab8acb6d54a7da20adaa287f960`，修后 `796b697c95030a11f9d596067cfe18154b9f3d2634c52506ef0b845d323cea55`；用本机 Unity 2022.3.62f3 的 Roslyn / 216 项 Unity 安装目录引用独立编译通过。隔离产物 `.agents/tmp/p4-finale-import/tmpfoofxk52/`。补丁不重写 176 份 `.meta`，检查重点是打包后的类型与尺寸。

[scan.py](scan.py) 只读，针对本项目 Unity 2022.3 Windows 无类型树 v22 构建；按资源键核对原 PNG 尺寸、classID 28、单面、未剥离、单 Mip、Point、Clamp、RGB24/RGBA32、流长度/边界与重叠。两份旧包均按预期退出 1；新包应 `PASS` 退出 0。等待隔离重建结果，不代表实机画面或人工体验通过。

token 用量或压缩阈值不可读取，无法精确判断 90%。记录限本专项目录，由龙汇总交接。
