"""Check state independence in renderer order and prepare native-size proof images."""
import hashlib
import itertools

from PIL import Image, ImageChops

from planes import DISTRICT, FILES, SIZE, changed, compose, require

SCENES = {
    'initial': [16], 'bridge': [15, 16], 'clock': [17], 'gate': [16, 19],
    'rescued': [16, 19, 20, 21], 'inn': [16, 18],
    'bridge-all-inn': [15, 16, 19, 20, 18, 21], 'clock-all-inn': [17, 19, 20, 18, 21],
}


def verify_states(images, report):
    initial = compose([images[0], images[16]])
    with Image.open(DISTRICT/'world.png') as approved:
        require(approved.convert('RGBA').tobytes() == initial.tobytes(), 'Initial RGBA changed')
    alpha = {n: im.getchannel('A') for n, im in images.items()}
    require(alpha[0].getextrema() == (255, 255), 'Holes in base image')
    overlays = sorted(set(images)-{0})
    for n in overlays:
        require(alpha[n].getextrema() == (0, 255), FILES[n])
    pairs = list(itertools.combinations(overlays, 2))
    overlaps = [(a, b) for a, b in pairs if ImageChops.darker(alpha[a], alpha[b]).getbbox()]
    require(overlaps == [(16, 17)], f'Unexpected overlap: {overlaps}')
    for pivot in ((1303, 206), (1303, 241)):
        require(alpha[16].getpixel(pivot) and alpha[17].getpixel(pivot), 'Clock registration')
    for n, key, count in ((19, 'gateLampCenters', 2), (20, 'streetLampCenters', 33)):
        centers = report[key]
        require(len(set(centers)) == count, key)
        for point in centers:
            before, after = initial.getpixel(point), images[n].getpixel(point)
            require(after[3] == 255 and after[1] > before[1], f'Missing lamp: {point}')
            if n == 20:
                require(before == (202, 65, 53, 255), f'Misplaced lamp: {point}')
    require(alpha[15].getbbox() == (175, 455, 213, 482), 'Bridge registration')
    # The reusable bridge patch must cover every splinter from the broken span.
    from planes import PACK
    with Image.open(PACK/'bridge/bridge-break.png') as broken:
        box = (175, 455, 175+broken.width, 455+broken.height)
        require(not ImageChops.subtract(broken.getchannel('A'), alpha[15].crop(box)).getbbox(),
                'Uncovered broken bridge pixels')

    # Check each changed pixel, not just counts: a layer must never introduce
    # new changes or erase an expected change when combined with other states.
    masks = {16: Image.new('L', SIZE)}
    for i in overlays:
        if i != 16:
            masks[i] = changed(initial, compose([images[0] if i == 17 else initial, images[i]]))
            require(masks[i].getbbox(), f'Invisible state {FILES[i]}')
    matrix = []
    for route, light, inn in itertools.product(([16], [15, 16], [17]), ([], [19], [19, 20]), ([], [18])):
        order = route + light + inn + ([21] if 20 in light else [])
        actual = compose([images[n] for n in [0]+order])
        diff = changed(initial, actual)
        predicted = masks[16]
        for n in order:
            predicted = ImageChops.lighter(predicted, masks[n])
        require(diff.tobytes() == predicted.tobytes(), f'Combined state mismatch: {order}')
        matrix.append(dict(order=order, changedPixels=diff.histogram()[255],
                           rgbaSha256=hashlib.sha256(actual.tobytes()).hexdigest()))
    report.update(initialDifferentPixels=0, checkedStatePairs=len(pairs), overlapPairs=overlaps,
                  combinations=matrix, exports={FILES[n]: dict(
                      bboxExclusive=ch.getbbox(), alpha=ch.getextrema(),
                      nonzero=SIZE[0]*SIZE[1]-ch.histogram()[0],
                      rgbaSha256=hashlib.sha256(images[n].tobytes()).hexdigest())
                      for n, ch in alpha.items()})


def previews(stage, images, report):
    folder = stage/'variants'
    folder.mkdir()
    report['previews'] = SCENES
    for name, indices in SCENES.items():
        im = compose([images[i] for i in [0]+indices])
        im.save(folder/f'{name}.png')
    # Each subject reads left to right, before / after. Use explicit crops,
    # never fractional scaling. The two alternative repairs are separate rows.
    gallery = [
        ((131, 411, 267, 497), 'bridge', 15), ((1330, 501, 1466, 587), 'rescued', 21),
        ((1236, 171, 1372, 305), 'clock', 17), ((1032, 452, 1168, 586), 'inn', 18),
        ((611, 714, 829, 786), 'gate', 19), ((554, 298, 704, 370), 'rescued', 20),
    ]
    layout = [((6, 6), (148, 6)), ((296, 6), (438, 6)),
              ((6, 98), (148, 98)), ((296, 98), (438, 98)),
              ((6, 238), (230, 238)), ((6, 316), (162, 316))]
    original = compose([images[0], images[16]])
    proof, edges = [Image.new('RGB', (580, 394), '#282438') for _ in range(2)]
    for (box, name, n), (xy, other) in zip(gallery, layout, strict=True):
        proof.paste(original.crop(box), xy)
        with Image.open(folder/f'{name}.png') as variant:
            proof.paste(variant.crop(box), other)
        pic = images[n].crop(box)
        for point, color in ((xy, '#171522'), (other, '#ecdfbd')):
            bg = Image.new('RGBA', pic.size, color)
            bg.alpha_composite(pic)
            edges.paste(bg, point)
    # The stopped clock is needed on the alpha proof as well.
    dial = images[16].crop((1274, 194, 1338, 260))
    for point, color in (((333, 319), '#171522'), ((405, 319), '#ecdfbd')):
        bg = Image.new('RGBA', dial.size, color)
        bg.alpha_composite(dial)
        edges.paste(bg, point)
    proof.save(stage/'proof-1x.png')
    for name, im in [('proof', proof), ('alpha', edges)]:
        im.resize((im.width*4, im.height*4), Image.Resampling.NEAREST).save(stage/f'{name}-4x.png')
