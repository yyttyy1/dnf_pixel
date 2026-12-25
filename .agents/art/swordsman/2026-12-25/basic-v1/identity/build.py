# -*- coding: utf-8 -*-
"""
白发剑士 · IdleV2 头部像素母版
P0-3 / basic-v1 / identity

保存位置：
.agents/art/swordsman/2026-12-25/basic-v1/identity/build.py

运行方式（项目根目录）：
python -B .agents/art/swordsman/2026-12-25/basic-v1/identity/build.py

依赖：
Python 3.9+
Pillow

只读取认可的 IdleV2 原图，只向脚本自身目录写入：
    head.png
    face-base.png
    expression.png
    preview.png
    README.md
"""

from __future__ import annotations

import hashlib
import io
from collections import Counter
from pathlib import Path

from PIL import Image


# ============================================================
# 01. 路径与固定规格
# ============================================================

OUTPUT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = Path.cwd().resolve()

SOURCE_RELATIVE = Path(
    "Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png"
)
SOURCE_PATH = PROJECT_ROOT / SOURCE_RELATIVE

SOURCE_SIZE = (128, 128)

# 左闭右开，所有像素坐标均以左上角为原点。
HEAD_BOX = (35, 8, 92, 63)
HEAD_LEFT, HEAD_TOP, HEAD_RIGHT, HEAD_BOTTOM = HEAD_BOX

HEAD_SIZE = (
    HEAD_RIGHT - HEAD_LEFT,
    HEAD_BOTTOM - HEAD_TOP,
)

EXPECTED_HEAD_SIZE = (57, 55)
EXPECTED_HEAD_PIXELS = 2191
EXPECTED_EXPRESSION_PIXELS = 175
EXPECTED_CLEANUP_PIXELS = 11

PREVIEW_SCALE = 8
PREVIEW_BACKGROUND = "#35465A"

TRANSPARENT = (0, 0, 0, 0)

try:
    NEAREST = Image.Resampling.NEAREST
except AttributeError:
    NEAREST = Image.NEAREST


# ============================================================
# 02. 基础工具
# ============================================================

def require(condition: bool, message: str) -> None:
    """不受 python -O 影响的验证。"""
    if not condition:
        raise RuntimeError(message)


def rgba_from_hex(value: str) -> tuple[int, int, int, int]:
    value = value.strip().lstrip("#")
    require(len(value) == 6, f"非法 RGB 色值：{value}")
    rgb = bytes.fromhex(value)
    return rgb[0], rgb[1], rgb[2], 255


def rgb_hex(color: tuple[int, ...]) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        color[0], color[1], color[2]
    )


def source_to_local(x: int, y: int) -> tuple[int, int]:
    return x - HEAD_LEFT, y - HEAD_TOP


def local_to_source(x: int, y: int) -> tuple[int, int]:
    return x + HEAD_LEFT, y + HEAD_TOP


def count_opaque(image: Image.Image) -> int:
    return image.getchannel("A").histogram()[255]


def count_rgba_differences(
    image_a: Image.Image,
    image_b: Image.Image,
) -> int:
    require(image_a.size == image_b.size, "比较图像尺寸不一致。")
    require(image_a.mode == image_b.mode, "比较图像模式不一致。")

    return sum(
        a != b
        for a, b in zip(image_a.getdata(), image_b.getdata())
    )


def alpha_values(image: Image.Image) -> set[int]:
    return set(image.getchannel("A").getdata())


def image_palette(image: Image.Image) -> Counter:
    return Counter(
        (r, g, b)
        for r, g, b, a in image.getdata()
        if a == 255
    )


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encode_png(image: Image.Image) -> bytes:
    """先在内存编码，所有验证通过后统一写出。"""
    buffer = io.BytesIO()

    image.save(
        buffer,
        format="PNG",
        optimize=False,
        compress_level=9,
    )

    return buffer.getvalue()


def verify_png_roundtrip(
    filename: str,
    image: Image.Image,
    encoded: bytes,
) -> None:
    """验证 PNG 编解码后没有像素损失。"""
    with Image.open(io.BytesIO(encoded)) as decoded:
        decoded.load()

        require(
            decoded.size == image.size,
            f"{filename} 编解码后尺寸变化。",
        )

        require(
            decoded.mode == image.mode,
            f"{filename} 编解码后模式变化。",
        )

        require(
            decoded.tobytes() == image.tobytes(),
            f"{filename} 编解码后像素变化。",
        )


# ============================================================
# 03. 读取认可源图
# ============================================================

