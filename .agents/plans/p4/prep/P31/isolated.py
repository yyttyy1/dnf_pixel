"""Prepare a pinned, fresh Unity source tree. Never open Unity, update a package or edit the input."""
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-prep-p31'
J16 = TMP / 'p4-j16/Project'
DATA = Path('D:/Unity/2022.3.62f3/Editor/Data')
MONO = DATA / 'MonoBleedingEdge'
ROOTS = ('Assets', 'Config', 'Packages', 'ProjectSettings', 'Tools')
MCP = 'com.coplaydev.unity-mcp'
DIRECT_DEV = {MCP, 'com.unity.collab-proxy', 'com.unity.ide.rider', 'com.unity.ide.visualstudio',
              'com.unity.test-framework'}
RUNTIME = {'com.unity.modules.' + k for k in ('imageconversion', 'screencapture', 'physics2d', 'physics', 'unitywebrequest')}
DEV = re.compile(r'coplaydev|MCPForUnity|Newtonsoft\.Json|unity-mcp|com\.unity\.ide\.|com\.unity\.collab-proxy', re.I)
BAD_DEFINE = re.compile(r'\b(?:DEVELOPMENT_BUILD|UNITY_INCLUDE_TESTS|UNITY_EDITOR|DEBUG|GM|DNFPIXEL_GM)\b')
UNITY = '2022.3.62f3'


def need(value, reason):
    if not value:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def manifest(files):
    return ''.join(f'{files[n]}  {n}\n' for n in sorted(files)).encode()


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + '\n').encode()


def read(path):
    return json.loads(path.read_text('utf-8-sig'))


def plain(path):
    info = path.lstat()
    need(not getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT and
         (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)), f'Special path: {path}')
    return path


def local(path):
    need(not str(path).startswith(('\\\\', '//')), 'Local paths only')
    path = Path(os.path.abspath(path))
    need(path.is_relative_to(TMP), 'Expected an input under .agents/tmp')
    for parent in (TMP, *reversed([p for p in path.parents if p.is_relative_to(TMP)]), path):
        plain(parent)
    return path


def fresh(prefix):
    WORK.mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(dir=local(WORK), prefix=prefix))


def tree(root, roots=()):
    seen = set()
    def visit(folder):
        for p in sorted(plain(folder).iterdir()):
            key = p.relative_to(root).as_posix()
            need(key.casefold() not in seen and p.name == p.name.rstrip('. '), f'Ambiguous path: {key}')
            seen.add(key.casefold())
            if plain(p).is_dir():
                yield from visit(p)
            else:
                yield key
    return {p: digest(root/p) for sub in roots or ('',) for p in visit(root/sub)}


def command(folder, *args):
    process = subprocess.run(args, cwd=folder, env=dict(os.environ, TEMP=str(folder), TMP=str(folder)),
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=55)
    with (folder/'compiler.log').open('ab') as log:
        log.write(process.stdout)
    need(not process.returncode, process.stdout.decode('utf-8-sig', 'replace')[:1800])
    return process.stdout.decode('utf-8-sig')


def packages(source):
    m = read(source/'Packages/manifest.json')
    old = read(source/'Packages/packages-lock.json')['dependencies']
    deps = m['dependencies']
    need(set(m) == {'dependencies'}, 'Review nonstandard package resolution first')
    need(deps.get(MCP) == 'file:' + MCP and old[MCP]['source'] == 'embedded' and
         read(source/'Packages'/MCP/'package.json')['dependencies'] == old[MCP]['dependencies'], 'Changed MCP layout')
    for name in DIRECT_DEV:
        deps.pop(name, None)
    # TownCanvas.LoadImage, old M1–M3 ScreenCapture and Physics2D must not depend on the editor extension.
    for name in RUNTIME:
        need(old[name]['source'] == 'builtin', name)
        deps[name] = old[name]['version']
    m['dependencies'] = dict(sorted(deps.items()))
    pending = collections.deque((key, 0) for key in deps)
    live = {}
    while pending:
        key, depth = pending.popleft()
        if key in live:
            continue
        need(key in old and key.startswith('com.unity.') and not DEV.search(key), f'Unresolved / dev package: {key}')
        node = dict(old[key], depth=depth)
        need(node['source'] == 'builtin' or (node['source'] == 'registry' and
             node['url'] == 'https://packages.unity.com'), 'Unexpected package source: ' + key)
        need(not any(str(v).startswith(('file:', 'git:', 'http:','https:')) for v in node['dependencies'].values()), key)
        need(depth or node['version'] == deps[key], 'Manifest/lock mismatch: ' + key)
        live[key] = node
        pending.extend((child, depth + 1) for child in node['dependencies'])
    # Preserve the transitive Collections -> test-framework -> NUnit edge in the editor, never a Player DLL.
    lock = {'dependencies': {k:live[k] for k in old if k in live}}
    return {'Packages/manifest.json': json_bytes(m), 'Packages/packages-lock.json': json_bytes(lock)}, sorted(old.keys() - live.keys())


