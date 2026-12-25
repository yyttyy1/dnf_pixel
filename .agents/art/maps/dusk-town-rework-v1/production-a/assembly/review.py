"""Audit the assembled production A pixels, not the footprint of whole 8 px cells."""
from itertools import combinations, product
import hashlib
import json
from xml.etree import ElementTree as ET

from PIL import Image, ImageChops, ImageDraw, ImageFont

from assemble import HERE, PACK, MAP, SIZE, LAYERS, STATES, atlas, read_csv, render, require, sc, sha


def blank():
    return Image.new('L', SIZE)


def rect(box):
    m = blank()
    m.paste(255, box)
    return m


def union(*masks):
    result = blank()
    for mask in masks:
        result = ImageChops.lighter(result, mask)
    return result


def count(mask):
    return mask.width * mask.height - mask.histogram()[0]


def overlap(a, b):
    return count(ImageChops.darker(a, b))


def xy(point):
    return point[0], 360 - point[1]


def controls(root):
    groups = {g.get('name'): {o.get('name'): o for o in g.findall('object')}
              for g in root.findall('objectgroup')}
    args = sc.check_layout(groups)
    hud = {k: sc.box(o) for k, o in groups['hud_safe'].items()}
    spawn, _, points, _ = args
    routes = {}
    for repaired in (False, True):
        reached, nearest = sc.flood(*args, repaired)
        walk = blank()
        ImageDraw.Draw(walk).point([xy(p) for p in reached], 255)
        routes[repaired] = walk, {k: xy(nearest[k]) for k in points}
    return xy(spawn), {k: xy(p) for k, p in points.items()}, hud, routes


def inspect_masks(layers, hud, routes):
    # Hard surfaces are walls and uprights. The bridge floor, including its
    # flush iron/copper strips, is ground. Only the western posts stand up.
    bridge = rect((25, 226, 119, 267))
    poles = union(rect((26, 227, 56, 240)), rect((26, 257, 56, 266)))
    deck = ImageChops.subtract(bridge, poles)
    buildings = union(*(layers[i] for i in (7, 8, 9)))
    structures = ImageChops.subtract(buildings, deck)
    static = union(structures, *(layers[i] for i in (10, 11, 13, 14)))
    lights = union(layers[19], layers[20])
    solid_lights = lights.point(lambda a: 255 if a == 255 else 0)
    critical = union(structures, *(layers[i] for i in (10, 11, 13, 16, 17, 18, 19, 20, 21)))
    hard = union(static, solid_lights, *(layers[i] for i in (16, 17, 18, 21)))
    masks = dict(structures=structures, streetFurniture=union(layers[10],layers[11]),
                 lampBodies=layers[13], canopy=layers[14], lowPlants=layers[12],
                 lightAndHalo=lights)
    covered = {name: overlap(critical, rect(box)) for name, box in hud.items()}
    require(not any(covered.values()), f'Critical art under HUD: {covered}')
    plaza = layers[3]
    plaza_count = count(plaza)
    require(plaza.getpixel((256, 212)) and plaza_count > 9000, 'Check ring plaza placement')
    # Pixel boxes follow Pillow's exclusive right and bottom convention.
    paths = dict(mainStreet=(124,183,457,271), gate=(286,271,351,327),
                 clockEast=(586,157,613,233), belowInn=(457,232,523,240))
    checks = {}
    for repaired, (walk, feet) in routes.items():
        state = 'bridge' if repaired else 'broken'
        require(not overlap(hard,walk), f'{state}: hard silhouettes under foot')
        require(not any(hard.getpixel(p) for p in feet.values()), 'Station blocked')
        require(not any(rect(b).getpixel(p) for p in feet.values() for b in hud.values()),
                'Nearest interaction under HUD')
        for name, box in paths.items():
            require(walk.crop(box).getextrema() == (255,255), f'Path blocked: {name}')
        bridge_strip = (28,240,118,257)
        full_span = union(buildings, layers[15]) if repaired else buildings
        if repaired:
            require(full_span.crop(bridge_strip).getextrema() == (255,255) and
                    walk.crop(bridge_strip).getextrema() == (255,255), 'Incomplete bridge')
        else:
            gap = (60,240,88,257)
            require(not count(buildings.crop(gap)) and not count(walk.crop(gap)) and
                    layers[5].crop(gap).getextrema() == (255,255), 'Pier or hole in water gap')
        masks['bridgeFloor'] = ImageChops.darker(full_span,deck)
        checks[state] = dict(reachable=count(walk), nearest=feet, hardHits=overlap(hard,walk),
                             overlaps={key: overlap(mask,walk) for key,mask in masks.items()},
                             bridgeBandReachable=count(walk.crop(bridge_strip)),
                             plazaReachable=overlap(plaza,walk))
    return dict(routes=checks, paths=paths, criticalArtUnderHud=covered, plazaPixels=plaza_count,
                plazaBox=plaza.getbbox(), plazaUnderStructures=overlap(plaza,structures))


