"""Read the approved C3 signal. Preserve the real layers before its body merge."""
import importlib.util
from PIL import Image
from poses import BASE, C, key_axis, neutral

IDLE = BASE / 'C3-idle-v01'
spec = importlib.util.spec_from_file_location('signal_c3',IDLE/'source/idle.py')
signal = importlib.util.module_from_spec(spec)
spec.loader.exec_module(signal)


def idle_frames():
    initial, joints, _ = neutral()
    group = {n:k for n,k,m in initial}
    labels = [name for name in signal.P if name not in ('spirit','fx')]
    result = []
    for i in range(signal.N):
        # Use only this private in-memory instance of the original renderer.
        # Capture exactly the images passed to its compositor, before occlusion.
        parts = []
        original = signal.merge
        def collect(*images):
            parts.extend(images)
            return original(*images)
        signal.merge = collect
        try:
            (body,spirit,fx), info = signal.render(i)
        finally:
            signal.merge = original
        assert len(parts) == len(labels)
        for name, pic in [('body',body),('spirit',spirit),('fx',fx)]:
            with Image.open(IDLE/'frames'/name/f'{i:02}.png') as ref:
                assert ref.convert('RGBA').tobytes()==pic.tobytes(),(name,i)
        layers = [(n,group[n],m) for n,m in zip(labels,parts)]
        layers += [('spirit',5,spirit),('fx',6,fx)]
        j = dict(joints,nearHand=info['grip'],farHand=info['left'],spirit=info['rabbit'])
        dx = info['grip'][0]-116
        dy = info['grip'][1]-157
        for k in ('nearShoulder','nearElbow','farShoulder','farElbow'):
            x,y = j[k]
            j[k] = x+dx,y+dy
        weight = signal.track('weight',i)
        a = info['tilt']
        for k in ('head','neck'):
            x,y = C.rot(j[k],j['neck'],a)
            j[k] = x+weight-round(a*.36),y+signal.track('breathe',i)
        j['pelvis'] = 128+round(weight*.5),153+(0 if i in (0,1,59) else signal.track('breathe',i-1))
        result.append(((layers,j,key_axis(j,1,signal.track('key',i))),0))
    return result
