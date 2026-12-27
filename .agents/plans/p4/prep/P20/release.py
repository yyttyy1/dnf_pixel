"""Offline Win64 Mono inventory, release preflight and dry-run rollback. No build or install."""
import argparse
import hashlib
import importlib.util
import json
import re
import stat
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PLANS = HERE.parents[2]
TEMP = PLANS.parent / 'tmp'
WORK = TEMP / 'p4-prep-p20'
spec = importlib.util.spec_from_file_location('distribution', PLANS/'v1/distribution-check/check.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)

DATA = 'Campaign_Data/'
REQUIRED = ['玩法说明.txt', DATA+'resources.assets', DATA+'level0', DATA+'Managed/mscorlib.dll']
CURRENT = ['已知限制.txt', DATA+'Managed/DnfPixel.Campaign.dll', DATA+'Managed/DnfPixel.Characters.dll',
           DATA+'ScriptingAssemblies.json', DATA+'globalgamemanagers.assets', DATA+'sharedassets0.assets',
           DATA+'resources.assets.resS', DATA+'resources.resource']
LABELS = ('build', 'source', 'rules', 'save', 'protocol')
LOCAL = {'campaignprofile', 'characters', 'characters.json', 'roster.json', 'save', 'saves', 'savegames', 'player.log',
         'synthetic', 'fixtures', 'testdata', 'testprofile', 'testsave', '测试档', '测试存档', '存档',
         'recovery', 'userdata', 'backups', 'backup', 'profile.json', 'wardrobe.json'}
DEV = {'lab', 'lab.meta', 'gm', 'gmtools', 'development', 'editor', 'editoronly', 'debugger',
       'winpixeventruntime.dll', 'mcpforunity.runtime.dll', '调试', '调试资源', '动作检查', '开发版'}
MARKERS = {
    'GM_CODE': ('CampaignGm', 'GmMemoryStore', 'GmHud', 'DrawGm', 'OpenGm', 'GmFrame'),
    'LAB_CODE': ('ToggleLab', 'DrawWardrobeLab', 'TurnLab', '动作检查'),
    'LAB_RESOURCE': ('p4/j56/lab/', 'P4/j56/lab/', 'j56/lab/', 'j56\\lab\\'),
    'DEV_CODE': ('MCPForUnity.Runtime.dll', 'MCPForUnity.Runtime,'),
}
NEEDLES = {code: tuple(t.encode(enc) for t in texts for enc in ('utf8', 'utf-16le'))
           for code, texts in MARKERS.items()}
FRAME = re.compile(rb'"(?:grip|gripMain|gripOff|sheet)"\s*:\s*(?:\[|\{|"|null)')
BOOT = re.compile(rb'(?im)^\s*(?:player-connection-[\w-]+\s*=|(?:wait-for-native-debugger|'
                  rb'profiler-enable|script-debugging|wait-for-managed-debugger)\s*=\s*(?:1|true))')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest(files):
    return ''.join(f'{files[n]}  {n}\n' for n in sorted(files)).encode('utf8')


def residual(path):
    if re.fullmatch(r'(?:Player/)?MonoBleedingEdge/etc/mono/(?:2\.0|4\.0|4\.5)/settings\.map', path):
        return None  # Unity's Mono runtime mapping, not a linker debugging map.
    for part in path.casefold().split('/'):
        if (part in LOCAL or part.endswith(('.wardrobe', '.save', '.dmp', '.old', '.backup'))
                or re.match(r'(?:characters|settings|profile|save)\.json\.', part)
                or re.search(r'(?:test[-_ ]?save|test[-_ ]?profile|save[-_ ]?test|测试档)', part)):
            return 'PROFILE_TRACE'
        if (part in DEV or part.endswith(('.mdb', '.dbg', '.ilk', '.map', '.meta'))
                or re.search(r'(?:^|[._ -])gm(?:[._ -]|$)|campaigngm|gmmemorystore|gmhud|wardrobelab|'
                             r'burstdebug|developmentbuild|debugtools|testframework|nunit.framework', part)):
            return 'DEV_TRACE'
    return base.check_name(path)


def probe(stream, name):
    """Hash all bytes, inspect Unity text assets, DLLs and boot settings without loading them."""
    digest, hits, tail = hashlib.sha256(), set(), b''
    lower = name.casefold()
    boot = lower.endswith('/boot.config')
    instructions = lower.split('/')[-1] in ('玩法说明.txt', '已知限制.txt')
    inspect = lower.endswith(('.dll', '.json', '.assets', '.bytes', '.dat', '/globalgamemanagers', '/level0'))
    while block := stream.read(1024 * 1024):
        digest.update(block)
        if not (inspect or boot or instructions):
            continue
        data = tail + block
        if instructions and (b'{{' in data or '【模板】'.encode() in data):
            hits.add('DOC_TEMPLATE')
        if boot and BOOT.search(data):
            hits.add('DEV_BOOT')
        if inspect:
            for code, tokens in NEEDLES.items():
                if any(t in data for t in tokens):
                    hits.add(code)
            if FRAME.search(data):
                hits.add('LAB_FRAME')
        tail = data[-256:]
    return digest.hexdigest(), sorted(hits)


class Package(base.Preflight):
    """Use v1 ZIP/dir checks (including implicit dirs and CRC); add release-specific policy."""
    def __init__(self, package, filelist, pin, *, historical=False):
        args = SimpleNamespace(package=base.local_path(package), manifest=filelist, manifest_sha256=pin,
                               folder='Player', exe='Campaign.exe', backend='mono', zip_checksum=None,
                               require=REQUIRED + ([] if historical else CURRENT))
        super().__init__(args)
        self.observed = {}

    def read_manifest(self):
        super().read_manifest()
        for path in sorted(self.expected):
            if issue := residual(path):
                self.error(issue, path)

    def accept(self, path, directory):
        if problem := residual(path):
            self.error(problem, path)
            return False
        return super().accept(path, directory)

    def verify(self, path, size, stream):
        if path in self.required and size == 0:
            self.error('REQUIRED_EMPTY', path)
        value, hits = probe(stream, path)
        for code in hits:
            self.error(code, path)
        self.observed[path.removeprefix('Player/')] = value
        if value != self.expected[path]:
            self.error('FILE_HASH', path)
            return
        self.report['verified'] += 1
        self.report['bytes'] += size


def collect(directory):
    """Build input to a fresh manifest. Do not read within a rejected directory."""
    files, errors, names = {}, [], base.Index()

    def visit(root, prefix=''):
        if base.special(root.lstat()) or not root.is_dir():
            raise ValueError('Expected a plain directory: ' + root.name)
        for item in sorted(root.iterdir()):
            name, info = prefix + item.name, item.lstat()
            folder = stat.S_ISDIR(info.st_mode)
            problem = ('SPECIAL_FILE' if base.special(info) else residual(name) or names.add(name, folder))
            if problem:
                errors.append(dict(code=problem, at=name))
            elif folder:
                visit(item, name + '/')
            else:
                with item.open('rb') as fp:
                    files[name], hits = probe(fp, name)
                errors.extend(dict(code=code, at=name) for code in hits)

    visit(base.local_path(directory))
    return files, errors


def validate(meta):
    if (not isinstance(meta, dict) or set(meta) != {*LABELS, 'manifest_sha256', 'format'}
            or meta['format'] != 'P20-Win64-Mono-1'
            or not all(isinstance(meta[k], str) and meta[k].strip() for k in LABELS)
            or not all(re.fullmatch('[0-9a-f]{64}', str(meta[k])) for k in ('source', 'rules', 'manifest_sha256'))):
        raise ValueError('Invalid release lock / metadata')


def freeze(root, out, fields, player_pin=None):
    """Only send evidence to a new P20 scratch directory. Never modify the staged tree."""
    root = root.absolute()
    if out is not None:
        target = out.resolve()
        if (target.parent != WORK.resolve() or target.is_relative_to(root.resolve())
                or WORK.resolve() != WORK or target.exists()):
            raise ValueError('Choose a new directory directly under .agents/tmp/p4-prep-p20/')
    if base.special(root.lstat()):
        raise ValueError('Invalid staging directory')
    files, errors = collect(root/'Player')
    if errors:
        return dict(ok=False, errors=errors)
    raw = manifest(files)
    meta = dict(fields, manifest_sha256=sha(raw), format='P20-Win64-Mono-1')
    validate(meta)
    mem = SimpleNamespace(name='Player.sha256', read_bytes=lambda: raw)
    report = Package(root, mem, sha(raw) if player_pin is None else player_pin).run()
    if report['ok']:
        lock = (json.dumps(meta, sort_keys=True, ensure_ascii=False, indent=2)+'\n').encode()
        report['pin'] = sha(lock)
        report['target'] = meta
        if out is None:
            return report
        target.mkdir(parents=True, exist_ok=False)
        with (target/'Player.sha256').open('xb') as fp:
            fp.write(raw)
        with (target/'release.json').open('xb') as fp:
            fp.write(lock)
    return report


def locked(path, pin):
    data = path.read_bytes()
    if sha(data) != pin:
        raise ValueError('LOCK_HASH')
    meta = json.loads(data)
    validate(meta)
    raw = (path.parent/'Player.sha256').read_bytes()
    if sha(raw) != meta['manifest_sha256']:
        raise ValueError('MANIFEST_HASH')
    files = {name: digest for digest, name in base.rows(raw)}
    if manifest(files) != raw:
        raise ValueError('NON_CANONICAL_MANIFEST')
    return meta, files


def verify(package, lock, pin, from_lock=None, from_pin=None):
    meta, target = locked(lock, pin)
    report = Package(package, lock.parent/'Player.sha256', meta['manifest_sha256']).run()
    report['target'] = meta
    if report['ok'] and from_lock is not None:
        current, before = locked(from_lock, from_pin)
        if current['build'] == meta['build'] or before == target:
            raise ValueError('SAME_BUILD')
        report['rollback_preview'] = dict(
            from_build=current['build'], restore_build=meta['build'],
            restore=sorted(target.keys()-before.keys()), new_only=sorted(before.keys()-target.keys()),
            replace=sorted(k for k in target.keys() & before.keys() if target[k] != before[k]),
            changed={k: [current[k], meta[k]] for k in LABELS[1:] if current[k] != meta[k]},
            savedata_compatibility='UNVERIFIED', network_compatibility='UNVERIFIED', applied=False)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='cmd', required=True)
    for op in ('freeze', 'audit'):
        snap = commands.add_parser(op, help='Read a staging root containing only Player/')
        snap.add_argument('root', type=Path)
        snap.add_argument('--player-pin', required=op == 'freeze', help='P31 playerDigest')
        if op == 'freeze':
            snap.add_argument('--out', type=Path, required=True)
        for label in LABELS:
            snap.add_argument('--'+label, required=True)
    for op in ('check', 'rollback'):
        cmd = commands.add_parser(op, help='Verify a ZIP (+ .sha256) or directory against an external pin')
        cmd.add_argument('package', type=Path)
        cmd.add_argument('--lock', type=Path, required=True)
        cmd.add_argument('--pin', required=True)
        if op == 'rollback':
            cmd.add_argument('--from-lock', type=Path, required=True)
            cmd.add_argument('--from-pin', required=True)
    args = vars(parser.parse_args())
    try:
        if args.pop('cmd') in ('freeze', 'audit'):
            player_pin = args.pop('player_pin')
            if player_pin is not None and not re.fullmatch('[0-9a-f]{64}', player_pin):
                raise ValueError('Invalid P31 playerDigest')
            result = freeze(args.pop('root'), args.pop('out', None), args, player_pin)
        else:
            result = verify(**args)
    except base.READ_ERRORS as exc:
        result = dict(ok=False, errors=[dict(code=str(exc))])
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
