from pathlib import Path
from collections import deque
import json
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "双手挥砍六帧.png"
CANVAS = (224, 192)
SCALE = 0.20
ROOT_X = 112
FOOT_Y = 176
DURATIONS = [300, 90, 65, 65, 120, 600]
GIF_DURATIONS = [300, 90, 60, 60, 120, 600]


def remove_border_white(image):
    rgba = image.convert("RGBA")
    width, height = rgba.size
    pixels = rgba.load()
    seen = bytearray(width * height)
    queue = deque()

    def background(x, y):
        rgb = pixels[x, y][:3]
        return min(rgb) >= 225 and max(rgb) - min(rgb) <= 32

    border = [(x, 0) for x in range(width)]
    border += [(x, height - 1) for x in range(width)]
    border += [(0, y) for y in range(height)]
    border += [(width - 1, y) for y in range(height)]
    for x, y in border:
        pos = y * width + x
        if not seen[pos] and background(x, y):
            seen[pos] = 1
            queue.append((x, y))
    while queue:
        x, y = queue.popleft()
        r, g, b, _ = pixels[x, y]
        pixels[x, y] = (r, g, b, 0)
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < width and 0 <= ny < height:
                pos = ny * width + nx
                if not seen[pos] and background(nx, ny):
                    seen[pos] = 1
                    queue.append((nx, ny))
    return rgba, sum(seen)


def isolate_known_cross_cell_fragment(image, index):
    # Only the verified seven-pixel fragment from frame 4 in frame 5's left edge.
    # Keep raw_cell and alpha_cell untouched. Do not discard other small components.
    cleaned = image.copy()
    report = {"removed_pixels": 0, "bbox": None, "coordinates": []}
    if index != 4:
        return cleaned, report
    pixels = cleaned.load()
    width, height = cleaned.size
    seed = (0, 355)
    assert pixels[seed][3] != 0, "Known edge fragment no longer matches the source"
    component = {seed}
    queue = deque([seed])
    while queue:
        x, y = queue.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if (0 <= nx < width and 0 <= ny < height
                    and (nx, ny) not in component and pixels[nx, ny][3]):
                component.add((nx, ny))
                queue.append((nx, ny))
    expected = {(0, y) for y in range(355, 362)}
    assert component == expected, "Stop rather than remove an unexpected component"
    for x, y in component:
        r, g, b, _ = pixels[x, y]
        pixels[x, y] = (r, g, b, 0)
    report = {
        "removed_pixels": len(component),
        "bbox": [0, 355, 1, 362],
        "coordinates": sorted(component),
        "reason": "第4格越界进入第5格的贴左边剑尖碎片；仅在派生预览隔离，未补回第4格。原格和去底原格均保留。",
        "other_small_components": "保留，包括靠近第5帧剑尖的46像素分量。",
    }
    return cleaned, report