def load_source() -> tuple[Image.Image, str]:
    require(
        SOURCE_PATH.is_file(),
        (
            f"未找到认可源图：{SOURCE_PATH}\n"
            "请从 D:\\dnf 项目根目录运行本脚本。"
        ),
    )

    source_data = SOURCE_PATH.read_bytes()
    source_sha256 = sha256_bytes(source_data)

    with Image.open(io.BytesIO(source_data)) as image:
        image.load()

        require(
            image.size == SOURCE_SIZE,
            (
                f"源图尺寸为 {image.size}，预期为 {SOURCE_SIZE}。"
                "请确认使用的是 IdleV2/hero_idle_0.png。"
            ),
        )

        source = image.convert("RGBA")

    require(
        alpha_values(source) == {0, 255},
        "源图 Alpha 不符合已核对的二值透明规格。",
    )

    require(
        source.getchannel("A").getbbox() == (35, 8, 92, 120),
        "源图有效包围盒变化，请重新核对源图版本。",
    )

    require(
        count_opaque(source) == 4038,
        "源图有效像素数量与已核对版本不同。",
    )

    return source, source_sha256


# ============================================================
# 04. 头部轮廓逐行分离
# ============================================================

# y=8..49：保留头发、发扣、额头、双侧脸部和耳朵。
#
# y=50..62：依据原图逐行限定头部左右边界，
# 排除杂色背景残留、衣领、颈部、肩部和手部。
#
# 每一行的左右坐标均包含端点。
#
# y=60..62 的下巴与颈部相接，属于人工判断的分件边界。
HEAD_ROW_LIMITS = {
    50: (44, 83),
    51: (44, 83),
    52: (46, 83),
    53: (47, 83),
    54: (49, 83),
    55: (49, 83),
    56: (54, 82),
    57: (55, 81),
    58: (55, 81),
    59: (56, 79),
    60: (60, 76),
    61: (62, 76),
    62: (65, 74),
}


def extract_head(
    source: Image.Image,
) -> tuple[
    Image.Image,
    list[tuple[int, int]],
    list[tuple[int, int]],
]:
    """
    从认可原图按原像素尺度分离完整头部。

    不旋转，不缩放，不镜像，不对整图进行量化。
    """

    head = Image.new("RGBA", HEAD_SIZE, TRANSPARENT)

    # 逐行复制认可原图中的头部像素。
    for y in range(HEAD_TOP, HEAD_BOTTOM):
        left, right = HEAD_ROW_LIMITS.get(y, (35, 91))

        for x in range(left, right + 1):
            pixel = source.getpixel((x, y))

            if pixel[3] != 0:
                head.putpixel(source_to_local(x, y), pixel)

    # --------------------------------------------------------
    # 下巴封线：估计补画 2 px。
    #
    # 原图此处由脸部接入颈部，不能直接将颈部颜色留给头件。
    # 使用同一行 x=67 的已存在下颌阴影色延伸两格。
    # --------------------------------------------------------

    chin_repairs = []

    for x in (65, 66):
        point = source_to_local(x, 62)
        replacement = source.getpixel((67, 62))

        head.putpixel(point, replacement)
        chin_repairs.append((x, 62))

    # --------------------------------------------------------
    # 发缘偏绿杂色清理。
    #
    # 仅检查源图 y=8..40 的发型区域。
    # 保留原轮廓和 Alpha，仅将 9 个低亮度偏绿像素
    # 替换为统一的冷灰描边色 #555260。
    #
    # 这是针对当前已认可源图的局部修色规则，
    # 并非对将来的所有角色执行自动去色。
    # --------------------------------------------------------

    hair_cleanup = []

    for y in range(8, 41):
        for x in range(35, 92):
            r, g, b, a = source.getpixel((x, y))

            if a and max(r, b) < g < 170:
                point = source_to_local(x, y)

                head.putpixel(
                    point,
                    (85, 82, 96, 255),
                )

                hair_cleanup.append((x, y))

    require(
        len(chin_repairs) == 2,
        "下巴封线数量异常。",
    )

    require(
        len(hair_cleanup) == 9,
        (
            f"发缘修色数量为 {len(hair_cleanup)}，"
            "预期为 9。请重新核对原图。"
        ),
    )

    return head, hair_cleanup, chin_repairs


# ============================================================
# 05. 表情分离与完整脸部底色修复
# ============================================================

# 元组结构：
#
# (源图起始 y, 结束 y, 起始 x, 结束 x, 底色 RGB, 说明)
#
# 所有区间均包含两端。
#
# 先按五官形状分离，再对局部覆盖的皮肤阴影做二次修正。
# 重复经过的坐标始终从完整 head 复制至 expression，
# 不从已经修改过的 face-base 取样。
#
# 此处保留源图中眉眼的浅色边缘、眼白、高光、虹膜、
# 眼睑和嘴部的完整色阶，避免单纯按深色阈值分离。
#
# 被表情遮挡的真实皮肤不可直接观测；
# face-base 对应区域属于邻近肤色推测修复。

