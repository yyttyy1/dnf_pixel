"""Read-only verification. Use --sources to compare the two optional local M4 fixtures."""
import hashlib, json, math, re, struct, sys, wave
from pathlib import Path

base = Path(__file__).resolve().parent
tmp = base.parents[2] / 'tmp'
def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

assert __debug__, 'Do not disable assertions'
b = load(base/'bank.json')
page = (base/'index.html').read_text(encoding='utf-8')
assert json.loads(re.search(r'<script id="bank" type="application/json">(.*?)</script>', page).group(1)) == b
assert 'new Audio(c.file)' in page and not re.search(r'(?:src|href)="https?:', page)
seen = set()
clips = {x['id']: x for x in b['cues']}
assert len(clips) == len(b['cues']) == 44 and len(b['examples']) == 4
for group, entries in (('wav',b['cues']), ('mix',b['examples'])):
    assert {x.name for x in (base/group).glob('*.wav')} == {x['id']+'.wav' for x in entries}
    for c in entries:
        assert c['file'] == group+'/'+c['id']+'.wav'
        path = base/c['file']
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == c['sha256'] and digest not in seen, path
        seen.add(digest)
        with wave.open(str(path),'rb') as f:
            assert (f.getframerate(), f.getsampwidth(), f.getnchannels(), f.getcomptype()) == (48000,2,1,'NONE')
            n = f.getnframes()
            pcm = struct.unpack('<%dh' % n, f.readframes(n))
        assert abs(n/48-c['ms']) <= .5 and pcm[0] == pcm[-1] == 0, path
        assert (55 <= c['ms'] <= 720) if group=='wav' else (1500 <= c['ms'] <= 6000)
        peak = 20*math.log10(max(map(abs,pcm))/32767)
        rms = 10*math.log10(sum(x*x for x in pcm)/n/32767**2)
        assert -22 < peak < (-9 if group=='wav' else -5) and -40 < rms < -14, (path,peak,rms)
        assert abs(peak-c['peakDb'])<.015 and abs(rms-c['rmsDb'])<.015, path
        if group=='mix':
            for v in c['voices']:
                assert v['priority']==clips[v['k']]['priority'] and 0<=v['start']<v['end']<=n
                for is_a,limit in ((True,2),(False,4)):
                    assert sum(t['start']<=v['start']<t['end'] and (t['priority']=='A')==is_a for t in c['voices'])<=limit

assert len(b['join'])==24 and len(b['detail']['Warning'])==18
for mapping in (b['join'],b['trial'],*b['detail'].values()):
    assert set(mapping.values())<=clips.keys()
assert all(clips[x]['priority']=='A' for x in b['detail']['Warning'].values())
assert {k for k,v in b['join'].items() if clips[v]['priority']=='A'}=={'Warning','TrialPulseWarning','TrialOpen'}
crowd = next(x for x in b['examples'] if x['id']=='Crowd')
assert crowd['advantageDb']>6 and {d['k'] for d in crowd['dropped']}=={'WarningRing','Swing'}
print('PASS 44 single cues, 4 mixes, hashes, PCM limits, HTML payload, 24 routes, 18 warnings, 2+4 voices')
if '--sources' in sys.argv:
    cs = (tmp/'m4-play-audio-join/Candidate/Program.cs').read_text(encoding='utf-8-sig')
    kinds = re.findall(r'\w+',re.search(r'enum SfxKind\s*\{([^}]+)',cs).group(1))
    assert set(kinds)==b['join'].keys()
    old = dict.fromkeys(kinds,'D')
    for line,priority in re.findall(r'([^,{}]+?)=> SfxPriority\.([ABC])',cs):
        old.update(dict.fromkeys(re.findall(r'SfxKind\.(\w+)',line),priority))
    changes={k for k in kinds if old[k]!=clips[b['join'][k]]['priority']}
    assert changes==set(b['joinPriorityDToB']) and all(old[k]=='D' and clips[b['join'][k]]['priority']=='B' for k in changes)
    attacks=load(tmp/'m4-play-build-next/Project/Assets/Data/CombatConfig.json')['enemyAttacks']
    assert {a['id'] for a in attacks}==b['detail']['Warning'].keys()
    assert all(clips[b['detail']['Warning'][a['id']]]['ms'] < a['warningMs'] for a in attacks)
    print('PASS against local M4 SfxKind, 7 D to B changes, enemyAttacks IDs and warning windows')
