"""Verify, copy and wire the 20:15:34 runtime. Never opens Unity or changes a previous copy."""
from hashlib import sha256
from pathlib import Path
import json, os, sys, tempfile, wave

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
TMP = HERE.parents[2] / 'tmp'
BASE = TMP / 'm4-play-world-join'
WORK = TMP / 'm4-sound-integration'
MANIFEST = '9ffcec62c63d4760c8cbe1f2bcd139260a51f03655670e16ed7cfb7c0fc4ed9f'
POST_BUILD = '5600b228d31f920cd9ebe7643f9502e0ad0b0d964f1f623ac2db8173ef57f2fb'
EXTRA_META = 'b9b64ec6efb9c882b1afbce806480db222181d53e06fbedc13bbff52da2d8587'
BANK = '187505ac3ef3c54225ca188f796122dbe1eee1b3bc0516b871236b13ef66e9ff'
TRACKS = {
    'town': (96,'1a62f27febce27dc26dfdfb38c83b96f803acc1e439414b0f6388a6970d44739'),
    'field': (80,'905bb9ce1187530451df2cd01037bc599140f4dedd1679a5ac21a09fb4026987'),
    'boss': (72,'942c7fec9059f13c116ecf25d1b55b7f96a7f86feb24f2627a8d630003992f27')}


def check(ok, label):
    if not ok: raise ValueError(label)


def digest(data): return sha256(data).hexdigest()


def safe(p):
    check(p.resolve() == p and not (p.is_file() and p.stat().st_nlink != 1), f'Linked path {p}')
    return p


def read(p, expected):
    data = safe(p).read_bytes()
    check(digest(data)==expected, f'Hash mismatch: {p}')
    return data


def index(base):
    return {p.relative_to(base).as_posix(): digest(p.read_bytes())
            for top in ('Assets','Packages','ProjectSettings') for p in sorted(safe(base/top).rglob('*')) if safe(p).is_file()}


def source():
    expected = json.loads(read(BASE/'inputs.json', MANIFEST))['files']
    expected['ProjectSettings/ProjectSettings.asset'] = POST_BUILD
    actual = index(BASE/'Project')
    extra = {k:v for k,v in actual.items() if k not in expected}
    check(len(expected)==273 and len(extra)==44 and all(k.endswith('.meta') for k in extra), 'Unexpected project inputs')
    check(digest(json.dumps(extra,sort_keys=True).encode())==EXTRA_META and actual=={**expected,**extra}, 'Project drift')
    return actual


def bank():
    audio = M4/'sfx-demo'
    b = json.loads(read(audio/'bank.json', BANK))
    clips = {}
    cues = {c['id']:c for c in b['cues']}
    check(len(cues)==len(b['cues'])==44 and len(b['join'])==24, 'Cue list changed')
    for k,c in cues.items():
        check(c['file']==f'wav/{k}.wav' and k.isalnum(), 'Unexpected audio path')
        clips[k] = (audio/c['file'],c['sha256'],1,c['ms']*48)
    for k,(sec,h) in TRACKS.items(): clips[k]=(M4/f'bgm-demo/{k}.wav',h,2,sec*48000)
    for k,(path,h,channels,samples) in clips.items():
        read(path,h)
        with wave.open(str(path),'rb') as w:
            check((w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())==(channels,2,48000,samples),k)
    # Runtime uses the verified bank, not a second D -> B priority patch.
    for event in b['joinPriorityDToB']:
        check(cues[b['join'][event]]['priority']=='B',event)
    return b,clips


def codegen(b):
    lines = ['// Generated from the frozen bank. No audition mixes.', 'namespace DnfPixel.Adventure', '{',
             '    internal static class SoundBank', '    {',
             '        internal static (int rank, int ms) Info(string id) => id switch {']
    for c in b['cues']:
        lines.append(f'            "{c["id"]}" => ({ord(c["priority"])-65}, {c["ms"]}),')
    lines.extend(['            _ => (4,0) };', '        internal static string Resolve(string id, string detail = null) => (id, detail) switch {'])
    for event,by in b['detail'].items():
        for key,clip in by.items(): lines.append(f'            ("{event}", "{key}") => "{clip}",')
    for key,clip in b['join'].items():
        if key!=clip: lines.append(f'            ("{key}", _) => "{clip}",')
    lines.extend(['            _ => id };','    }','}'])
    return '\n'.join(lines)+'\n'


def write(p,data):
    safe(p).parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(data if isinstance(data,bytes) else data.encode('utf8'))


def stage():
    check(HERE==Path('D:/dnf/.agents/plans/m4/sound-integration') and WORK.resolve()==WORK, 'Private workspace only')
    files=source()
    b,clips=bank()
    safe(WORK).mkdir(exist_ok=True)
    build=Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    project=build/'Project'
    for name,h in files.items(): write(project/name,read(BASE/'Project'/name,h))
    audio=project/'Assets/Resources/CampaignSounds'
    for k,(path,h,channels,samples) in clips.items():
        write(audio/(k+'.wav'),read(path,h))
        guid=digest(('DuskTownSound/'+k).encode())[:32]
        write(audio/(k+'.wav.meta'),f'''fileFormatVersion: 2
guid: {guid}
AudioImporter:
  externalObjects: {{}}
  serializedVersion: 7
  defaultSettings:
    serializedVersion: 2
    loadType: 0
    sampleRateSetting: 0
    sampleRateOverride: 48000
    compressionFormat: 0
    quality: 1
    conversionMode: 0
    preloadAudioData: 1
  platformSettingOverrides: {{}}
  forceToMono: 0
  normalize: 0
  preloadAudioData: 1
  loadInBackground: 0
  ambisonic: 0
  3D: 0
  userData:
  assetBundleName:
  assetBundleVariant:
''')
    scripts=project/'Assets/Scripts'
    write(scripts/'Adventure/SoundBank.cs',codegen(b))
    return build,files


def install():
    build,files=stage()
    project=build/'Project'
    scripts=project/'Assets/Scripts'
    from wire import patch
    patch(scripts)
    for f in sorted((HERE/'runtime').rglob('*.cs')):
        write(scripts/f.relative_to(HERE/'runtime'),safe(f).read_bytes())
    result=index(project)
    check(source()==files,'Upstream changed')
    write(build/'inputs.json',json.dumps(dict(base=MANIFEST,bank=BANK,files=result,
          modified=[k for k,v in files.items() if result[k]!=v]),ensure_ascii=False,indent=2))
    print('Staged',project,flush=True)
    return build


if __name__=='__main__':
    sys.dont_write_bytecode=True
    install()
