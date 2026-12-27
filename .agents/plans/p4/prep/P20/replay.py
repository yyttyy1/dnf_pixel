"""Read upstream originals and run negative CLI cases against synthetic byte strings only."""
import argparse
import collections
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from projects import J50, STANDING, pinned, replay
from release import (CURRENT, DATA, HERE, PLANS, REQUIRED, TEMP, WORK, Package, base,
                     collect, manifest, sha)

M4 = 'e904a8d57e3b0793bb2b5267d611ed5078668ea02d86e4b2352230042485cacd'
M4_ZIP = 'ae497f41bd17d9ef51a13cebcbe7a5754205da7a12f4a91bdc2ca0b39eb40d67'
J16 = '43c0b2bbe9f0093a336309781a1b03716d695e2bb93667b0ab6895959225ad3b'
GM = '338314365751a9db96296f70bf2382606dd47eba0e9be2c6ed0b639f75a5a055'
V1 = '15f5ceadf708f1be819c907b549e4f4ceed30b6a895a895f093814e7f643eba9'


def require(value, detail):
    if not value:
        raise ValueError(detail)


def originals():
    require(sha(Path(base.__file__).read_bytes()) == V1, 'distribution-check changed')
    z = PLANS.parent/'backups/m4-play-20261225-201534/M4-play-20261225-201534-win64.zip'
    listing = z.parent/'Player.sha256'
    old = Package(z, listing, M4, historical=True)
    historical = old.run()
    require(historical['ok'] and historical['zip_sha256'] == M4_ZIP and
            manifest(old.observed) == listing.read_bytes(), historical)
    strict = Package(z, listing, M4).run()
    require(not strict['ok'] and {e['code'] for e in strict['errors']} == {'REQUIRED_UNLISTED'}, strict)

    j16 = TEMP/'p4-j16'
    listed = pinned(j16/'player.sha256', J16)
    observed, issues = collect(j16/'Project/Builds/Campaign')
    omitted = sorted(listed.keys()-observed.keys())
    require(len(omitted) == 2 and any('DoNotShip' in s for s in omitted) and
            any('MCPForUnity.Runtime.dll' in s for s in omitted) and
            all(listed[name] == value for name, value in observed.items()) and
            {e['code'] for e in issues} == {'DEV_TRACE', 'DEV_CODE'}, (omitted, issues))
    gm, traces = collect(TEMP/'m4-gm-build/Player')
    require(gm[DATA+'Managed/Assembly-CSharp.dll'] == GM and
            {'GM_CODE', 'DEV_BOOT', 'LOCAL_TRACE', 'DEV_TRACE'} <= {e['code'] for e in traces}, traces)
    return dict(base_sha256=V1, historic_zip=historical, reproduced_manifest=sha(manifest(old.observed)),
                historic_rejected_as_current=strict['errors'],
                j16=dict(pin=J16, listed=len(listed), verified=len(observed), skipped=omitted, issues=issues),
                gm=dict(assembly_sha256=GM, findings=collections.Counter(e['code'] for e in traces),
                        samples=[e for e in traces if e['code'] != 'LOCAL_TRACE']),
                source=replay())


def write(path, raw):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_bytes(raw)