FACE_PATCHES = (
    # 画面左侧：眉、眼睑、眼白、蓝色虹膜及边缘。
    (43, 43, 64, 66, "EE9069", "左眉上缘阴影"),
    (44, 45, 62, 69, "FFC9A5", "左眉及浅色过渡"),
    (46, 46, 58, 70, "FFC9A5", "左上眼睑"),
    (47, 48, 58, 69, "FFC9A5", "左眼上半部"),
    (49, 51, 58, 67, "FFC9A5", "左眼下半部"),
    (52, 52, 60, 66, "FFC9A5", "左眼下缘"),

    # 左侧靠近头发、耳侧的皮肤阴影恢复。
    (46, 46, 58, 59, "DF7B64", "左眼外侧皮肤暗部"),
    (47, 48, 58, 58, "FFBB95", "左眼外侧皮肤过渡"),

    # 画面右侧：眉、眼睑、眼白、蓝色虹膜及边缘。
    (41, 42, 79, 81, "E8A780", "右眉上缘阴影"),
    (43, 43, 77, 81, "FFC9A5", "右眉上部"),
    (44, 46, 76, 82, "FFC9A5", "右眉及上眼睑"),
    (47, 50, 76, 82, "FFC9A5", "右眼主体"),
    (51, 51, 76, 79, "FFC9A5", "右眼下半部"),
    (52, 52, 78, 79, "FFC9A5", "右眼下缘"),

    # 右侧脸颊受光和阴影过渡。
    (44, 46, 82, 82, "E3755A", "右眼外缘皮肤暗部"),
    (47, 50, 82, 82, "F18D6E", "右眼外缘皮肤过渡"),

    # 鼻部和嘴部。
    (51, 53, 74, 75, "FFC9A5", "鼻部及其阴影"),
    (57, 58, 69, 73, "FFCBA8", "嘴部及唇缘过渡"),
)


def separate_expression(
    head: Image.Image,
) -> tuple[Image.Image, Image.Image]:
    """
    生成完整头部底图和独立表情图。

    face-base：
        头发、头型、银灰发扣、耳朵和修全后的脸部底色。

    expression：
        从完整头部逐像素复制的眉、眼、鼻、嘴。

    不在 face-base 上挖透明孔。
    """

    face_base = head.copy()
    expression = Image.new("RGBA", HEAD_SIZE, TRANSPARENT)

    for y_start, y_end, x_start, x_end, hex_color, note in FACE_PATCHES:
        replacement = rgba_from_hex(hex_color)

        for source_y in range(y_start, y_end + 1):
            for source_x in range(x_start, x_end + 1):
                local_point = source_to_local(source_x, source_y)

                original = head.getpixel(local_point)

                require(
                    original[3] == 255,
                    (
                        f"表情分离超出头部有效区域："
                        f"{note} ({source_x}, {source_y})"
                    ),
                )

                # 保存原始五官完整 RGBA。
                expression.putpixel(local_point, original)

                # 在底图中修复其遮挡的皮肤。
                face_base.putpixel(local_point, replacement)

    return face_base, expression


# ============================================================
# 06. 像素验证
# ============================================================

