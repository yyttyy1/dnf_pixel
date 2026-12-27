# P33 · 本机皮肤包与双职业偏好 · 2026-12-26 上海

已完成隔离开发和规则验证。工作区 `D:/dnf`，Git `master`；仅本包和 `.agents/tmp/p4-prep-p33/` 写入。未改 J26、根工程、玩家档，未启动 Unity Editor / Player，未提交。

## 接入

把 `Runtime/Features/wardrobe/SkinMod*.cs` 四份及其 `.meta` 对应放入候选 `Assets/Campaign/Runtime/Features/wardrobe/`，与现有 `DnfPixel.Progression.SaveJson` 同程序集；不复制测试源码。Windows Unity 2022.3，代码都在 `DnfPixel.Adventure`，无包依赖。Windows 硬链接检查使用系统 `GetFileInformationByHandle`。

- `new SkinModStore(validate: ValidateSkinMod)` 自动读取 `%LOCALAPPDATA%/DnfPixel/Mods/Skins/`。注入 `string dataRoot` 用于开发隔离；未安装时不写目录。玩家主动点打开时 `TryCreateModsFolder(out string error)` 并打开 `ModsPath`。`Reload()` 仅重读；`Issues` 为本次跳过原因。单次加载结果按 id 排序；显示用 `Name`，存储用 `Id`。
- P34 必须提供 `Func<SkinModPack, string>`：通过返回 null/空，失败返回原因。P33 管格式、通用尺寸和边界；只有 P34 知道当前版本的 `Basis`、各职业授权格号、裁剪尺寸、衣装遮罩。校验在加入列表前运行；拒绝、抛异常或移除的皮肤都不会被选中。无回调仅用于本包规则测试。渲染实现不得凭换色值放宽衣装遮罩；透明度、肤色、武器、角色伙伴和特效都由原资源决定。
- `ForActor(actor)` 返回包列表；`Selected(actor)` 返回当前包或 null。`SkinModColor.From/To` 是 0xRRGGBB 整型；`SkinModPatch.Atlas, Cell, File, Basis, Width, Height, Rgba`，像素直通 RGBA、从左上起、自顶向下，可能共用缓存。刷新后释放旧引用和 P34 自建纹理；加载器无原生图形资源。只在确认时调 `TrySelect(actor, id, out error)`，空串/null 恢复原装。预览不写入。
- 独立 `settings/skins.json` 仅记两职业各自的 id 和校验值。写前检查独占标记和原记录；同目录临时文件、刷新、回读校验、Move/Replace，成功才更新内存。主档坏时读 `.bak`，再保存将坏记录移到 `.invalid.<随机值>`；不覆盖未来版本或不可读的偏好。选中包失效时回落原装，刷新不篡改 id，重装后可恢复。未与战役、衣橱档绑定事务。

## 格式和限制

`<id>/skin.json`，UTF-8 可有 BOM，≤32 KiB。只接受 schema 整数 1，id 与目录同名 `[a-z0-9][a-z0-9_-]{0,47}`，name 1–32 个 UTF-16 码元，拒绝控制、格式、换行、首尾空白与尖括号。actor 为 swordsman / summoner。colors 必填数组 0–64 组 `{from,to}`（无 # 的六位 RGB，源色唯一）。patches 可选，0–32 组 `{atlas,cell,file,basis}`；两数组不同时为空。

两职共用 idle/move，剑士另有 town/battle，召唤另有 action。cell 是 1–8192 的整数，同图集格号不重复；basis 为 P34/P35 约定的格表和页图联合摘要，64 位小写十六进制。file 为 `[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}.png`，id 与文件主体禁 Windows 设备名。全包只允许清单和声明的 PNG，不允许链接、子目录、脚本或其他文件。

PNG 仅非交错 RGBA8，≤256×192，单图≤1 MiB，单包 PNG≤4 MiB。校验头、块 CRC、zlib 头和 Adler、过滤行和长度；固定长度元数据仅允许 IDAT 前的 sRGB/gAMA/cHRM/pHYs/sBIT/bKGD/tIME。最多 64 个顶层项，超出时整库暂停并提示。按 id 扫描，最多尝试加载 256 图、16 MiB PNG、32 MiB 解码像素，坏包也消耗已用额度。校验的是本地静态文件，不承诺与外部进程并发替换目录时的沙箱隔离。

## 证据

在根执行 `python -X utf8 -B .agents/plans/p4/prep/P33/replay.py`。依赖机器已有 Unity 2022.3.62f3 编译器及 Mono、J26 两候选与其引用、P35 示例和本机创建符号链接权限。脚本每次在 `.agents/tmp/p4-prep-p33/` 另建隔离目录。输入见 `inputs.sha256`，输出见 `outputs.sha256`，路径相对仓库根。

`run-vc8467zo` 实跑见 `checks.txt`：J26 开发 `e5583e76…` 和发布 `951819aa…` 各 182 份原源码核哈希后加 4 份 P33 源码联编，仅既有 M4Game 三个 CS0169。Mono 30 项断言通过，含同库 63 个无效项与 1 个有效包、实际文件硬链接和目录/文件符号链接、65 项目录及 257 图上限、PNG 五类行过滤与透明度、P35 两包共 10 张补丁、双窗冲突与偏好恢复；示例和合成主/备/衣橱记录共 15 份前后散列不变。P34 真实贴图授权、界面与玩家实机由合流侧验证；这里用拒绝回调验证失效行为。

token 用量或压缩阈值不可读取，无法精确判断 90%。交接仅写本包，由龙统一归档。