def zip_tree(path, files):
    with zipfile.ZipFile(path, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr('Player/'+name, data)
    write(path.with_suffix('.sha256'), manifest({path.name: sha(path.read_bytes())}))


def synthetic(run):
    results = {}

    def cli(label, expected, *args):
        proc = subprocess.run([sys.executable, '-B', '-X', 'utf8', HERE/'release.py', *args],
                              capture_output=True, encoding='utf8', check=False)
        require(proc.returncode in (0, 1) and proc.stdout, (label, proc.stderr))
        report = json.loads(proc.stdout)
        codes = sorted({e['code'] for e in report.get('errors', [])})
        require(report['ok'] == (expected is None) and proc.returncode == int(expected is not None)
                and (expected is None or expected in codes), (label, expected, report))
        results[label] = dict(exit=proc.returncode, codes=codes)
        return report

    def labels(version):
        return ['--build', 'synthetic-'+version, '--source', sha(('tree'+version).encode()),
                '--rules', sha(('rules'+version).encode()), '--save', 's'+version, '--protocol', 'p'+version]

    common = {k: b'not an executable' for k in base.startup('Campaign.exe', 'mono') | set(REQUIRED+CURRENT)}
    common[DATA+'boot.config'] = b'wait-for-native-debugger=0\n'
    common['玩法说明.txt'] = '仅作预检，无可执行内容'.encode()
    common['已知限制.txt'] = '不含游戏，不可启动'.encode()
    common['MonoBleedingEdge/etc/mono/4.5/settings.map'] = b'mono mapping'
    old = {**common, '旧条目.txt': b'old', '版本.txt': b'v1'}
    current = {**common, '新条目.txt': b'new', '版本.txt': b'v2'}
    roots, locks, pins = {}, {}, {}
    for v, values in [('1', old), ('2', current)]:
        roots[v] = run/f'暮铃镇 第 {v} 版'/ '解压根'
        for name, data in values.items():
            write(roots[v]/'Player'/name, data)
        out = WORK/(run.name+'-lock-'+v)
        expected = manifest({p: sha(b) for p, b in values.items()})
        frozen = cli('freeze-'+v, None, 'freeze', roots[v], '--out', out, '--player-pin', sha(expected), *labels(v))
        locks[v] = out/'release.json'
        pins[v] = frozen['pin']
        require(sha(locks[v].read_bytes()) == pins[v], 'lock hash')
        require((out/'Player.sha256').read_bytes() == expected, 'file list')
    one = ['--lock', locks['1'], '--pin', pins['1']]
    two = ['--lock', locks['2'], '--pin', pins['2']]
    previous = ['--from-lock', locks['2'], '--from-pin', pins['2']]
    clean = roots['1']
    archive = run/'旧版 暮铃镇.zip'
    zip_tree(archive, old)
    player_pin = sha((locks['1'].parent/'Player.sha256').read_bytes())
    require(cli('audit-reproduction', None, 'audit', clean, '--player-pin', player_pin, *labels('1'))['pin'] == pins['1'], 'audit differs')
    cli('staging-drift', 'MANIFEST_HASH', 'audit', clean, '--player-pin', '0'*64, *labels('1'))
    cli('check-dir', None, 'check', clean, *one)
    cli('check-zip', None, 'check', archive, *one)
    cli('wrong-pin', 'LOCK_HASH', 'check', archive, '--lock', locks['1'], '--pin', pins['2'])
    cli('wrong-version', 'FILE_HASH', 'check', archive, *two)
    delta = cli('rollback', None, 'rollback', archive, *one, *previous)['rollback_preview']
    require(delta['restore'] == ['旧条目.txt'] and delta['new_only'] == ['新条目.txt']
            and delta['replace'] == ['版本.txt'] and set(delta['changed']) == {'source', 'rules', 'save', 'protocol'}
            and not delta['applied'], delta)
    cli('same-build', 'SAME_BUILD', 'rollback', roots['2'], *two, *previous)
    cli('wrong-rollback', 'FILE_HASH', 'rollback', roots['2'], *one, *previous)
    cli('wrong-from', 'LOCK_HASH', 'rollback', archive, *one, '--from-lock', locks['2'], '--from-pin', pins['1'])
    cli('overwrite-lock', 'Choose a new directory directly under .agents/tmp/p4-prep-p20/',
        'freeze', clean, '--out', locks['1'].parent, '--player-pin', player_pin, *labels('1'))
    incomplete = run/'缺失文件版.zip'
    critical = DATA+'Managed/DnfPixel.Campaign.dll'
    zip_tree(incomplete, {k: v for k, v in old.items() if k != critical})
    cli('missing-dll', 'REQUIRED_MISSING', 'check', incomplete, *one)
    changed = run/'字节变更版.zip'
    zip_tree(changed, {**old, '版本.txt': b'x1'})
    cli('altered-same-size', 'FILE_HASH', 'check', changed, *one)
    extra = run/'夹带残留版.zip'
    zip_tree(extra, {**old, 'GM/': b'', 'CampaignProfile/save.json': b'fake'})
    cli('zip-empty-gm-dir', 'DEV_TRACE', 'check', extra, *one)
    require('PROFILE_TRACE' in results['zip-empty-gm-dir']['codes'], 'ZIP profile not rejected')
    wrong = run/'摘要错误.zip'
    zip_tree(wrong, old)
    wrong.with_suffix('.sha256').write_bytes(manifest({wrong.name: '0'*64}))
    cli('zip-pin', 'ZIP_HASH', 'check', wrong, *one)

    # Each case uses a fresh synthetic stage. The failure must be due to policy,
    # even if an operator tries to include it in a newly generated manifest.
    cases = [
        ('empty-lab', 'DEV_TRACE', DATA+'StreamingAssets/P4/j56/lab/', None),
        ('empty-test-dir', 'LOCAL_TRACE', 'tests/', None),
        ('local-save', 'PROFILE_TRACE', 'Characters/002/save.json', b'fake'),
        ('sidecar', 'PROFILE_TRACE', 'slot.wardrobe', b'W2'),
        ('test-state', 'PROFILE_TRACE', 'tmp/test-save.json', b'fake'),
        ('settings', 'LOCAL_TRACE', 'input.json.bak', b'fake'),
        ('roster', 'PROFILE_TRACE', 'characters.json', b'fake'),
        ('native-debug', 'DEV_TRACE', 'debug.map', b'map'),
        ('gm-symbol', 'GM_CODE', critical, b'CampaignGm'),
        ('lab-code', 'LAB_CODE', critical, '动作检查'.encode('utf-16le')),
        ('lab-cross-chunk', 'LAB_RESOURCE', DATA+'resources.assets', b'\0'*(1024*1024-5)+b'p4/j56/lab/'),
        ('dev-setting', 'DEV_BOOT', DATA+'boot.config', b'wait-for-native-debugger=1\n'),
        ('mcp-registry', 'DEV_CODE', DATA+'ScriptingAssemblies.json', b'{"names":["MCPForUnity.Runtime.dll"]}'),
        ('unfinished-doc', 'DOC_TEMPLATE', '玩法说明.txt', b'{{build}}'),
        ('missing-doc', 'REQUIRED_UNLISTED', '已知限制.txt', None),
        ('empty-required', 'REQUIRED_EMPTY', DATA+'level0', b''),
    ]
    for n in sorted(STANDING):
        actor = n.split('/')[-2]
        for mode in ('release', 'development'):
            cases.append((actor+'-'+mode, None if mode == 'release' else 'LAB_FRAME', DATA+'resources.assets',
                          b'\0TEXTASSET\0'+(J50/mode/'Project'/n).read_bytes()+b'\0'))
    for label, expected, name, payload in cases:
        stage = run/'反例'/label
        for n, data in common.items():
            if n != name:
                write(stage/'Player'/n, data)
        if payload is not None:
            write(stage/'Player'/name, payload)
        elif name.endswith('/'):
            (stage/'Player'/name).mkdir(exist_ok=True, parents=True)
        cli(label, expected, 'audit', stage, *labels('1'))

    # Retain intact synthetic lock pairs and corrupt separate copies only.
    wrong = run/'清单错误'
    for v in ('1','2'):
        write(wrong/v/'release.json', locks[v].read_bytes())
        write(wrong/v/'Player.sha256', b'changed\n')
    cli('bad-current-list', 'MANIFEST_HASH', 'rollback', clean, *one,
        '--from-lock', wrong/'2/release.json', '--from-pin', pins['2'])
    cli('bad-target-list', 'MANIFEST_HASH', 'check', clean, '--lock', wrong/'1/release.json', '--pin', pins['1'])
    return dict(cases=len(results), accepted=sum(r['exit']==0 for r in results.values()),
                rejected=sum(r['exit']!=0 for r in results.values()), pins=pins, rollback=delta, results=results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--synthetic-only', action='store_true')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, 'Scratch directory redirected')
    run = Path(tempfile.mkdtemp(dir=WORK, prefix='run-'))
    print(run, flush=True)
    if not args.synthetic_only:
        report = originals()
        write(run/'originals.json', (json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
        print('PASS M4 original, J16 exclusions, GM development, J23 + both J50 trees', flush=True)
    cases = synthetic(run)
    write(run/'synthetic.json', (json.dumps(cases, ensure_ascii=False, indent=2)+'\n').encode())
    print('PASS synthetic CLI', cases['cases'], 'accepted', cases['accepted'], 'rejected', cases['rejected'])