def verify_artwork(
    source: Image.Image,
    head: Image.Image,
    face_base: Image.Image,
    expression: Image.Image,
    hair_cleanup: list[tuple[int, int]],
    chin_repairs: list[tuple[int, int]],
) -> dict:
    require(
        HEAD_SIZE == EXPECTED_HEAD_SIZE,
        f"头部规格异常：{HEAD_SIZE}",
    )

    for name, image in (
        ("head.png", head),
        ("face-base.png", face_base),
        ("expression.png", expression),
    ):
        require(
            image.mode == "RGBA",
            f"{name} 不是 RGBA。",
        )

        require(
            image.size == EXPECTED_HEAD_SIZE,
            f"{name} 尺寸异常：{image.size}",
        )

        require(
            alpha_values(image) == {0, 255},
            f"{name} 存在非二值 Alpha。",
        )

        # 透明区域必须使用零 RGB，避免残留背景色。
        hidden_rgb_errors = sum(
            1
            for r, g, b, a in image.getdata()
            if a == 0 and (r != 0 or g != 0 or b != 0)
        )

        require(
            hidden_rgb_errors == 0,
            f"{name} 存在透明 RGB 残留。",
        )

    head_bbox = head.getchannel("A").getbbox()

    require(
        head_bbox == (0, 0, 57, 55),
        f"头部没有裁到紧包围盒：{head_bbox}",
    )

    require(
        head.getchannel("A").tobytes()
        == face_base.getchannel("A").tobytes(),
        "脸部底图存在透明孔或轮廓变化。",
    )

    head_count = count_opaque(head)
    base_count = count_opaque(face_base)
    expression_count = count_opaque(expression)

    require(
        head_count == EXPECTED_HEAD_PIXELS,
        (
            f"头部有效像素数量 {head_count}，"
            f"预期 {EXPECTED_HEAD_PIXELS}。"
        ),
    )

    require(
        base_count == EXPECTED_HEAD_PIXELS,
        (
            f"底图有效像素数量 {base_count}，"
            f"预期 {EXPECTED_HEAD_PIXELS}。"
        ),
    )

    require(
        expression_count == EXPECTED_EXPRESSION_PIXELS,
        (
            f"表情有效像素数量 {expression_count}，"
            f"预期 {EXPECTED_EXPRESSION_PIXELS}。"
        ),
    )

    # 使用标准 Alpha Over 重新叠合。
    recomposed = Image.alpha_composite(face_base, expression)

    rgba_differences = count_rgba_differences(head, recomposed)

    require(
        rgba_differences == 0,
        f"两层叠合存在 {rgba_differences} 个不同 RGBA 像素。",
    )

    require(
        recomposed.tobytes() == head.tobytes(),
        "两层叠合字节不完全一致。",
    )

    # 确认表情的每个有效像素均来自完整 head。
    # 同时确认底图没有修改任何表情范围以外的像素。
    for y in range(HEAD_SIZE[1]):
        for x in range(HEAD_SIZE[0]):
            point = (x, y)

            head_pixel = head.getpixel(point)
            base_pixel = face_base.getpixel(point)
            expression_pixel = expression.getpixel(point)

            if expression_pixel[3] == 255:
                require(
                    expression_pixel == head_pixel,
                    f"表情像素没有保留原 RGBA：{point}",
                )

                require(
                    base_pixel[3] == 255,
                    f"表情下方存在透明孔：{point}",
                )

            else:
                require(
                    base_pixel == head_pixel,
                    f"底图修改了非表情区域：{point}",
                )

    # 检查完整 head 与源图之间的改色范围。
    actual_changes = set()

    for y in range(HEAD_SIZE[1]):
        for x in range(HEAD_SIZE[0]):
            head_pixel = head.getpixel((x, y))

            if head_pixel[3] == 0:
                continue

            source_point = local_to_source(x, y)
            source_pixel = source.getpixel(source_point)

            if head_pixel != source_pixel:
                actual_changes.add(source_point)

    documented_changes = set(hair_cleanup) | set(chin_repairs)

    require(
        actual_changes == documented_changes,
        (
            "发现未记录的头部改色坐标："
            f"{sorted(actual_changes ^ documented_changes)}"
        ),
    )

    require(
        len(actual_changes) == EXPECTED_CLEANUP_PIXELS,
        (
            f"完整头部改色数量为 {len(actual_changes)}，"
            f"预期为 {EXPECTED_CLEANUP_PIXELS}。"
        ),
    )

    # 检查下巴以下和已排除衣领区域没有重新引入像素。
    for source_y, (left, right) in HEAD_ROW_LIMITS.items():
        for source_x in range(HEAD_LEFT, HEAD_RIGHT):
            if left <= source_x <= right:
                continue

            local_point = source_to_local(source_x, source_y)

            require(
                head.getpixel(local_point)[3] == 0,
                (
                    "下脸轮廓外出现残留像素："
                    f"({source_x}, {source_y})"
                ),
            )

    head_colors = image_palette(head)
    base_colors = image_palette(face_base)
    expression_colors = image_palette(expression)

    all_colors = (
        set(head_colors)
        | set(base_colors)
        | set(expression_colors)
    )

    return {
        "head_count": head_count,
        "base_count": base_count,
        "expression_count": expression_count,
        "transparent_count": HEAD_SIZE[0] * HEAD_SIZE[1] - head_count,
        "rgba_differences": rgba_differences,
        "head_bbox": head_bbox,
        "expression_bbox": expression.getchannel("A").getbbox(),
        "head_colors": head_colors,
        "base_colors": base_colors,
        "expression_colors": expression_colors,
        "all_colors": all_colors,
        "actual_changes": sorted(
            actual_changes,
            key=lambda point: (point[1], point[0]),
        ),
    }


# ============================================================
# 07. 放大核对图
# ============================================================

def make_preview(
    head: Image.Image,
    face_base: Image.Image,
    expression: Image.Image,
) -> Image.Image:
    """
    三联放大核对图，从左到右：
        完整头部 / 无表情底图 / 独立表情

    使用最近邻整数放大 8 倍。
    仅预览使用蓝灰背景，实际交付的三个部件都是真透明。
    """

    width, height = HEAD_SIZE

    preview = Image.new(
        "RGB",
        (width * 3, height),
        PREVIEW_BACKGROUND,
    )

    for index, image in enumerate((head, face_base, expression)):
        preview.paste(
            image,
            (index * width, 0),
            image,
        )

    preview = preview.resize(
        (
            preview.width * PREVIEW_SCALE,
            preview.height * PREVIEW_SCALE,
        ),
        NEAREST,
    )

    require(
        preview.size == (1368, 440),
        f"预览图尺寸异常：{preview.size}",
    )

    return preview


