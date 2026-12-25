# A 铃庭环街 · 东街仓库、旅馆与药铺

2026-12-25，上海 12:34–12:45，约 11 分钟。用户已选 A；右街分层完成，交组装审查。此包不含最终导图、Unity 接入或用户美术验收。预览：[全镇](town-preview.png) · [营业](town-open.png) · [左右切换对照](toggle-3x.png) · [站位](standpoints-4x.png)。

## 制作与来源

原始任务：按 `../../concepts-v2/concept-a.png` 铃庭环街的构图，参考 `../workshop/proof-4x.png` 的材质与线宽，仓库自 x372 起，独立拆出 `18_state_inn_open`，保留交互和通行带。`../../concept-review/progress.md`、`../../tiled-scaffold/tiled/DuskTown.tmx`、`docs/暮铃镇地图接入契约-v1.md` 对齐边界。项目内 A 仅作构图参考，工坊共用部分项目自制色阶；没有外部美术、第三方游戏贴图、扣图、外部服务、付费调用或安装。工具为本地 Python 3.13.2 / Pillow 13.0.0，新增开销 0。按 pixelcore 的分面、材质和整倍复看方法，用 [paint.py](paint.py) 写原生点阵笔触、曲檐轮廓、投影瓦垄和真 Alpha 影层。绘制不读图片。没有对该资产另加许可，随本项目治理。

仓库左低右高，金瓦下开装货间，锁匣和绳包木桶落在门西。旅馆两层花台、红色披檐，双叶红瓶药匾。营业时卷起门帘，暖色通过药架、窗和小灯落至门阶。`warehouse-5x.png` 是首次检查图，瓦面与锁牌未定稿，仅保留迭代记录；正式检查图为 [闭店](proof-4x.png) 和 [营业](open-4x.png)。没有将任何预览作为生产图。

## 组装与复验

只读 [placement.json](placement.json) 中 17 项，同层按数组顺序；file 为同目录文件，x、y 是含 1 px 透明边的 PNG 左上角，640×360 原生像素、左上为原点。06 环境接触影，07 后间、木构与窗，08 屋面和二楼花台，09 披檐、门阶、药匾、箱桶和附灯，18 为 `town.inn=open` 唯一差分；公共灯由 props 组叠加。PNG 外沿全透明；仅 06 使用半透明。营业层不含街灯或其他建筑。

在本目录依次执行 `python -B paint.py`、`python -B verify.py`；后者复用本项目 `tiled-scaffold/check_scaffold.py` 读 CSV、TMX 和 M3 碰撞源码，并以同批 `terrain/preview.png` 及各组当时已交付的底图和停钟层合成检查图。`standpoints-4x.png` 在营业图上约按项目 0.44 倍、底部居中，叠 `Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png` 到三个不同脚点，仅示位置与遮挡，不是多人实机截图。验收用 [checks.json](checks.json)；本包生产文件摘要见 [sha256.json](sha256.json)，跨组预览依赖和参考摘要见 [proof-inputs.json](proof-inputs.json)。组装组继续更新其他分包后，检查图与依赖记录可能变化。
