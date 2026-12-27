# 剑士单机 · Windows 构建（2026-12-27）

**Windows 全量生产包构建与 D3D11 启动通过。** 最新门槛：J34 + Entry + 全部界面 + 城镇原貌与四种新景同一构建。`build_close` 接管 `sword_build`，仅在 `.agents/tmp/p4-win-sword/` 的独立副本用 Unity 构建；`qa_close` 只在另建副本跑自动输入。未改根工程、封存源、玩家档、已有包。版本来自上次交接 `master@0ae590c`，工作树已有未提交内容。

## 正式候选 `sword-revtwq0e`

- `candidate.sha256`：`c86bbd6531145c14d6910fa43315ce944907832151519cd07de1a3731de943a6`，1,557 文件。报告 `complete=true`、`missing=[]`、四组离线编译、回退副本清单与 Entry 一致。复核 44 件输入、十页入口、五份不同的 1536×864 PNG 和剑士入口；原始工程与隔离副本各验一次。
- `run-uzww46nv` 复用预载：`packages.json` 锁表与 J34 一致，5 个本地包共 6,443 件对照私有 J07 缓存无差异，另 14 个内置包依赖闭合，Unity 已注册 19 包。构建输入 `inputs.sha256`：`f7c5ecb42df49dbdbd2ebd76c76c845498d2f31fb37e663e6c91d27c6a1e590d`。仅在副本更换包路径和存档身份。
- 首次离线导入音频时触发 `solo/Player/run.py` 的 900 秒超时。初次日志与旧锁保存在 `timeout-omwbrx02`。旧 Unity 已结束，运行 `Build/resume.py run-uzww46nv --pin <候选摘要> --inputs <构建输入摘要>`，新上限 3,600 秒，保留 Library。再次核对 1,557 件文件，只有 `Packages/packages-lock.json` 和 `Assets/Resources/P4/` 下 174 份 PNG 的 `.meta` 由 Unity 自动改写（见 `timeout-omwbrx02/metadata.json`）；运行时源码、配置、图像和音频不变。
- `run-uzww46nv/offline.log`：Unity 2022.3.62f3 `BuildOptions.None` Win64 Mono，验证音频 47 条，构建成功、退出码 0。`Project/Builds/Campaign` 137 件，`raw.sha256` 摘要 `9bfc6268d587e42411b7918209ee40a01fa0b6ad3c03fbcd152c70d517e80615`，`DnfPixel.Campaign.dll` 摘要 `38bf161c7aad7232514eb6f1d2b5554852b36396b1e4acc63cb6dd7403c15b0e`。已交 QA 同版路径。编译入口十页齐备，五镇资源逐个核对 PNG 二进制一致，174/174 Texture2D 通过且无尺寸差异。
- `run-uzww46nv/smoke-m6g1id1o/graphics.log`：另建测试身份，原生产 DLL 与 EXE 比对不变。Direct3D 11 / GTX 1050 Ti 启动到南门，8 层、2 遮罩，C1-01 Lv.1，无异常。批模式没有顶层窗口，测试程序主动结束进程，仅证明启动，不作正常退出或真人试玩证据。独立 QA 验收另计。

## 全量流程

1. `ui_hub` 提供 `.agents/tmp/p4-ui-hub/sword-*/` 的 `report.json`、`candidate.sha256`、`inputs.sha256`、`guide.txt` 和完整 `Project`。确认报告 `complete=true`、`missing=[]`、离线编译和回退完成。禁止使用 `preview-*` 或旧 `p4-j34` 直接交付。
2. `python -B -X utf8 .agents/plans/p4/solo/WinSword/Build/build.py --source <完整候选目录> --pin <candidate.sha256的SHA256>`。核对五目录、Entry 与四张原图摘要，另起私有 Project，使用 J07 本地包缓存中 5 个指定源和 14 个内置依赖，调用 `BuildCampaign.Build`，留 `inputs.sha256`、`offline.log`、`raw.sha256`。仅许可 IPC 初启失败且尚无 Library / Builds 时可 `--retry-start run-xxx`。实包依赖与工程含 2D 工具的完整锁表不同，适用单机试用。
3. 将同版 `Project`、`Project/Builds/Campaign` 和 `raw.sha256` 交 QA。`python -B -X utf8 .agents/plans/p4/solo/WinSword/Build/smoke.py run-xxx` 要求 10 页、5 张 PNG 二进制资源、174 张 Texture2D，并在独立原生产品标识的副本用原 DLL 跑 D3D11 启动。批处理可能没有窗口，启动成功后会结束测试进程，退出菜单另由 QA 验证。
4. `python -B -X utf8 .agents/plans/p4/solo/WinSword/Build/package.py run-xxx --publish-local`。仅在 `Builds/` 新建同名目录、ZIP 和校验文件。读取原始构建清单并排除 DoNotShip，采用 `Guide/Full/开始游戏.txt`，不采用旧基础手册；用 P20 查开发残留、名单和 ZIP 逐件校验再实解压复核。正式角色、按键及镇景目录 `%USERPROFILE%\AppData\LocalLow\DuskBell\SwordJourney\CampaignProfile`。回退时保留新旧独立目录和更新前存档，不作覆盖式更新。

## 只读核验记录

- 内部 `run-qzimnut0`，J34 清单 `a75543b2ca96680fcb31cfddafee7d9d270bd90a6c668a200768d3dbfc1acc78`，1,488 文件两次核对，Entry 10 文件。Unity 2022.3.62f3 首次握手超时，未产生 Library；重开同副本成功，19 包，47 条音频验证。`raw.sha256` 137 文件，`22db41a533d5c3adea45919d0ab67811cd15bbee0e1cae053cc8dc70f398df98`，P20 `collect()` 无开发或档案残留。**未含新界面与四景，不可交付**。新门禁在此包已验证拒绝。
- 实包资源 174/174 Texture2D，Cubemap 0，含 2048×1920 终局主体；像素尺寸、采样、流区和格式均过。`smoke-vs17o5sv/graphics.log`：原生产 DLL 独立副本经 Direct3D 11 启动，南门 Lv1，未见异常；确认仅测试身份生成设置，原 DLL 字节不变。隐藏模式无可关窗口，超时后终止测试进程，启动证据不代替退出测试。
- Hub 预览 `preview-ioo31y_h` 已核 10 页方法有定义、调用、编译符号；缺风格。全量候选需另跑。token 用量或压缩阈值不可读取，无法精确判断 90%。
