from pathlib import Path
import importlib.util
import json
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
PREVIOUS = ROOT.parent / "dnf-twohand-slash-sequence-v1"
SPEC = importlib.util.spec_from_file_location("previous_preview", PREVIOUS / "prepare_preview.py")
HELPERS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HELPERS)
CANVAS = (224, 192)
ROOT_X = 112
FOOT_Y = 176
GIF_DURATIONS = [300, 300, 90, 60, 60, 120, 600]
APNG_DURATIONS = [300, 300, 90, 65, 65, 120, 600]


def main():
    original = Image.open(ROOT / "左侧蓄力补帧.png").convert("RGB")
    alpha, removed = HELPERS.remove_border_white(original)
    alpha.save(ROOT / "左侧蓄力透明参考.png")
    bbox = alpha.getbbox()
    assert original.size == (2048, 2048)
    # The new 2048px canvas has the same character height fraction as the old
    # 832px cell: both normalize to 166px square before translation. No warping.
    scaled_size = (166, 166)
    resized = alpha.resize(scaled_size, Image.Resampling.NEAREST)
    scaled_bbox = resized.getbbox()
    waist = HELPERS.blue_waist_center(alpha, bbox)
    dx = ROOT_X - round(waist * scaled_size[0] / original.width)
    dy = FOOT_Y - scaled_bbox[3]
    placed_bbox = [scaled_bbox[0] + dx, scaled_bbox[1] + dy,
                   scaled_bbox[2] + dx, scaled_bbox[3] + dy]
    assert 0 <= placed_bbox[0] < placed_bbox[2] <= CANVAS[0]
    assert 0 <= placed_bbox[1] < placed_bbox[3] <= CANVAS[1]
    first = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    first.alpha_composite(resized, (dx, dy))
    assert HELPERS.foreground_count(first) == HELPERS.foreground_count(resized)
    frames = [first]
    for index in range(6):
        with Image.open(PREVIOUS / f"frame_{index:02d}.png") as previous:
            frame = previous.convert("RGBA")
            assert frame.size == CANVAS
            frames.append(frame.copy())
    for index, frame in enumerate(frames):
        assert frame.getbbox()[3] == FOOT_Y
        histogram = frame.getchannel("A").histogram()
        assert sum(histogram[1:255]) == 0
        frame.save(ROOT / f"frame_{index:02d}.png")

    strip = Image.new("RGBA", (CANVAS[0] * 7, CANVAS[1]), (0, 0, 0, 0))
    sheet = Image.new("RGBA", (CANVAS[0] * 4, CANVAS[1] * 2), (0, 0, 0, 0))
    preview_size = (CANVAS[0] * 3, CANVAS[1] * 3)
    displays = []
    for index, frame in enumerate(frames):
        strip.alpha_composite(frame, (CANVAS[0] * index, 0))
        sheet.alpha_composite(frame, ((index % 4) * CANVAS[0], (index // 4) * CANVAS[1]))
        display = HELPERS.checkerboard(CANVAS)
        display.alpha_composite(frame)
        displays.append(display.convert("RGB").resize(preview_size, Image.Resampling.NEAREST))
    strip.save(ROOT / "frames_strip.png")
    sheet.save(ROOT / "frames_sheet.png")
    palette_source = Image.new("RGB", (preview_size[0] * 4, preview_size[1] * 2))
    for index, display in enumerate(displays):
        palette_source.paste(display, ((index % 4) * preview_size[0], (index // 4) * preview_size[1]))
    palette = palette_source.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    indexed = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in displays]
    indexed[0].save(ROOT / "七帧挥砍预览.gif", save_all=True, append_images=indexed[1:],
                    duration=GIF_DURATIONS, loop=0, optimize=False, disposal=2)
    frames[0].save(ROOT / "七帧挥砍预览.apng.png", format="PNG", save_all=True,
                   append_images=frames[1:], duration=APNG_DURATIONS, loop=0, disposal=0, blend=0)

    tile = (336, 288)
    margin, gap, label_height = 20, 16, 25
    contact_size = (margin * 2 + tile[0] * 4 + gap * 3,
                    margin * 2 + (tile[1] + label_height) * 2 + gap)
    contact = Image.new("RGB", contact_size, (245, 246, 248))
    draw = ImageDraw.Draw(contact)
    font = ImageFont.load_default()
    for index, frame in enumerate(frames):
        ox = margin + (index % 4) * (tile[0] + gap)
        oy = margin + (index // 4) * (tile[1] + label_height + gap)
        suffix = "NEW WIND-UP" if index == 0 else f"PREVIOUS {index}"
        draw.text((ox + 8, oy + 6), f"{index + 1}  {suffix}  {GIF_DURATIONS[index]} ms", font=font, fill=(40, 45, 55))
        display = HELPERS.checkerboard(CANVAS)
        display.alpha_composite(frame)
        contact.paste(display.convert("RGB").resize(tile, Image.Resampling.NEAREST), (ox, oy + label_height))
    contact.save(ROOT / "七帧动作对照.png")
    # A larger standalone new frame makes the requested hand placement inspectable.
    standalone = HELPERS.checkerboard(CANVAS)
    standalone.alpha_composite(first)
    standalone.resize(preview_size, Image.Resampling.NEAREST).save(ROOT / "新增起手帧预览.png")

    with Image.open(ROOT / "七帧挥砍预览.gif") as gif:
        assert gif.n_frames == 7
        for index, duration in enumerate(GIF_DURATIONS):
            gif.seek(index)
            assert gif.info["duration"] == duration
    with Image.open(ROOT / "七帧挥砍预览.apng.png") as apng:
        assert apng.n_frames == 7
        for index, frame in enumerate(frames):
            apng.seek(index)
            assert apng.info["duration"] == APNG_DURATIONS[index]
            assert apng.convert("RGBA").tobytes() == frame.tobytes()
    for index in range(6):
        with Image.open(PREVIOUS / f"frame_{index:02d}.png") as previous:
            assert previous.convert("RGBA").tobytes() == frames[index + 1].tobytes()

    report = {
        "status": "REJECTED_INSUFFICIENT_LEFT_90_DEGREE_WINDUP",
        "latest_user_feedback": "原图的幅度很大的，是从左侧90持剑挥砍的。新增帧仍把双手挪向画面左边，未建立角色自身左侧约90度的大幅持剑起手和肩腰扭转；不得作为合格动作锚点。",
        "do_not_use_as_approved_animation_anchor": True,
        "date": "2026-12-22",
        "user_correction": "少了一帧，第一帧两只手持剑应该在身体左侧，原第一帧已经在身体前方。",
        "scope": "只补一张双手与剑柄收在身体左侧的起手帧，并接在原六帧之前；不是重新生成整套。",
        "references": [
            "../dnf-pose-guided-strike-v1/sequence_ref_1.jpg（实际位于.agents/tmp目录；用户原截图仅这张按右至左理解）",
            "../dnf-twohand-slash-sequence-v1/raw_cell_00.png（角色造型和像素风格，不沿用其错误起手手位）",
        ],
        "successful_new_generations": 1,
        "model": "用户未指定，服务默认；未返回具体模型名称。",
        "cost": "生成前已告知约5–10积分；未返回实际扣费。未自动付费重抽。",
        "new_source": "左侧蓄力补帧.png",
        "new_source_size": original.size,
        "source_mode": "RGB",
        "alpha": "边界连通近白去底，非原生透明；可能有封闭白底或近白边缘损失。",
        "new_frame_normalization": {
            "source_bbox": bbox,
            "background_pixels_removed": removed,
            "scaled_source_size": scaled_size,
            "uniform_scale": scaled_size[0] / original.width,
            "waist_x_estimate": waist,
            "translation": [dx, dy],
            "aligned_bbox": placed_bbox,
            "derived_canvas_crops_content": False,
            "foreground_pixels_before_and_after_placement": HELPERS.foreground_count(first),
        },
        "frame_mapping": ["新增左侧蓄力起手", "原第1帧", "原第2帧", "原第3帧", "原第4帧", "原第5帧", "原第6帧"],
        "output_order": "4列2行，上排左至右1..4，下排左至右5..7；右下格为空。",
        "canvas": CANVAS,
        "gif_durations_ms": GIF_DURATIONS,
        "apng_durations_ms": APNG_DURATIONS,
        "timing_source": "新增起手帧手工设300ms，原六帧时序保留；仅为预览，末帧重播不是无缝循环。",
        "validation": {
            "gif_frames": 7,
            "apng_frames": 7,
            "gif_and_apng_timing_verified": True,
            "apng_matches_individual_rgba_frames": True,
            "previous_six_frames_pixel_identical": True,
            "all_frames_binary_alpha": True,
            "all_feet_aligned_y_exclusive": FOOT_Y,
            "new_frame_no_additional_clipping": True,
            "sheet_size": sheet.size,
            "strip_size": strip.size,
        },
        "visual_review": {
            "targeted_change": "新帧双手及剑柄已移到躯干画面左侧，不再仅剑尖朝左、两手停胸前；两臂仍从身体前侧交叠汇到握柄。",
            "limitations": [
                "肩胸仍偏正面，向左后拧腰与远侧手臂遮挡不足，不能声称完整恢复用户参考的透视。",
                "新旧帧的头发、脸、服装和手部像素细节有漂移；新帧向原第一帧的过渡仍需用户验收。",
                "原六帧第2/3与第4/5姿势过近、转腰不足的问题未改。",
                "原第4帧剑尖跨格缺陷及原第5格仅隔离7像素污染的处理不变。",
            ],
        },
        "unchanged": ["原六帧文件及原始整图", "Unity与认可Idle", "Git提交与远端"],
        "approved_by_user": False,
    }
    # Use the exact reference path rather than implying a copy exists in art/.
    report["references"][0] = "D:/UnityWork/dnf_pixel/.agents/tmp/dnf-pose-guided-strike-v1/sequence_ref_1.jpg（用户原截图仅这张按右至左理解）"
    (ROOT / "test_result.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"new_frame_normalization": report["new_frame_normalization"],
                      "validation": report["validation"], "output": str(ROOT)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