def references(source, names):
    prefix = f'Packages/{MCP}/'
    removed = set()
    for path in names:
        if path.startswith(prefix) and path.endswith('.meta'):
            removed.update(re.findall(rb'(?m)^guid: ([0-9a-f]{32})', (source/path).read_bytes()))
    for path in names:
        if path.startswith('Packages/'):
            need(path in ('Packages/manifest.json', 'Packages/packages-lock.json') or path.startswith(prefix),
                 'Unexpected embedded package: ' + path)
            continue
        if not path.startswith(('Assets/', 'ProjectSettings/')):
            continue
        ext = Path(path).suffix.lower()
        need(ext not in ('.dll', '.rsp', '.asmref', '.exe', '.so', '.aar'), 'Review new dependency: ' + path)
        need(not re.search(r'/(?:lab|gm|debug|testdata|fixtures)(?:/|\.meta$)', path, re.I), 'Development asset: ' + path)
        if ext in ('.wav', '.png', '.aseprite'):
            continue
        data = (source/path).read_bytes()
        need(not DEV.search(data.decode('utf-8', 'ignore')), 'Development reference: ' + path)
        need(not removed.intersection(re.findall(rb'(?i)[a-f0-9]{32}', data.lower())), 'Removed GUID: ' + path)
        if path.startswith('Assets/Resources/P4/') and path.endswith('/index.json'):
            need(not re.search(rb'"(?:grip|gripMain|gripOff|sheet)"\s*:', data), 'Debug atlas: ' + path)
    settings = (source/'ProjectSettings/ProjectSettings.asset').read_text('utf8')
    need(not BAD_DEFINE.search(settings), 'Development scripting define')
    need((source/'ProjectSettings/ProjectVersion.txt').read_text().splitlines()[0] == 'm_EditorVersion: ' + UNITY,
         'Review new Editor version')
    return len(removed)


def editor_patch(source):
    path = 'Assets/Editor/BuildCampaign.cs'
    original = (source/path).read_bytes()
    # Extract the existing checks verbatim so the new build follows the regular audio import gate.
    start = original.index(b'        Audio("')
    end = original.index(b'        var report = BuildPipeline.BuildPlayer', start)
    body = original[start:end]
    need(body.count(b'Audio("') == 47 and all(s.strip().startswith(b'Audio("') for s in body.splitlines()),
         'Review changed audio validation')
    adjusted = original[:start] + b'        P31ValidateAudio();\n' + original[end:]
    method = b'    public static void P31ValidateAudio()\n    {\n' + body + b'    }\n}\n'
    return {path: adjusted[:adjusted.rindex(b'}')] + method,
            'Assets/Editor/P31Build.cs': (HERE/'P31Build.cs').read_bytes(),
            'Assets/Editor/P31Build.cs.meta': b'fileFormatVersion: 2\nguid: 65bf48faa50d4c09b0653164461e6b4c\n'}


