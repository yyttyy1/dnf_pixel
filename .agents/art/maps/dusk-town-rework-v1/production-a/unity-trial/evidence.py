"""Collect only validated camera renders, data and non-personal gate markers."""
import csv
from functools import reduce
import json
import shutil
from PIL import Image, ImageChops, ImageDraw
from run import OUT, TMP, PROJECT, ROOT, ASSEMBLY, ART, HUD, PATCH, SCENE, sha, write


def rows(path):
    with path.open(encoding='utf8') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def linear_composite(active):
    # ProjectSettings.m_ActiveColorSpace=1. Blend RGB in linear light, not in sRGB bytes.
    linear = [c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in (v/255 for v in range(256))]
    def encode(v):
        return round(255*(12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055))
    out = active[0].convert('RGB')
    data = out.load()
    for layer in active[1:]:
        fg = layer.load()
        left,top,right,bottom = layer.getbbox()
        for y in range(top,bottom):
            for x in range(left,right):
                rgba = fg[x,y]
                if not rgba[3]: continue
                a = rgba[3]/255
                data[x,y] = tuple(encode(linear[b]*(1-a)+linear[f]*a) for b,f in zip(data[x,y],rgba))
    return out


def snapshot(label, smoke):
    def folder(suffix):
        return TMP / (label + '-' + suffix)
    play = folder('play')
    checks = {'play': 'TOWN_TRIAL_PLAY_PASS frame=180', 'build': 'Dusk town ready:',
              'm3': 'PASS M3 build smoke:', '640': 'TOWN_TRIAL_PASS', '1280': 'TOWN_TRIAL_PASS',
              'smoke': 'M3_PLAY_MODE_PASS'}
    logs = {}
    for variant, marker in checks.items():
        run = smoke if variant == 'smoke' else folder(variant)
        path = run / 'unity.log'
        text = path.read_text(encoding='utf8', errors='replace')
        assert marker in text and 'Exception:' not in text and 'error CS' not in text, run
        keep = ('M3_PLAY_MODE_', 'TOWN_TRIAL', 'PASS M3 build smoke:', 'Dusk town ready:',
                'Build Finished, Result:', 'Assertion failed on expression:')
        logs[variant] = dict(localFolder=run.name, sha256=sha(path), markers=[line for line in text.splitlines() if line.startswith(keep)])
    fingerprint = json.loads((TMP / 'fingerprint.json').read_text(encoding='utf8'))
    assert fingerprint['manifest'] == sha(ASSEMBLY / 'runtime-manifest.json')
    assert fingerprint['hudPatch'] == sha(PATCH) and fingerprint['hudSource'] == sha(ROOT / HUD)
    assert fingerprint['scene'] == sha(ROOT / SCENE) == sha(PROJECT / SCENE)
    assert fingerprint['hudWithObserver'] == sha(PROJECT / HUD)
    for script in OUT.glob('*.cs.in'):
        dest = PROJECT / 'Assets' / ('Editor' if 'Editor' in script.name else '') / script.stem
        assert sha(dest) == sha(script)
    for item in fingerprint['files']:
        path = ART / item['name']
        meta = ART / (item['name'] + '.meta')
        assert item['old'] == sha(ROOT / path) and item['new'] == sha(PROJECT / path) == sha(ASSEMBLY / 'exports' / path.name)
        assert item['meta'] == sha(ROOT / meta) == sha(PROJECT / meta)
    imports = rows(play / 'imports.tsv')
    assert len(imports) == len(fingerprint['files']) == 8
    for imp, item in zip(imports, fingerprint['files']):
        assert imp['guid'] == item['guid'] and imp['file'] + '.png' == item['name']
        assert imp['format'] == ('RGB24' if imp['file'] == 'town_base' else 'RGBA32')
    walk = rows(play / 'walk.tsv')
    assert len(walk) == 29
    by_id = {r['id']:r for r in walk}
    assert sha(folder('640')/'hud.tsv') == sha(folder('1280')/'hud.tsv')
    for width in ['640','1280']:
        observed = rows(folder(width)/'walk.tsv')
        hud = rows(folder(width)/'hud.tsv')
        assert len(hud) == len(observed) == len(walk)
        for current, original, panel in zip(observed,walk,hud):
            assert all(current[k] == original[k] for k in original if k != 'frame')
            assert original['id'] == panel['id'] and original['prompt'] == panel['text']
            if original['near'] == '-':
                assert not panel['x'] and not panel['textX']
                continue
            expect_y = 444 if original['id'] in ('gate52', 'gate36') else 616
            measured = [int(panel[k]) for k in ['x','y','width','height','textX','textY']]
            assert measured == [386,expect_y,508,46,402,expect_y+8],panel
    layers = [Image.open(ASSEMBLY/'exports'/item['name']).convert('RGBA') for item in fingerprint['files']]
    assert 'm_ActiveColorSpace: 1' in (PROJECT/'ProjectSettings/ProjectSettings.asset').read_text(encoding='utf8')
    composites = {}
    photos = {}
    selected = {}
    for src in [play, folder('640'), folder('1280')]:
        for png in sorted(src.glob('*.png')):
            key, width = png.stem.rsplit('-',1)
            row = by_id[key]
            scale = int(width)//640
            if row['mask'] not in composites:
                active = [im for im,bit in zip(layers,row['mask']) if bit=='1']
                composites[row['mask']] = linear_composite(active)
            source = composites[row['mask']]
            shot = Image.open(png).convert('RGB')
            assert shot.size == (640*scale,360*scale)
            if scale == 2:
                source = source.resize(shot.size,Image.Resampling.NEAREST)
            delta = ImageChops.difference(source,shot)
            x,y = int(row['worldX']),int(row['mapY'])
            hero = ((x-29)*scale,(y-57)*scale,(x+29)*scale-1,y*scale-1)
            ImageDraw.Draw(delta).rectangle(hero,fill='black')
            max_rgb = reduce(ImageChops.lighter,delta.split())
            hist = max_rgb.histogram()
            peak = max_rgb.getextrema()[1]
            sample = shot.getpixel((68*scale,236*scale))
            assert sample == (111,114,86) and peak <= 2, (png,peak,sum(hist[3:]),sample,delta.getbbox())
            filename = ('editor/' if src == play else 'player/') + png.name
            photos[filename] = dict(sha256=sha(png), shore=sample, maxOutsideHero=peak, pixelsNonidentical=sum(hist[1:]))
            if src == play or key.startswith('gate'):
                selected[filename]=png
    assert len(photos) == 40 and len(selected) == 24
    for name, source in selected.items():
        dest = OUT / name
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(source,dest)
    for path in [TMP/'fingerprint.json',TMP/'rules.json',play/'imports.tsv',play/'walk.tsv',folder('1280')/'hud.tsv',folder('m3')/'smoke.txt']:
        shutil.copyfile(path,OUT/path.name)
    tools = {p.name:sha(p) for p in OUT.iterdir() if p.suffix in ('.in','.py')}
    write(OUT/'evidence.json',dict(logs=logs,tools=tools,images=photos,retained=list(selected)))
    print('PASS',len(photos),'photos, peak error',max(r['maxOutsideHero'] for r in photos.values()),'in all channels')


if __name__ == '__main__':
    latest = max(TMP.glob('verify-*-play'))
    snapshot(latest.name[:-5],max(TMP.glob('smoke-*')))
