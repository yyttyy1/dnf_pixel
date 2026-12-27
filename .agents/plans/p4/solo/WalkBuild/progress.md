# 五景剑士 · 城镇人物比例修正

正式包 `Builds/暮铃镇-剑士单机版-20261227-215207-五景-剑士比例修正.zip`，102,758,440 字节，SHA-256 `572e34e6e71f83bfe8dc0fdebb9b47e11cf2678ce76e7dc8f5000e2b414773d8`。同名目录入口 `Player/Campaign.exe`，旁附同名 `.sha256`。旧五景实包完整保留。

P20 暂存目录、ZIP 及实解压目录分别校验 140/140，内容 1,187,646,224 字节，均无错误。见 [三项校验](proof/verification.json)、[玩家清单](proof/Player.sha256)、[发布锁](proof/release.json)（锁摘要 `311bf7ca93a909c44095778e9fb059f1677242ee24272bf7f1ff483f7e09c37e`）、[构建指纹](proof/validated.json)、[程序对照](proof/code.json) 和 [同版实机](../WalkQA/progress.md)。

2026-12-27 上海，`master`，原五景单机 `sword-revtwq0e`，只允许 `WalkArt/overlay/Assets/Resources/P4/j51/town/` 的 `index.json` 和 `page0.png`–`page5.png`。原 315 件 C#、操作、速度、跑步、镜头、说明、存档身份沿用五景版。禁止叠入 WalkMotion 或 WalkLens。

隔离副本 `.agents/tmp/p4-walkbuild/run-walk01/`。原 1,557 文件清单 `c86bbd65…`，依赖与发行身份设置后 `base.sha256` 摘要 `f7c5ecb4…`，与旧五景发布输入相同。复用旧版 2.15 GB 导入缓存及 6,443 件本地包，排除旧 Bee、锁、进程和绝对路径缓存。按原构建导入结果在副本归一化 174 个 PNG 的 Texture2D 参数和离线依赖锁，`warm.sha256` 摘要 `fd268ea5…`。原版图集索引和 6 页 RGBA 已与旧实包逐字节比对，核验脚本可用。

在根目录用 `python -B -X utf8 .agents/plans/p4/solo/WalkBuild/walk.py <动作> <run-名>`。`prepare` 从只读基准新建隔离副本；`inspect` 计算覆盖层清单摘要；确认预览后 `build --approved <摘要>` 启动 Unity 标准 Win64 构建、校核程序和玩家资源。将 `Project` 与同级 `raw.sha256` 交 WalkQA。收到同版 D3D11 实机证据后 `publish --approved <摘要> --qa <记录目录>` 复用原版说明与 P20 门禁，在 `Builds/` 新建解压目录、ZIP 与校验文件。

## 实际核验

- 龙目视确认后采用 `WalkArt/SHA256SUMS`：`af3662a39552823a8d9369fd4a8b6adc38d416227158379d75b94e40c1f943ca`。316 槽中 290 个有效槽，原时间戳与空槽不变，3,625 个裁片全在页内。与旧 Unity 构建相比只改 `j51/town` 七件，315 个 C# 逐件一致。`inputs.sha256` 摘要 `528de53f65196aecd46318cf73f6b0f2fa50f3e34e351ab2574b4df9f7cd5a84`。
- 运行 `BuildCampaign.Build`，Unity 2022.3.62f3、Win64 Mono、BuildOptions.None。`run-walk01/offline.log` 第 4866 行构建成功，退出 0；19 包，47 项导入校验，十页五景齐全。174 张 Texture2D 无尺寸或格式差异；从 `resources.assets` 和流文件回读六页 RGBA 及索引，匹配批准资源。
- `raw.sha256` 摘要 `cd9acb9409789633d085efb58418549385c9259a6d6f034cb787879de3a32d56`，137 件。重新编译的三个游戏 DLL 哈希与上版不同；逐件用 Unity 自带 ikdasm 比较，剔除模块 ID、将静态区地址换成相对地址后内容完全相同，三者静态区基址分别移动 −8、0、0 字节。见 `code.json` 与 `validated.json`。
- 实机证据 `.agents/tmp/p4-walkqa/after-v_mci4yn/`：核对 137 件，仅两个文件的产品身份改为临时测试名，未改 EXE 或 DLL。原生 Direct3D 11 进入南门，8 层、2 遮罩，自动输入采集 547 帧；`qa-native.log`、`qa-record.json` 和 `qa-inputs.json` 与该记录同版。《开始游戏》与此前五景实包逐字节相同。

token 用量或压缩阈值不可读取，无法精确判断 90%。