def compile_offline(run, project):
    out = run/'offline'
    out.mkdir()
    groups = {'DnfPixel.Characters': [], 'DnfPixel.Campaign': [], 'Assembly-CSharp': [], 'Assembly-CSharp-Editor': []}
    definitions = {}
    for p in (project/'Assets').rglob('*.asmdef'):
        item = read(p)
        definitions[p.parent] = item['name']
        expected = {'DnfPixel.Campaign': ['DnfPixel.Characters'], 'DnfPixel.Characters': []}
        need(item['name'] in expected and item.get('references', []) == expected[item['name']], 'Review asmdef: ' + p.name)
    for p in sorted((project/'Assets').rglob('*.cs')):
        group = next((definitions[parent] for parent in p.parents if parent in definitions),
                     'Assembly-CSharp-Editor' if 'Editor' in p.parts else 'Assembly-CSharp')
        groups[group].append(p)
    result = {}
    for name, sources in groups.items():
        is_editor = name.endswith('-Editor')
        mode = 'E' if is_editor else 'P'
        rsp, = (J16/'Library/Bee/artifacts').glob(f'*{mode}.dag/{name}.rsp')
        args = ['-nologo','-nostdlib+','-target:library','-langversion:9.0','-nowarn:0649,0414', f'-out:{name}.dll']
        for line in rsp.read_text('utf-8-sig').splitlines():
            if line.startswith('-define:'):
                need(is_editor or not BAD_DEFINE.search(line), 'Development player symbol: ' + line)
                args.append(line)
            if not line.startswith('-r:'):
                continue
            ref = Path(line[3:].strip('"'))
            # Only the retained UI package is required outside the Editor's own reference sets.
            if not ref.is_absolute():
                own = ref.name.removesuffix('.ref.dll')
                if own in groups:
                    ref = out/(own+'.dll')
                elif own == 'UnityEngine.UI':
                    ref = J16/ref
                else:
                    continue
            need(ref.is_file() and not DEV.search(ref.name), 'Unexpected reference: ' + str(ref))
            args.append(f'-r:"{ref.as_posix()}"')
        args.extend(f'"{path.as_posix()}"' for path in sources)
        cmd = out/(name + '.rsp')
        cmd.write_bytes('\n'.join(args).encode('utf-8-sig'))
        command(out, DATA/'NetCoreRuntime/dotnet.exe', DATA/'DotNetSdkRoslyn/csc.dll', '-noconfig', '@'+cmd.name)
        if not is_editor:
            dll = (out/(name+'.dll')).read_bytes()
            for symbol in ('ToggleLab','DrawWardrobeLab','TurnLab','CampaignGm','GmHud','MCPForUnity'):
                need(symbol.encode() not in dll, 'Unexpected player symbol: ' + symbol)
        result[name] = {'files':len(sources), 'J16_rsp':digest(rsp)}
    return result


def prepare(source, pin):
    source = local(source)
    original = tree(source, ROOTS)
    need(sha(manifest(original)) == pin, 'Source manifest mismatch')
    guids = references(source, original)
    changed, removed = packages(source)
    changed.update(editor_patch(source))
    run = fresh('run-')
    print('Workspace:', run, flush=True)
    dest = run/'Project'
    expected = {k:v for k,v in original.items() if not k.startswith(f'Packages/{MCP}/')}
    expected.update({k:sha(v) for k,v in changed.items()})
    for key in expected:
        target = dest/key
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as f:
            f.write(changed[key] if key in changed else (source/key).read_bytes())
    need(tree(dest, ROOTS) == expected, 'Copy mismatch')
    compile_result = compile_offline(run, dest)
    need(tree(source, ROOTS) == original and tree(dest, ROOTS) == expected, 'Source or prepared tree changed')
    (run/'source.sha256').write_bytes(manifest(original))
    (run/'prepared.sha256').write_bytes(manifest(expected))
    report = dict(source=pin, inputs=len(original), prepared=digest(run/'prepared.sha256'), outputs=len(expected),
                  rules=expected['Assets/Data/Campaign.json'], removed=removed, removedGUIDs=guids,
                  builtinDirect=sorted(RUNTIME), offline=compile_result, unity='NOT_RUN')
    (run/'prepare.json').write_bytes(json_bytes(report))
    return run, report
