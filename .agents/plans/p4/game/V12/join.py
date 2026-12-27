"""Build the solo V12 source overlay on the pinned, non-development J34 → V11 copy."""
from pathlib import Path
from hashlib import sha256
import argparse, re, tempfile, zipfile

HERE = Path(__file__).resolve().parent
AG = HERE.parents[3]
PREP = HERE.parents[1]/'prep'
TMP = AG/'tmp'
WORK = TMP/'p4-game-v12'
BASE = TMP/'p4-game-v11'
RT = 'Assets/Campaign/Runtime/'
P78 = TMP/'p4-prep-p78'
P80 = TMP/'p4-prep-p80/build-ad63cws_'
P82 = TMP/'p4-prep-p80/verify-h5jd959v/modes'
P95 = TMP/'p4-prep-p95/test-4c6ppffs'
P108 = TMP/'p4-prep-p108/final'


def need(ok, arg):
    if not ok: raise ValueError(str(arg))


def sha(data):
    return sha256(data).hexdigest()


def read(path, pin):
    need(path.resolve(strict=True) == path, path)
    data = path.read_bytes()
    need(sha(data) == pin, 'input changed: ' + str(path))
    return data


def manifest(path):
    table = {}
    for row in path.read_text('utf8').splitlines():
        digest, key = row.split('  ',1)
        need(re.fullmatch('[0-9a-f]{64}',digest) and not Path(key).anchor and '..' not in Path(key).parts and key not in table,key)
        table[key] = digest
    return table


def listing(table):
    return ''.join(f'{table[k]}  {k}\n' for k in sorted(table)).encode()


def snapshot(root):
    return {p.relative_to(root).as_posix():sha(p.read_bytes()) for p in root.rglob('*') if p.is_file()}


def once(src, anchor, changed):
    need(src.count(anchor)==1, 'ambiguous context: '+anchor)
    return src.replace(anchor,changed)


def part(src, a, b):
    start = src.index(a)
    return src[start:src.index(b,start)]


def overlay():
    for key,value in manifest(HERE/'inputs.sha256').items(): read(AG/key,value)
    base, j34, a, b, d, e = [manifest(x/'candidate.sha256') for x in
        (BASE,TMP/'p4-j34',P78,P80,P95,P108)]
    need({k for k in set(j34)|set(base) if j34.get(k)!=base.get(k)} == set(manifest(PREP/'P78/evidence/p74.sha256')), 'unexpected V11 base')
    current = dict(base)
    delta = {}

    def fetch(src,k): return read(src/'Project'/k,current[k])
    def get(k): return delta[k] if k in delta else fetch(BASE,k)
    def put(k,raw):
        if isinstance(raw,str): raw = raw.encode()
        delta[k] = raw
        current[k] = sha(raw)
    def patch(k,fn): put(k,fn(get(k).decode()))
    guide = RT+'Features/guide/GuideHud.cs'
    data = RT+'Adventure/M4Game.cs'
    keys = RT+'Input/KeyBindingOverlay.cs'
    hud = RT+'Adventure/SummonBar.cs'
    for k,pin in manifest(PREP/'P80/changes.sha256').items():
        need(b[k]==pin,k)
        if k=='Assets/Resources/P4/j56/lab/summoner/index.json':
            need(k not in current,k)
            continue
        raw=read(P80/'Project'/k,pin)
        if k==guide:
            marker='if (id == "bridge" || id == "clock") return '
            old=read(P78/'Project'/k,a[k]).decode()
            line=next(line.strip() for line in get(k).decode().splitlines() if marker in line)
            restore=lambda s:once(s,marker+'"确认修复前仍能返回。";',line)
            need(restore(old).encode()==get(k) and 'landmarkChoice' in line,k)
            put(k,restore(raw.decode()))
        else:
            need(current.get(k)==a.get(k),k)
            put(k,raw)

    # P95 includes P94 standard-cost, P99 variants, P97 art and P98 keyboard/skill page.
    for k,pin in manifest(PREP/'P95/delta.sha256').items():
        raw=read(P95/'Project'/k,pin)
        need(d[k]==pin,k)
        if k==data:
            line=next(s for s in raw.decode().splitlines(True) if 'game.Chorus.Bind =' in s)
            hook='                bindings.Opened += controls.Flush;'
            patch(k,lambda s:once(s,hook,line+hook))
            need(b'CampaignDataFolder.Open(' in get(k),k)
        elif k==keys:
            handler=part(raw.decode(),'        internal void BindTidehart()', '        public void CloseSettings()')
            hook='        public void CloseSettings()'
            patch(k,lambda s:once(once(once(s,hook,handler+hook),'Esc 默认键位"','Esc 默认键位，引潮鹿未绑定"'),
                                 'Mark(rows.Length+1,"返回设置")','Mark(rows.Length+1,"返回")'))
            need(b'GUI.enabled=active && !releaseKey;' in get(k) and '取消录入' in get(k).decode(),k)
        else:
            need(current.get(k)==b.get(k),k)
            put(k,raw)

    # Only P82's solo changes from the mode build; do not carry P79/P81 expedition files.
    modes=manifest(PREP/'P80/modes.sha256')
    for rel in ('Adventure/QuayHud','Adventure/CampaignHud','Adventure/TrialCueHud','Features/finale/HomecomingHud',
                'Adventure/SoloAbilityHud','Adventure/SoloAbilities','Adventure/SummonBar'):
        for ext in ('.cs','.cs.meta'):
            k=RT+rel+ext
            if k not in modes: continue
            raw=read(P82/'Project'/k,modes[k])
            if k==hud:
                line=next(s for s in raw.decode().splitlines(True) if 'EchoSlot(i)' in s)
                hook='                var id = game.Battle.SummonSlot(i);'
                patch(k,lambda s:once(s,hook,line+hook))
            else:
                need(current.get(k)==b.get(k),k)
                put(k,raw)

    # P108 admission for V11 hunts only. The existing P95 in-room mask already filters by equipped slots.
    page=RT+'Adventure/ChorusPage.cs'
    full=read(P108/'Project'/page,e[page]).decode()
    support=part(full,'        internal bool Supported', '        internal void Begin()')
    hook='        internal void Begin()'
    patch(page,lambda s:once(once(s,hook,support+hook),'if (!Chapter) return;', 'if (!Supported) return;'))
    patch(RT+'Adventure/CampaignControls.cs',lambda s:once(s,'game.Chorus.Chapter','game.Chorus.Supported'))
    patch(RT+'Adventure/ChorusHud.cs',lambda s:once(once(once(once(s,'章节 · {PetVariantBook.Name(pet)}',
        '变招 · {PetVariantBook.Name(pet)}'),'仅单人章节生效。回响、试炼、远征和练习不开放合奏与变招。',
        '仅单人章节和传闻挑战生效。回响、试炼、练习和组队停用。'),'!game.Chorus.Chapter','!game.Chorus.Supported'),
        '仅单人章节可用 · 变招也已停用','本场合奏与变招停用 · 保留原装配'))
    need(not any('/j56/lab/' in k for k in current),'development assets leaked')
    need(all(current.get(k)!=base.get(k) for k in delta),'empty delta')
    return base,delta


