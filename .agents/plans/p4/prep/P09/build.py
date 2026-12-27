"""Build the P09 combat layers and two offline manifests. Python 3.12+, Pillow, Node."""
from hashlib import sha256
import json
from source import (ANCHORS, GROUP, HERE, J53, TIMING, SIZE, actor, alpha, blank,
                    idle_point, poses, stack)
import light
import skin
from steel import blade, REF


NAMES = dict(idle='待机', walk='走', run='跑', jump='跳跃', hurt='受击', A='追斩', S='破势', D='回风守')


def build():
    frames, images, masks, protected = [], {}, {}, {}

    def store(im, path, mask=None):
        # Equal pixels share one file. Keep separate domains for costumes,
        # equipment and light; J55 resolves a layer by full relative path.
        assert im.size == SIZE and im.mode == 'RGBA'
        if not im.getbbox():
            path = 'parts/none.png'
            im = blank()
        key = path.split('/')[0], sha256(im.tobytes()).digest(), tuple(mask or [])
        if key not in images:
            target = HERE/path
            target.parent.mkdir(exist_ok=True, parents=True)
            im.save(target)
            images[key] = path
        path = images[key]
        if mask is not None:
            masks['P09/'+path] = mask
        return path

    none = store(blank(), 'parts/none.png')
    for clip, ms, hold, pt, motion in poses():
        key = f'swordsman/hero/{clip}/{ms}'
        ref = ANCHORS[key]
        code = f'{clip}-{ms}'
        base, sleeves, hand, expr = actor(clip, ms, motion)
        if clip in TIMING:
            protected[code] = alpha(stack(base, hand, *(v for s in sleeves.values() for v in s.values())))
        def dress(label, im):
            return store(im, f'parts/{code}/{label}.png', skin.spans(im, expr, ms, label))

        body, hands = dress('body', base), dress('hands', hand)
        looks = {k: {z: dress(k+'-'+z, pane) for z, pane in layers.items()}
                 for k, layers in sleeves.items()}
        weapons = {}
        for visual in REF.PROFILES:
            image, tip, tail = blade(visual, clip, ms, ref)
            weapons[visual] = dict(image=store(image, f'parts/{code}/{visual}.png'), guard=ref['guard'],
                                   tip=tip, pommel=tail, fx=dict(back=none, front=none))
        weapons['none'] = dict(image=none, guard=None, tip=None, pommel=None, fx=dict(back=none, front=none))
        point = idle_point if clip == 'idle' else list
        for field, name in [('gripMain','Grip_Main'), ('guard','Guard'), ('tip','Tip'), ('pommel','Pommel')]:
            assert ref[field] == point(pt[name]), (key, field, ref[field], pt[name])
        if ref['gripOff']:
            assert ref['gripOff'] == pt['Grip_Off']
        feet = {k: point(pt[k]) for k in ('heel.R','ball.R','heel.L','ball.L') if pt.get(k)}
        source = f'H{GROUP[clip]}/{ms}' if clip in GROUP else f'{clip[0]}{sum(f["clip"] == clip for f in frames):02}'
        stop = TIMING[clip]['stop'] if clip in TIMING and TIMING[clip]['event'] == ms else 0
        frames.append(dict(id=code, key=key, clip=clip, source=source, name=f'{NAMES[clip]} · {ms} ms',
                           ms=ms, holdMs=hold, durationMs=hold, hitstopMs=stop, weaponBehind=False,
                           foot=ref['foot'], gripMain=ref['gripMain'], gripOff=ref['gripOff'], feet=feet,
                           body=body, sleeves=looks, hands=hands, weapons=weapons))
    assert [f['key'] for f in frames] == list(ANCHORS)
    light.attach(frames, protected, store)
    data = dict(J53, frames=frames, ground=[128, 180], skin='palette.json')
    text = json.dumps(data, ensure_ascii=False, indent=2)
    (HERE/'index.json').write_text(text+'\n', encoding='utf8', newline='\n')
    (HERE/'index.js').write_text('window.P09 = '+text+';\n', encoding='utf8', newline='\n')
    skin.export(HERE, masks)
    print(len(frames), 'poses,', len(images), 'unique PNGs,', len(masks), 'skin masks')


if __name__ == '__main__':
    build()