def state_audit(base, states):
    alpha = {k: image.getchannel('A') for k,image in states.items()}
    fixtures = {16: [(583,68),(583,103)], 17: [(583,68),(583,103)],
                19: [(271,295),(365,295)],
                20: [(82,112),(177,117),(200,154),(458,144),(478,206),(606,124)],
                21: [(548,243),(555,248),(568,248)]}
    for layer, points in fixtures.items():
        require(all(alpha[layer].getpixel(p) == 255 for p in points), f'Attachment: {layer}')
    require(alpha[18].getbbox() == (487,141,556,229), 'Review open inn mask')
    require(all(im.getextrema() == (0,255) for im in alpha.values()), 'State transparency')
    pairs = {f'{a}+{b}': overlap(alpha[a],alpha[b]) for a,b in combinations(states,2)}
    require([pair for pair,n in pairs.items() if n] == ['16+17'], 'Unexpected overlapping layers')
    rendered = {}
    for route, light, inn in product(('initial','bridge','clock'), ('off','gate','street'), (False,True)):
        order = [15,16] if route == 'bridge' else [17] if route == 'clock' else [16]
        if light != 'off': order.append(19)
        if light == 'street': order.append(20)
        if inn: order.append(18)
        if light == 'street': order.append(21)
        result = base.copy()
        for i in order:
            result.alpha_composite(states[i])
        key = f'{route}-{light}-{"open" if inn else "closed"}'
        rendered[key] = dict(order=order, sha256=hashlib.sha256(result.tobytes()).hexdigest())
    require(len({v['sha256'] for v in rendered.values()}) == 18, 'Identical combinations')
    return dict(attachments=fixtures, overlaps=pairs, combinations=rendered)


