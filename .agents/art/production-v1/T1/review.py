"""Review media at logical scale. APNG keeps sub-10 ms holds; no GIF rounding."""
from itertools import accumulate
from math import ceil

from PIL import Image, ImageDraw, ImageSequence


def export_movie(path, frames, images, factor, loop):
    holds = [f['hold_ms'] * factor for f in frames]
    images[0].save(path, format='PNG', save_all=True, append_images=images[1:],
                   duration=holds, loop=0 if loop else 1, disposal=0, blend=0)
    # Pillow may merge identical stills. Check decoded pixels and the full exposure span.
    with Image.open(path) as movie:
        cursor, index = 0, 0
        if movie.info.get('loop') != (0 if loop else 1):
            raise ValueError(f'{path.name}: loop mismatch')
        for page in ImageSequence.Iterator(movie):
            end = cursor + page.info['duration']
            while index < len(images) and cursor < end:
                if images[index].tobytes() != page.convert('RGBA').tobytes():
                    raise ValueError(f'{path.name}: pixel mismatch {index}')
                cursor += holds[index]
                index += 1
            if cursor != end:
                raise ValueError(f'{path.name}: duration mismatch {index}')
        if index != len(images):
            raise ValueError(f'{path.name}: truncated')
    return cursor


def onion(path, frames, images, loop):
    w, h = images[0].size
    count = len(images)
    cols = min(5, count)
    sheet = Image.new('RGBA', ((w+4)*cols, (h+26)*ceil(count/cols)), '#111927')
    for i, (row, image) in enumerate(zip(frames, images)):
        panel = Image.new('RGBA', (w, h), '#273448')
        for j, tint in [(i-1, '#42ceea'), (i+1, '#ff955c')]:
            if loop or 0 <= j < count:
                mask = images[j % count].getchannel('A').point(lambda a: a * .6)
                panel.paste(tint, (0, 0, w, h), mask)
        panel.alpha_composite(image)
        d = ImageDraw.Draw(panel)
        for group, color in [('contacts', '#78ff98'), ('grips', '#fcda59'), ('hands', '#ef66e2')]:
            for x, y in row[group].values():
                x, y = round(x), round(y)
                if group == 'hands':
                    d.rectangle((x-1, y-1, x+1, y+1), fill=color)
                else:
                    d.ellipse((x-3, y-3, x+3, y+3), outline=color)
        x, y = i % cols*(w+4), i // cols*(h+26)
        label = f"{i:02}   {row['source_ms']} +{row['hold_ms']} ms"
        ImageDraw.Draw(sheet).text((x+6, y+4), label, '#ffce75' if row['event']=='hit' else '#e0e6ef')
        sheet.paste(panel, (x, y+22))
    sheet.convert('RGB').save(path)


def compare_h0(data):
    holds = data['original_preview_holds_ms']
    starts = [0] + list(accumulate(holds[:-1]))
    expected = [f['source_ms'] for f in data['frames']]
    return starts == expected and sum(holds) - data['original_tail_ms'] == sum(f['hold_ms'] for f in data['frames'])