# ============================================================
# 08. 色板与文档
# ============================================================

def format_points(points: list[tuple[int, int]]) -> str:
    return "、".join(
        f"`({x}, {y})`"
        for x, y in sorted(points, key=lambda p: (p[1], p[0]))
    )


def make_palette_table(stats: dict) -> str:
    """
    列出实际使用的全部 RGB 色值及各图层中的像素数量。

    保留原图细微色差，不把原始多色素材错误地描述成
    已完成十六色或三十二色量化的像素图。
    """

    head_colors = stats["head_colors"]
    base_colors = stats["base_colors"]
    expression_colors = stats["expression_colors"]

    all_colors = stats["all_colors"]

    def sort_key(color: tuple[int, int, int]):
        total_count = (
            head_colors[color]
            + base_colors[color]
            + expression_colors[color]
        )

        return -total_count, color

    rows = [
        "| RGB | head | face-base | expression |",
        "|---|---:|---:|---:|",
    ]

    for color in sorted(all_colors, key=sort_key):
        rows.append(
            f"| `{rgb_hex(color)}` "
            f"| {head_colors[color]} "
            f"| {base_colors[color]} "
            f"| {expression_colors[color]} |"
        )

    return "\n".join(rows)


def make_readme(
    source: Image.Image,
    source_sha256: str,
    stats: dict,
    hair_cleanup: list[tuple[int, int]],
    chin_repairs: list[tuple[int, int]],
    encoded_images: dict[str, bytes],
) -> str:
    source_bbox = source.getchannel("A").getbbox()

    source_feet_x = [
        x
        for x in range(source.width)
        if source.getpixel((x, 119))[3] == 255
    ]

    palette_table = make_palette_table(stats)

    image_hash_rows = "\n".join(
        f"| `{name}` | `{sha256_bytes(data)}` |"
        for name, data in encoded_images.items()
    )

    patches_table = "\n".join(
        (
            f"| {note} | {x_start}–{x_end} "
            f"| {y_start}–{y_end} | `#{color.upper()}` |"
        )
        for (
            y_start,
            y_end,
            x_start,
            x_end,
            color,
            note,
        ) in FACE_PATCHES
    )

    limits_table = "\n".join(
        f"| {y} | {left} | {right} |"
        for y, (left, right) in HEAD_ROW_LIMITS.items()
    )

    return f"""# 白发剑士 · 头部像素母版

版本：P0-3 / basic-v1 / identity  
日期：2026-12-25  
用途：主角身份锁定、待机对齐、同朝向动作清稿与表情复用。

## 1. 输入与交付

唯一绘画输入：

`{SOURCE_RELATIVE.as_posix()}`

源图 SHA-256：

`{source_sha256}`

| 文件 | 规格 | 内容 |
|---|---|---|
| `head.png` | 57×55 RGBA | 完整头部，含当前表情 |
| `face-base.png` | 57×55 RGBA | 发型、头型、银扣、耳朵与修全的脸部底色 |
| `expression.png` | 57×55 RGBA | 眉、眼、鼻、嘴及相关像素过渡 |
| `preview.png` | 1368×440 RGB | 最近邻 8 倍三联核对图 |
| `build.py` | Python | 确定性重建脚本 |
| `README.md` | UTF-8 | 坐标、色板、分件与验证记录 |

`preview.png` 从左到右依次为完整头部、无表情底图、独立表情。

蓝灰背景只用于放大预览。三个实际部件均为真透明 PNG。

## 2. 坐标系统

- 使用 PNG 左上角原点，X 向右，Y 向下。
- 像素索引从 0 开始。
- 裁切矩形使用左闭右开、上闭下开。
- 原始画布：128×128。
- 源图有效包围盒：`{source_bbox}`，即 57×112。
- 头部源图包围盒：`(35, 8, 92, 63)`。
- 头部有效像素范围：X=35–91，Y=8–62。
- 局部画布：57×55。
- 项目尺度：32 PPU。
- 方向：保持原图，面朝画面右侧，不镜像。
- 原始像素尺度：1:1。

局部坐标映射：

```text
local_x = source_x - 35
local_y = source_y - 8

source_x = local_x + 35
source_y = local_y + 8
```

将头部恢复至原始 128×128 画布时，三个部件的左上角均放在 `(35, 8)`。

## 3. 锚点

| 锚点 | 源图坐标 | 头部局部坐标 | 性质 |
|---|---:|---:|---|
| 原始画布底中 | (64, 128) | (29, 120) | 画布边界，符合原图底中 Pivot |
| 角色脚底基准 | (64, 120) | (29, 112) | 画布中轴与可见鞋底下边界 |
| 鞋底末行 | y=119 | y=111 | 实测像素行 |
| 可见头顶 | y=8 | y=0 | 实测像素行 |
| 画面左侧虹膜中心 | (64, 49) | (29, 41) | 估计 |
| 画面右侧虹膜中心 | (78, 49) | (43, 41) | 估计 |
| 双眼中点 | (71, 49) | (36, 41) | 由两个虹膜锚点计算 |
| 头部紧框像素中心 | (63, 35) | (28, 27) | 包围盒像素索引中心 |
| 下巴中心 | (70, 62) | (35, 54) | 估计，包含封线判断 |

源图鞋底最后一行非透明 X 坐标：`{source_feet_x}`。

注意：

1. 脚底基准 X=64 是项目画布中轴，不是最低一行鞋底像素的平均 X。
2. 脚底基准 y=120 是鞋底像素末行 y=119 的下边界。
3. 原画布底中 y=128 与可见脚底 y=120 之间有 8 px 留白。
4. 头部紧框像素中心是几何参考，不代表头骨中心、颈部关节或三维旋转轴。
5. 头部紧框按连续画布边界计算的几何中心为源图 `(63.5, 35.5)`，局部 `(28.5, 27.5)`。
6. 虹膜、下巴中心和被遮挡的皮肤属于人工估计，不作为精确三维关节测量值。

## 4. 分件约定

沿用项目头部与表情分件边界。

### face-base.png

保留：

- 原图白色不对称刘海。
- 后侧尖发与发梢轮廓。
- 侧边银灰发扣。
- 灰紫色头发阴影与深色轮廓。
- 耳朵、脸型、下颌与皮肤底色。

排除：

- 当前眉毛和眼睛。
- 当前鼻部表情像素。
- 当前嘴部像素。
- 衣领、颈部、肩部、手臂与手部。

头发和银扣继续作为一个头部逻辑件，不额外拆成独立换装槽。

### expression.png

保留认可图的眉眼、眼白、睫线、蓝色虹膜、眼部高光、鼻部及嘴部。

表情不是通过简单色值阈值筛选，而是通过源图坐标逐行指定范围。浅色眼白和眉眼过渡也保留原始 RGBA。

### 叠合顺序

```python
from PIL import Image

base = Image.open("face-base.png").convert("RGBA")
expression = Image.open("expression.png").convert("RGBA")
head = Image.open("head.png").convert("RGBA")

result = Image.alpha_composite(base, expression)

assert result.tobytes() == head.tobytes()
```

两层使用同一尺寸、同一原点，不需要额外平移。

## 5. 头部轮廓与清稿规则

### 5.1 直接继承的区域

源图 y=8–49 保留 x=35–91 范围内的原始非透明头部像素。

不对头发做重新采样，不改变发扣位置，不放大眼睛，不镜像，不对整图执行自动平滑或颜色量化。

### 5.2 下脸与颈部交界

以下为源图坐标，左右端点均包含。

| 源图 Y | 最左 X | 最右 X |
|---:|---:|---:|
{limits_table}

每行仅复制限定范围内的原始非透明像素。

耳缘、面颊和下巴与身体之间的分界是依据当前静态原图进行的人工判读。

### 5.3 发缘修色

原图部分白发边缘存在偏绿色低亮度像素。

只在 y=8–40 内检查满足 `max(R, B) < G < 170` 的非透明像素，将其统一替换为冷灰描边色 `#555260`。

修色数量：{len(hair_cleanup)} px。

源图坐标：

{format_points(hair_cleanup)}

这条规则仅针对已核对的当前源图，不应直接套用于其他角色或其他动作帧。

### 5.4 下巴封线

估计补画：{len(chin_repairs)} px。

源图坐标：

{format_points(chin_repairs)}

使用源图 `(67, 62)` 处的下颌阴影色 `{rgb_hex(source.getpixel((67, 62)))}` 向左补齐。

这是为独立头件恢复下巴边缘做的局部推测，原图中的真实遮挡关系无法从单帧完全还原。

### 5.5 完整头部与源图的区别

完整头部有效区域中，实际改变 RGB 的像素共 {len(stats["actual_changes"])} 个：

- 发缘偏绿点：{len(hair_cleanup)} 个。
- 下巴封线：{len(chin_repairs)} 个。

除此之外，保留区域中的完整头部像素直接继承源图 RGBA。

裁掉的身体区域不计入改色数量。

## 6. 脸部底色恢复记录

原图五官下方的真实皮肤无法直接观察，以下底色属于根据邻近肤色和受光方向进行的估计。

底图修复不是挖透明孔。每个表情有效像素下方均保留不透明皮肤。

下表使用源图坐标，区间端点均包含。后面的局部阴影修复可以覆盖前面的基础填色。

| 区域 | 源图 X | 源图 Y | 修复色 |
|---|---:|---:|---|
{patches_table}

表情层始终从完整 `head.png` 取原始像素，而不是从已修复的 `face-base.png` 取色。

## 7. 主要色板

以下是本次清稿采用的代表色与可复用色阶。

| 区域 | RGB | 用法 |
|---|---|---|
| 白发高光 | `#FFFFFF` | 发束主要高光 |
| 银灰浅色 | `#DFDDEE` | 浅发束及银灰过渡 |
| 银灰中间色 | `#B9B5CA` | 发束暗面过渡 |
| 灰紫阴影 | `#6E6B83` | 发束阴影参考 |
| 冷灰描边 | `#555260` | 偏绿发缘修正 |
| 头发深色 | `#443F4B` | 深部结构参考 |
| 主肤色 | `#FFC9A5` | 面部底色 |
| 浅暖肤色 | `#FFCBA8` | 嘴部底色恢复 |
| 侧面肤色 | `#FFBB95` | 眼侧肤色过渡 |
| 暖阴影 | `#EE9069` | 眉下、发下阴影 |
| 右侧阴影 | `#E8A780` | 右眉附近皮肤 |
| 脸缘过渡 | `#F18D6E` | 右侧面颊 |
| 脸缘暗色 | `#E3755A` | 右侧暗部 |
| 左侧暗色 | `#DF7B64` | 左眼外缘阴影 |
| 深眼线 | `#241632` | 眼睑参考 |
| 深蓝虹膜 | `#0B1A61` | 虹膜上部 |
| 蓝色虹膜 | `#135BD9` | 虹膜主体 |
| 亮蓝虹膜 | `#1561EF` | 虹膜亮部 |
| 唇色 | `#A94448` | 嘴部参考 |
| 鼻部阴影 | `#C85F48` | 鼻部参考 |

本版优先保留认可源图身份与原始像素，不执行全局减色。源图含较多非常接近的 RGB 色值。

后续若制作有限色板版本，应另存版本并重新进行脸部身份核对。

## 8. 动作复用规则

1. 头部朝向没有改变时，直接复用头件和表情锚点。
2. 以整数像素平移，不通过双线性缩放获得新动作。
3. 不随身体单帧包围盒变化而缩放头部。
4. 先对齐双眼中点与下巴，再检查头发、发扣和颈部接缝。
5. 发梢可以根据动作产生滞后，银扣和头骨位置不应独立漂移。
6. 眨眼、闭眼、受击表情优先替换 expression 层。
7. 转头或大幅度俯仰时，应重新确认可见面和遮挡区域，不能把当前正斜侧脸强行拉伸为另一角度。
8. 头部底图在当前表情范围以外没有推测完整头发下方被遮挡的颅骨或额头。
9. 独立头件接入身体时，应由上身提供颈部和接缝，并依动作处理前后遮挡。
10. 本目录只提供静态身份样板，不代表三维动作、走路循环或横斩已经验收。

## 9. 自动验证结果

| 检查项 | 结果 |
|---|---:|
| 源图尺寸 | 128×128 |
| 源图有效像素 | {count_opaque(source)} |
| 头部尺寸 | 57×55 |
| 头部紧包围盒 | `{stats["head_bbox"]}` |
| 表情有效包围盒 | `{stats["expression_bbox"]}` |
| 完整头部有效像素 | {stats["head_count"]} |
| 完整底图有效像素 | {stats["base_count"]} |
| 表情有效像素 | {stats["expression_count"]} |
| 完整头部透明像素 | {stats["transparent_count"]} |
| 完整头部不同 RGB 数 | {len(stats["head_colors"])} |
| 底图不同 RGB 数 | {len(stats["base_colors"])} |
| 表情不同 RGB 数 | {len(stats["expression_colors"])} |
| 三层 RGB 并集 | {len(stats["all_colors"])} |
| 两层叠合 RGBA 差异 | {stats["rgba_differences"]} |
| 非二值 Alpha | 0 |
| 透明区域 RGB 残留 | 0 |
| 底图 Alpha 与完整头部差异 | 0 |
| 表情区域外底图改色 | 0 |
| 完整头部局部清稿像素 | {len(stats["actual_changes"])} |
| PNG 编解码像素差异 | 0 |

自动验证覆盖尺寸、Alpha、像素内容、分件范围、重新合成和 PNG 编解码。

发型身份、衣领与手部残留等语义判断依据原图和放大图人工核对；自动验证不能代替后续动作场景下的视觉验收。

## 10. 文件校验值

| 文件 | SHA-256 |
|---|---|
{image_hash_rows}

## 11. 重建方式

在项目根目录运行：

```powershell
python -B .agents/art/swordsman/2026-12-25/basic-v1/identity/build.py
```

依赖 Python 3.9+ 和 Pillow。

脚本不联网，不读取其他角色图，不修改 `Assets/`、配置、Git、交接和其他任务目录。

脚本只向自身目录写出三个透明 PNG、一个放大预览 PNG 和本 README。

如果认可源图发生变化，脚本可能因为包围盒、像素数量或局部修色数量不同而中止。此时应重新核对分件边界，而不是直接删除验证条件。

## 12. 完整实测色板

以下列出三个透明部件使用的所有非透明 RGB 色值。

按三个部件合计出现次数降序排列。计数为像素数量，允许同一 RGB 同时出现在多个图层。

{palette_table}
"""


