# A · 静态花木与街具 v1

2026-12-25 上海约 12:34–12:46。需求：按已选 [铃庭环街](../../concepts-v2/concept-a.png) 绘制独立花木与街具，保留圆形广场、主街和双态可走边界。地表、桥、门柱、房屋附件和七个状态归其他组。构图依据见 [DECISIONS.md](DECISIONS.md)、[落点检查](../../concept-review/progress.md) 和同级 `assembly/`、`workshop/` 约定。

本项目新绘。`grove.py` 是叶簇、花瓣、树干手写点阵；`paint.py` 是灯、木材、轮廓、受光色阶、叶丛安排与接触影的可编辑源；没有读取原图作为素材，无外部资产、安装或付费调用。Python / Pillow，1 px 原生。按顺序在本目录执行 `python -B paint.py` 和 `python -B verify.py`。

- **组装**：只读 `placement.json` 和 `parts/`。`file` 为本目录相对路径、`x/y` 左上原生整数，按 06 贴地影、10 木桩、11 长椅、12 花木、13 灯、14 边缘树冠合成。独立街灯罩暗红绸，15×34，局部灯心 (7,12)；坐标见 [进度](progress.md)。
- **检查图**：`props.png` 是 640×360 自身透明合成，不是外置 TSX 图集。`context.png`、`context-2x.png`、`details-4x.png` 使用当时 `terrain/preview.png` 与兄弟包底层，未叠加状态图。`lamp-8x.png` 是灯体最近邻细节。
- **验证**：回读 RGBA、位置、透明度、灯心、合成一致性和哈希；调用 `../../tiled-scaffold/check_scaffold.py` 与 CSV、M3 障碍源及 TMX 校准，逐像素检查两种桥状态。低花仅作为可踩地被，无举高树冠、家具、灯柱进入可达脚点。原点、九个交互点与最近触发站位无覆盖；桥、塔东通路、裂墙、南门及圆庭中央留白。各区精确取样范围见 `verify.py`。已交装配，未做 Unity 或真人验收。