def portable():
    need(sha((BASE/'candidate.sha256').read_bytes())=='1fa153fe78d33879b6a81067c9112a236ccc5f1786de32dea39738764b2c11bf','unexpected V11 source')
    need(sha((HERE/'candidate.sha256').read_bytes())=='a49965a75a2540892a3239ca768f4965cf2431c32fe67566bf1b17065574f236','unexpected V12 reference')
    need(sha((HERE/'overlay.zip').read_bytes())=='383de255ce5db546634c1cf5f89962db0e6f871dedff5a415eefbd8b8157e313','overlay changed')
    before=manifest(BASE/'candidate.sha256')
    after=manifest(HERE/'candidate.sha256')
    changed={k:v for k,v in after.items() if before.get(k)!=v}
    need(changed==manifest(HERE/'delta.sha256') and set(before)<=set(after),'unexpected delta')
    with zipfile.ZipFile(HERE/'overlay.zip') as archive:
        need(sorted(archive.namelist())==sorted(changed),'unexpected payload')
        files={k:archive.read(k) for k in changed}
        need(all(sha(raw)==changed[k] for k,raw in files.items()),'payload drift')
    for k in set(before)&set(changed): read(BASE/'Project'/k,before[k])
    return before,files


def build(out, from_prep=False):
    out=out.absolute()
    need(out.is_relative_to(WORK) and out.resolve()==out,'private V12 output required')
    before,delta=portable()
    if from_prep:
        need((before,delta)==overlay(),'reassembled P layers differ')
    out.mkdir(parents=True,exist_ok=True)
    p=out/'Project'
    need(not (out/'candidate.sha256').exists() and not p.exists() and not p.is_symlink(),p)
    p.mkdir()
    for k in sorted(set(before)|set(delta)):
        dest=p/k
        dest.parent.mkdir(exist_ok=True,parents=True)
        raw=delta[k] if k in delta else read(BASE/'Project'/k,before[k])
        with dest.open('xb') as f: f.write(raw)
    changed={k:sha(raw) for k,raw in delta.items()}
    after=before|changed
    need(snapshot(p)==after,'staging copy changed')
    for name,table in [('candidate',after),('delta',changed)]:
        with (out/(name+'.sha256')).open('xb') as f: f.write(listing(table))
    print('V11',len(before),'V12',len(after),'delta',len(delta),sha(listing(after)),flush=True)
    return p


if __name__=='__main__':
    WORK.mkdir(exist_ok=True)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--from-prep',action='store_true',help='also reconstruct pin by pin from original prep layers')
    args=cli.parse_args()
    print(build(Path(tempfile.mkdtemp(prefix='stage-',dir=WORK)),args.from_prep))