# ============================================================
# 09. 主程序
# ============================================================

def main() -> None:
    print("[1/6] Reading approved IdleV2 source...")

    source, source_sha256 = load_source()

    print(f"      Source: {SOURCE_PATH}")
    print(f"      SHA-256: {source_sha256}")

    print("[2/6] Extracting head silhouette...")

    head, hair_cleanup, chin_repairs = extract_head(source)

    print(f"      Hair cleanup: {len(hair_cleanup)} px")
    print(f"      Chin repairs: {len(chin_repairs)} px")

    print("[3/6] Separating expression and restoring face base...")

    face_base, expression = separate_expression(head)

    print("[4/6] Verifying pixel identity...")

    stats = verify_artwork(
        source=source,
        head=head,
        face_base=face_base,
        expression=expression,
        hair_cleanup=hair_cleanup,
        chin_repairs=chin_repairs,
    )

    print(f"      Head: {stats['head_count']} opaque pixels")
    print(f"      Face base: {stats['base_count']} opaque pixels")
    print(f"      Expression: {stats['expression_count']} opaque pixels")
    print(f"      RGBA differences: {stats['rgba_differences']}")

    print("[5/6] Preparing preview, PNG files and README...")

    preview = make_preview(
        head=head,
        face_base=face_base,
        expression=expression,
    )

    images = {
        "head.png": head,
        "face-base.png": face_base,
        "expression.png": expression,
        "preview.png": preview,
    }

    encoded_images = {}

    for filename, image in images.items():
        encoded = encode_png(image)

        verify_png_roundtrip(
            filename=filename,
            image=image,
            encoded=encoded,
        )

        encoded_images[filename] = encoded

    readme = make_readme(
        source=source,
        source_sha256=source_sha256,
        stats=stats,
        hair_cleanup=hair_cleanup,
        chin_repairs=chin_repairs,
        encoded_images=encoded_images,
    )

    print("[6/6] Writing files to script directory...")

    require(
        OUTPUT_DIR.is_dir(),
        f"脚本目录不存在：{OUTPUT_DIR}",
    )

    # 固定输出清单，不创建其他文件和目录。
    files_to_write = {
        **encoded_images,
        "README.md": readme.encode("utf-8"),
    }

    # 写入前检查全部目标路径。
    # 禁止通过已有符号链接将输出写到脚本目录之外。
    for filename in files_to_write:
        target = OUTPUT_DIR / filename

        require(
            target.parent.resolve() == OUTPUT_DIR,
            f"输出路径超出指定目录：{target}",
        )

        require(
            not target.is_symlink(),
            f"拒绝覆盖符号链接：{target}",
        )

        if target.exists():
            require(
                target.is_file(),
                f"输出目标不是普通文件：{target}",
            )

    for filename, content in files_to_write.items():
        target = OUTPUT_DIR / filename

        target.write_bytes(content)

        require(
            target.read_bytes() == content,
            f"写出后文件校验失败：{target}",
        )

        print(f"      {filename}: {len(content):,} bytes")

    # 从实际写出的磁盘文件重新读取并验证两层叠合。
    with Image.open(OUTPUT_DIR / "head.png") as image:
        disk_head = image.convert("RGBA")

    with Image.open(OUTPUT_DIR / "face-base.png") as image:
        disk_base = image.convert("RGBA")

    with Image.open(OUTPUT_DIR / "expression.png") as image:
        disk_expression = image.convert("RGBA")

    disk_composite = Image.alpha_composite(
        disk_base,
        disk_expression,
    )

    disk_diff = count_rgba_differences(
        disk_head,
        disk_composite,
    )

    require(
        disk_diff == 0,
        f"落盘后重新合成存在 {disk_diff} 个不同像素。",
    )

    print()
    print("PASS")
    print(f"Output directory: {OUTPUT_DIR}")
    print("Head size: 57 x 55")
    print("Head source offset: (35, 8)")
    print("Head opaque pixels: 2191")
    print("Expression opaque pixels: 175")
    print("Alpha: 0 / 255")
    print("RGBA composite differences: 0")
    print("Preview: 1368 x 440, nearest-neighbor 8x")
    print("All output files verified.")


if __name__ == "__main__":
    main()