def blue_waist_center(image, bbox):
    # Alignment only; no changes to joints, hands, sword, or relative positions.
    x0, y0, x1, y1 = bbox
    low = round(y0 + (y1 - y0) * 0.55)
    high = round(y0 + (y1 - y0) * 0.79)
    xs = []
    for y in range(low, high):
        for x in range(x0, x1):
            r, g, b, a = image.getpixel((x, y))
            if a and b >= r * 1.22 and b >= g * 1.05 and b - r >= 22:
                xs.append(x)
    xs.sort()
    return xs[len(xs) // 2] if xs else (x0 + x1) // 2


def checkerboard(size):
    out = Image.new("RGBA", size)
    draw = ImageDraw.Draw(out)
    for y in range(0, size[1], 8):
        for x in range(0, size[0], 8):
            color = (234, 236, 239, 255) if (x // 8 + y // 8) % 2 == 0 else (215, 219, 225, 255)
            draw.rectangle((x, y, x + 7, y + 7), fill=color)
    return out


def foreground_count(image):
    hist = image.getchannel("A").histogram()
    return sum(hist[1:])


def main():
    source = Image.open(SOURCE).convert("RGB")
    width, height = source.size
    assert width % 3 == 0 and height % 2 == 0
    cell_w, cell_h = width // 3, height // 2
    scaled_size = (round(cell_w * SCALE), round(cell_h * SCALE))
    effective_scale = (scaled_size[0] / cell_w, scaled_size[1] / cell_h)
    assert effective_scale[0] == effective_scale[1], "Scaling must remain uniform"
    frames = []
    checks = []
    for index in range(6):
        col, row = index % 3, index // 3
        box = (col * cell_w, row * cell_h, (col + 1) * cell_w, (row + 1) * cell_h)
        raw = source.crop(box)
        raw.save(ROOT / f"raw_cell_{index:02d}.png")
        original_alpha, removed = remove_border_white(raw)
        original_alpha.save(ROOT / f"alpha_cell_{index:02d}.png")
        original_bbox = original_alpha.getbbox()
        right_edge = sum(original_alpha.getpixel((cell_w - 1, y))[3] != 0 for y in range(cell_h))
        left_edge = sum(original_alpha.getpixel((0, y))[3] != 0 for y in range(cell_h))
        alpha, isolation = isolate_known_cross_cell_fragment(original_alpha, index)
        bbox = alpha.getbbox()
        assert bbox is not None
        waist_x = blue_waist_center(alpha, bbox)
        resized = alpha.resize(scaled_size, Image.Resampling.NEAREST)
        resized_bbox = resized.getbbox()
        assert resized_bbox is not None
        dx = ROOT_X - round(waist_x * effective_scale[0])
        dy = FOOT_Y - resized_bbox[3]
        mapped_bbox = [resized_bbox[0] + dx, resized_bbox[1] + dy,
                       resized_bbox[2] + dx, resized_bbox[3] + dy]
        crops_visible = (mapped_bbox[0] < 0 or mapped_bbox[1] < 0
                         or mapped_bbox[2] > CANVAS[0] or mapped_bbox[3] > CANVAS[1])
        assert not crops_visible, f"Derived canvas would crop frame {index + 1}"
        frame = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
        frame.alpha_composite(resized, (dx, dy))
        assert foreground_count(frame) == foreground_count(resized), "Foreground was lost during placement"
        assert frame.getbbox() == tuple(mapped_bbox)
        frame.save(ROOT / f"frame_{index:02d}.png")
        frames.append(frame)
        checks.append({
            "index": index,
            "source_cell": box,
            "original_content_bbox": original_bbox,
            "content_bbox_after_fragment_isolation": bbox,
            "cross_cell_fragment_isolation": isolation,
            "waist_x_estimate": waist_x,
            "requested_uniform_scale": SCALE,
            "effective_scale_after_size_rounding": effective_scale,
            "translation_after_scale": [dx, dy],
            "aligned_bbox_pixels": mapped_bbox,
            "background_pixels_removed": removed,
            "left_edge_content_pixels_in_original_cell": left_edge,
            "right_edge_content_pixels_in_original_cell": right_edge,
            "source_may_be_clipped_or_contaminated": bool(left_edge or right_edge),
            "derived_canvas_crops_visible_bbox": crops_visible,
            "resized_foreground_pixel_count": foreground_count(resized),
            "placed_foreground_pixel_count": foreground_count(frame),
            "foot_y_exclusive": frame.getbbox()[3],
            "duration_ms_for_apng": DURATIONS[index],
        })
    sheet = Image.new("RGBA", (CANVAS[0] * 3, CANVAS[1] * 2), (0, 0, 0, 0))
    strip = Image.new("RGBA", (CANVAS[0] * 6, CANVAS[1]), (0, 0, 0, 0))
    preview_size = (CANVAS[0] * 3, CANVAS[1] * 3)
    gif_frames = []
    for index, frame in enumerate(frames):
        sheet.alpha_composite(frame, ((index % 3) * CANVAS[0], (index // 3) * CANVAS[1]))
        strip.alpha_composite(frame, (index * CANVAS[0], 0))
        display = checkerboard(CANVAS)
        display.alpha_composite(frame)
        gif_frames.append(display.convert("RGB").resize(preview_size, Image.Resampling.NEAREST))
    sheet.save(ROOT / "frames_sheet.png")
    strip.save(ROOT / "frames_strip.png")
    # Shared GIF palette; no additional motion or interpolated frames.
    palette_source = Image.new("RGB", (preview_size[0] * 3, preview_size[1] * 2))
    for index, display in enumerate(gif_frames):
        palette_source.paste(display, ((index % 3) * preview_size[0], (index // 3) * preview_size[1]))
    shared_palette = palette_source.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    indexed = [frame.quantize(palette=shared_palette, dither=Image.Dither.NONE) for frame in gif_frames]
    indexed[0].save(ROOT / "双手挥砍连续预览.gif", save_all=True, append_images=indexed[1:],
                    duration=GIF_DURATIONS, loop=0, optimize=False, disposal=2)
    frames[0].save(ROOT / "双手挥砍连续预览.apng.png", format="PNG", save_all=True,
                   append_images=frames[1:], duration=DURATIONS, loop=0, disposal=0, blend=0)
    tile_size = (CANVAS[0] * 3 // 2, CANVAS[1] * 3 // 2)
    margin, gap, label_height = 20, 16, 25
    contact_size = (margin * 2 + tile_size[0] * 3 + gap * 2,
                    margin * 2 + (tile_size[1] + label_height) * 2 + gap)
    contact = Image.new("RGB", contact_size, (245, 246, 248))
    draw = ImageDraw.Draw(contact)
    font = ImageFont.load_default()
    for index, frame in enumerate(frames):
        ox = margin + (index % 3) * (tile_size[0] + gap)
        oy = margin + (index // 3) * (tile_size[1] + label_height + gap)
        draw.text((ox + 8, oy + 6), f"FRAME {index + 1}   {GIF_DURATIONS[index]} ms", font=font, fill=(40, 45, 55))
        display = checkerboard(CANVAS)
        display.alpha_composite(frame)
        contact.paste(display.convert("RGB").resize(tile_size, Image.Resampling.NEAREST), (ox, oy + label_height))
    contact.save(ROOT / "六帧动作对照.png")

    with Image.open(ROOT / "双手挥砍连续预览.gif") as gif:
        assert gif.n_frames == 6
        saved_gif_durations = []
        for index in range(gif.n_frames):
            gif.seek(index)
            saved_gif_durations.append(gif.info["duration"])
        assert saved_gif_durations == GIF_DURATIONS
    with Image.open(ROOT / "双手挥砍连续预览.apng.png") as apng:
        assert apng.n_frames == 6
        for index, expected_frame in enumerate(frames):
            apng.seek(index)
            assert apng.info["duration"] == DURATIONS[index]
            assert apng.convert("RGBA").tobytes() == expected_frame.tobytes()
    for frame in frames:
        assert set(frame.getchannel("A").getdata()) <= {0, 255}

    result = {
        "status": "REVIEW_ONLY_MOTION_CONTINUITY_NOT_APPROVED",
        "date": "2026-12-22",
        "scope": "用户要求基于双手挥砍关键姿势v2制作连续图；六帧确认稿，不是正式动作入库。",
        "inputs": [
            "用户DNF截图（仅这张从右到左理解动作）",
            "dnf-twohand-slash-keypose-v2/双手挥砍姿势.png",
        ],
        "request_failures": [
            "前两次请求Maximum call stack size exceeded，均明确没有生成、没有扣费。",
            "检查原图尺寸与元信息后，将两份参考制作成轻量RGB JPG副本，保留相同参考内容，第三次成功；原因未被服务明确诊断，不能确定为元信息故障。",
        ],
        "successful_generations": 1,
        "model": "未指定，服务默认；未回传明确模型标识。",
        "cost": "生成前说明约5–10积分；实际扣费未返回。失败请求明确未扣费。",
        "source_size": [width, height],
        "source_mode": "RGB",
        "grid": [3, 2],
        "source_cell_size": [cell_w, cell_h],
        "output_order": "上排左至右1/2/3，下排左至右4/5/6；不反转生成图。",
        "frames": 6,
        "canvas": CANVAS,
        "normalization": "全帧统一缩放至166×166，名义0.20、尺寸取整后166/832；按蓝色腰裤估计中心和实际脚底平移至224×192共同画布，无额外裁切。没有单帧拉伸、旋转、手绘补动作或插帧。",
        "fragment_handling": "只在第5帧派生预览中隔离已核实的7像素贴左边跨格碎片；原始整图、raw_cell和alpha_cell保留该缺陷，未重建第4帧剑尖，其他小分量保留。",
        "alpha": "边界连通近白去底；非原生透明，可能残留封闭白底或有近白边缘损失。派生帧Alpha仅0/255。",
        "gif_durations_ms": saved_gif_durations,
        "apng_durations_ms": DURATIONS,
        "timing_source": "为查看动作手工设置，不是DNF原始时间或模型输出时间。末帧长停顿后重新播放，不表示无缝循环。",
        "validation": {
            "gif_frames": 6,
            "gif_size": preview_size,
            "gif_durations_verified": True,
            "apng_frames": 6,
            "apng_matches_rgba_frames": True,
            "apng_durations_verified": True,
            "all_frames_have_binary_alpha": True,
            "all_frames_keep_resized_foreground_pixels": True,
            "all_derived_canvases_avoid_additional_clipping": True,
            "sheet_size": sheet.size,
            "strip_size": strip.size,
            "contact_size": contact.size,
        },
        "checks": checks,
        "visual_review": {
            "observed": [
                "六个角色姿势，双手基本均在同一柄附近；无单独胸前空闲拳。",
                "没有黑色剑光、残影或粒子，角色与Skill特效分离。",
                "第1帧剑在左侧，后续剑转向右侧。",
            ],
            "issues": [
                "第2/3帧和第4/5帧动作过近，躯干旋转不足，容易读成持剑前伸而不是横向挥砍。",
                "第1到第2帧缺少清楚的横向转剑中间姿态，剑朝向跳变。",
                "原始第4帧（索引3）剑尖跨右侧格界，碎片进入第5格；未补画修复源图截断。",
                "剑长/角度和脸部/衣服细节仍漂移，手部细节不能视为已通过。",
                "六帧生成不代表动作连续性已经合格。",
            ],
        },
        "unchanged": ["Unity资源与默认六帧Idle", "Git提交与远端"],
        "approved_by_user": False,
        "automatic_paid_reroll": False,
    }
    (ROOT / "test_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"source_size": source.size, "validation": result["validation"],
                      "frame_checks": checks, "output": str(ROOT)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
