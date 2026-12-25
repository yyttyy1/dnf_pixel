"""Bundle the candidate as a single network-free file. No upstream writes."""
import base64
import csv
import hashlib
import json
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
TOWN = HERE.parent
HERO = ROOT / '.agents/art/swordsman/2026-12-25'
OUTFIT = HERO / 'outfit-motion-v01'
MOTION = HERO / 'motion-link-v01'
NAV = TOWN / 'nav-v02'
LAYERS = TOWN / 'layers-v02/exports'
DISTRICTS = TOWN / 'districts-v02'
SRC = HERE / 'src'
HASHES = {}
APPROVED = '87c6f6bdc1cfb89871cd8b73b74e921f880f3588d04b06414b85cf5380ea2123'


def read(path):
    buf = path.read_bytes()
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(buf).hexdigest()
    return buf


def text(path):
    return read(path).decode('utf-8-sig')


def encode(path):
    return 'data:image/png;base64,' + base64.b64encode(read(path)).decode('ascii')


def town_data():
    nav = json.loads(text(NAV/'nav.json'))
    sites = json.loads(text(DISTRICTS/'sites.json'))
    rows = ROOT/'Config/WorldInteractable.csv'
    csv_rows = [r for r in csv.DictReader(text(rows).splitlines()) if r['Area'] == nav['area']]
    assert hashlib.sha256(rows.read_bytes()).hexdigest() == nav['configSha256']
    assert [p['id'] for p in nav['interactables']] == [r['Id'] for r in csv_rows] and len(csv_rows) == 9
    for p, r in zip(nav['interactables'], csv_rows):
        assert [p[k] for k in ('label', 'type', 'prompt', 'outcomeValue')] == [r[k] for k in ('Name', 'Kind', 'Prompt', 'OutcomeValue')]
        p.update(description=r['Description'], confirm=r['ConfirmText'])
        if p['type'] == 'repair':
            assert (r['RequirementValue'],r['RequirementAmount']) == ('bell_cord','1')
    routes = csv.DictReader(text(ROOT/'Config/WorldRoute.csv').splitlines())
    routes = {r['RequiredChoice']:r['Name'] for r in routes if r['RequiredChoice']}
    assert set(routes) == {'bridge','clock'}
    assert (sites['width'],sites['height']) == (nav['width'],nav['height']) == (1536,864)
    assert nav['maskSampling'] == 'floor' and nav['movement']['axisOrder'] == ['x','y']
    assert hashlib.sha256(read(DISTRICTS/'world.png')).hexdigest() == nav['worldSha256'] == APPROVED
    reference = Image.open(DISTRICTS/'world.png').convert('RGBA')
    layers = {}
    for name in ('base','bridge_open','clock_stopped','clock_ringing','lamp_gate_on','lamps_all_on','inn_open','lamplighter_rescued'):
        path = LAYERS / f'town_{name}.png'
        with Image.open(path) as im:
            assert im.size == reference.size and im.mode == 'RGBA',name
        layers[name] = encode(path)
    initial = Image.alpha_composite(Image.open(LAYERS/'town_base.png'),Image.open(LAYERS/'town_clock_stopped.png'))
    assert initial.tobytes() == reference.tobytes(), 'Initial map mismatch'
    masks = {}
    for state,path in nav['masks'].items():
        with Image.open(NAV/path) as im:
            assert im.size == reference.size and im.mode == 'L' and im.getpixel((nav['spawn']['x'],nav['spawn']['y'])) == nav['passValue']
        masks[state] = encode(NAV/path)
    return dict(nav=nav, sites=sites, layers=layers, masks=masks, routes=routes)


def actor_data():
    spec = json.loads(text(OUTFIT/'manifest.json'))
    assert spec['cell'] == [256,192] and spec['ground'] == [128,179.5]
    assert spec['columns'] == 8 and spec['pageSize'] == 64
    assert set(spec['slots']) == {f.stem for f in (MOTION/'frames').glob('*.png')}
    pages = []
    for index,files in enumerate(spec['pages']):
        assert set(files) == {'base','sleeve','sword','both'}
        pages.append({name:encode(OUTFIT/file) for name,file in files.items()})
        with Image.open(OUTFIT/files['base']) as base:
            for key,slot in spec['slots'].items():
                if slot//64 != index:
                    continue
                x,y = slot%8*256,slot%64//8*192
                with Image.open(MOTION/f'frames/{key}.png') as frame:
                    assert base.crop((x,y,x+256,y+192)).tobytes() == frame.convert('RGBA').tobytes(),key
    return dict(slots=spec['slots'], pages=pages)


if __name__ == '__main__':
    bundle = {**town_data(), **actor_data()}
    html = text(SRC/'view.html')
    parts = {'MOTION': text(MOTION/'motion.js'), 'LENS':text(TOWN/'camera-v02/src/lens.js'),
             'GAME':text(SRC/'game.js'), 'BUNDLE':json.dumps(bundle, ensure_ascii=False, separators=(',',':'))}
    for marker, part in parts.items():
        assert '</script' not in part.lower()
        html = html.replace(f'/* {marker} */',part)
    (HERE/'index.html').write_bytes(html.encode('utf8'))
    read(HERE/'index.html')
    (HERE/'inputs.json').write_text(json.dumps(HASHES, indent=2)+'\n',encoding='utf8')
    print('Frames:',len(bundle['slots']),'outfit pages:',len(bundle['pages']),'bytes:',(HERE/'index.html').stat().st_size)