def hero_check(spawn, anchors, routes, hud):
    # Preview the exact first idle sprite referenced by the project prefab.
    src = sc.REPO/'Assets/Art/Characters/Swordsman'
    idle = src/'IdleV2/hero_idle_0.png'
    meta = idle.with_suffix('.png.meta').read_text(encoding='utf-8-sig')
    prefab = (src/'Hero.prefab').read_text(encoding='utf-8-sig')
    require('spritePixelsToUnits: 32' in meta and 'spritePivot: {x: 0.5, y: 0}' in meta and
            meta.split('guid: ',1)[1].splitlines()[0] in prefab, 'Recheck hero preview')
    with Image.open(idle) as image:
        sprite = image.convert('RGBA').resize(tuple(round(n*.44) for n in image.size), Image.Resampling.NEAREST)
    prompt = rect(hud['interaction_prompt_safe'])
    gate = anchors['gate']
    foot_hits, art_hits = [], []
    for x in range(gate[0]-39,gate[0]+40):
        for y in range(gate[1]-39,gate[1]+40):
            if not routes[False][0].getpixel((x,y)) or (x-gate[0])**2+(y-gate[1])**2 >= 1600:
                continue
            if prompt.getpixel((x,y)): foot_hits.append((x,y))
            if overlap(prompt.crop((x-sprite.width//2,y-sprite.height,x+sprite.width//2,y)),sprite.getchannel('A')):
                art_hits.append((x,y))
    require(routes[False][0].getpixel(spawn) and (320,324) in art_hits, 'Review deep gate HUD')
    return sprite, dict(idleSha256=sha(idle), size=sprite.size, visibleBounds=sprite.getbbox(),
                        gatePromptUnderFoot=len(foot_hits), gatePromptOverSprite=len(art_hits),
                        firstPromptOverSprite=min(y for x,y in art_hits))


def label(image, at, text, size=19, color='#fff4cd', anchor='mm'):
    font = ImageFont.truetype('msyhbd.ttc', size)
    ImageDraw.Draw(image).text(at,text,fill=color,font=font,anchor=anchor,
                               stroke_width=2,stroke_fill='#152439')


def guide(scene, spawn, anchors, routes, hud):
    image = scene.copy()
    walk, nearest = routes[False]
    image.alpha_composite(Image.composite(Image.new('RGBA',SIZE,(51,220,187,59)),
                                          Image.new('RGBA',SIZE,(19,24,42,89)),walk))
    delta = ImageChops.subtract(routes[True][0],walk)
    image.paste('#efa447',(0,0,*SIZE),delta.point(lambda v: 100 if v else 0))
    hud_image = Image.new('RGBA',SIZE)
    for box in hud.values():
        hud_image.paste((17,29,53,220),box)
    image.alpha_composite(hud_image)
    image = image.convert('RGB').resize((1280,720),Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(image)
    labels = {row['Id']:row['Name'] for row in sc.read_table('WorldInteractable')}
    for key, (x,y) in anchors.items():
        a,b = nearest[key]
        x,y,a,b = 2*x,2*y,2*a,2*b
        for angle in range(0,360,12):
            draw.arc((x-80,y-80,x+80,y+80),angle,angle+6,fill='#fff3bb',width=2)
        draw.line((x,y,a,b),'#fff6d2',width=2)
        draw.ellipse((x-10,y-10,x+10,y+10),outline='#142232',width=5)
        draw.ellipse((x-9,y-9,x+9,y+9),outline='#fff5b8',width=3)
        draw.rectangle((a-4,b-4,a+4,b+4),fill='#54ffd8',outline='#173138')
        label(image,(x,y+24),labels[key])
    x,y=spawn
    draw.polygon([(2*x,2*y-8),(2*x+8,2*y),(2*x,2*y+8),(2*x-8,2*y)],'#ffce68','#182738')
    label(image,(2*x,2*y-24),'回城')
    label(image,(24,34),'铃庭环街   /   脚底与锚点',24,anchor='lm')
    label(image,(1256,34),'原图 640 × 360    ·    上下栏与交互提示按界面实际矩形标示',18,'#bfd8f2','rm')
    label(image,(640,639),'交互提示区  ·  深入门内会遮脚',18,'#cddefe')
    label(image,(640,696),'青色可达     /     橙色修桥后可达     /     浅黄圈为触发范围     /     青方块为最近脚点',19)
    image.save(HERE/'layout-guide.png')


def draw_stations(scene, repaired, sprite, spawn, anchors, routes, hud):
    initial, after = routes[False][1], routes[True][1]
    cards = [ ('回城',spawn),('道场',initial['dojo']),('公告栏',initial['notice_board']),
              ('工坊',initial['workshop']),('仓库',initial['storage']),('旅馆',initial['inn']),
              ('断桥',initial['bridge']),('修桥',after['bridge']),('钟楼',initial['clock']),
              ('裂墙',initial['cracked_wall']),('山门',initial['gate']),('深入门内',(320,324)) ]
    board = Image.new('RGB',(1280,36+3*278),'#142538')
    label(board,(22,18),'站位复核   /   静态模拟，非实机截图',18,anchor='lm')
    label(board,(1256,18),'角色按 0.44 倍取整缩放，暗带为 HUD 范围',17,'#bad4f0','rm')
    for i, (name,foot) in enumerate(cards):
        x,y=foot
        canvas = (repaired if name == '修桥' else scene).copy()
        canvas.alpha_composite(sprite,(x-sprite.width//2,y-sprite.height))
        overlay = Image.new('RGBA',SIZE)
        for box in hud.values():
            overlay.paste((22,31,50,225),box)
        canvas.alpha_composite(overlay)
        left,top = min(484,max(0,x-78)), min(240,max(0,y-90))
        view = canvas.crop((left,top,left+156,top+120))
        a,b = 4 + i%4*320, 38 + i//4*278
        board.paste(view.resize((312,240), Image.Resampling.NEAREST),(a,b))
        label(board,(a+156,b+256),f'{name}    ({x}, {y})',18)
    board.save(HERE/'stations.png')


def runtime_manifest(report, digest):
    target = 'Assets/Art/World/DuskTown'
    files = []
    for i,order in [(0,-200),(15,-190),(16,-185),(17,-184),(19,-180),(20,-179),(18,-178),(21,-177)]:
        name = STATES[LAYERS[i]] if i else 'town_base.png'
        src = 'exports/'+name
        info = report['exports'][name]
        require(all((sc.REPO/target/(name+s)).is_file() for s in ('','.meta')), f'Check target {name}')
        files.append(dict(source=src,name=name,layer=i or '00-14',sortingOrder=order,
                          fileSha256=report['artifacts'][src],rgbaSha256=info['rgbaSha256'],
                          nonzero=info['nonzero']))
    manifest = dict(contract='M3 DuskTown A',status='review-only',target=target,preserveMeta=True,
                    size=SIZE,format='RGBA',provenanceSha256=digest,files=files)
    (HERE/'runtime-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')


def review():
    report = json.loads((HERE/'provenance.json').read_bytes())
    require(report['inputsComplete'], 'Require a full assembly')
    for path, digest in report['artifacts'].items():
        require(sha(HERE/path) == digest, f'Stale assembly: {path}')
    for path, digest in report['sources'].items():
        require(sha(PACK.parent/path) == digest, f'Changed upstream: {path}; rerun --strict')
    root = ET.parse(HERE/'tiled'/MAP).getroot()
    tiles = [t for ts in root.findall('tileset') for t in atlas(HERE/'tiled'/ts.get('source'))]
    layers = [render(read_csv(n),tiles).getchannel('A') for n in root.findall('layer')]
    spawn,anchors,hud,routes = controls(root)
    audit = inspect_masks(layers,hud,routes)
    with Image.open(HERE/'exports'/'town_base.png') as base:
        states = {i: Image.open(HERE/'exports'/STATES[LAYERS[i]]).copy() for i in range(15,22)}
        audit['states'] = state_audit(base,states)
        scene = Image.alpha_composite(base,states[16])
        repaired = Image.alpha_composite(scene,states[15])
    sprite,visual = hero_check(spawn,anchors,routes,hud)
    audit.update(hud=hud, sprite=visual, spawn=spawn, anchors=anchors,
                 provenanceSha256=sha(HERE/'provenance.json'))
    guide(scene,spawn,anchors,routes,hud)
    draw_stations(scene,repaired,sprite,spawn,anchors,routes,hud)
    runtime_manifest(report,audit['provenanceSha256'])
    (HERE/'review.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf-8')
    print('9/9 anchors twice; no hard hits or critical HUD overlaps; 18 distinct state composites.')
    print('South gate prompt over idle sprite at',visual['gatePromptOverSprite'],'positions.')


if __name__ == '__main__':
    review()
