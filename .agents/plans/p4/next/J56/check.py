"""Build and replay J56 using only isolated copies and synthetic wardrobe records."""
import os
import json
from PIL import Image
from pathlib import Path
import subprocess
import tempfile
import sys
sys.dont_write_bytecode = True
from apply import ART, BASE, CODE, HERE, J49, NEXT, RT, TEMP, WORK, apply, code, read, require, sha

DATA = Path('D:/Unity/2022.3.62f3/Editor/Data')
MONO = DATA / 'MonoBleedingEdge'
J20 = '3409d79a8e1b8b51f514c0274d67498c539853b693d68e1675301ef90be05ef1'


def run(folder,*args):
    p = subprocess.run(args,cwd=folder, env=dict(os.environ,TEMP=str(folder),TMP=str(folder)),
                       stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=55)
    with (folder/'checks.log').open('ab') as log: log.write(p.stdout)
    print(p.stdout.decode('utf-8-sig',errors='replace'),end='',flush=True)
    p.check_returncode()


def sources(case, j20=False):
    root = case/'Project'
    if j20:
        src = next((d for d in sorted((TEMP/'p4-j20').glob('check-*'),reverse=True)
                    if (d/'assembled.sha256').exists() and sha((d/'assembled.sha256').read_bytes())==J20),None)
        require(src,'Missing frozen J20 check')
        files = {n:d for d,n in (s.split('  ',1) for s in (src/'assembled.sha256').read_text().splitlines())}
        source = src/'Project'
    else:
        files = J49['pinned']()
        source = BASE
    for name, digest in files.items():
        if not name.startswith(RT.as_posix()+'/') or not name.endswith(('.cs','.cs.meta')): continue
        out = root/name
        out.parent.mkdir(parents=True,exist_ok=True)
        data = (source/name).read_bytes()
        require(sha(data) == digest,name)
        out.write_bytes(data)
    require(len(list((root/RT).rglob('*.cs'))) == (157 if j20 else 152),'Missing Campaign files')
    return root


def compile_campaign(project, lab):
    rsp, = (BASE/'Library/Bee/artifacts').glob('*P.dag/DnfPixel.Campaign.rsp')
    refs = [s.replace('"Library/', f'"{BASE.as_posix()}/Library/') for s in rsp.read_text('utf-8-sig').splitlines()
            if s.startswith(('-r:', '-define:'))]
    inputs = [f'"{p.as_posix()}"' for p in sorted((project/RT).rglob('*.cs'))]
    args = ['-nologo','-nostdlib+','-target:library','-langversion:9.0','-nowarn:0649,0414',
            '-out:DnfPixel.Campaign.dll',*refs,*inputs]
    if lab: args.append('-define:DEVELOPMENT_BUILD')
    (project.parent/'compile.rsp').write_bytes('\n'.join(args).encode('utf-8-sig'))
    run(project.parent,DATA/'NetCoreRuntime/dotnet.exe', DATA/'DotNetSdkRoslyn/csc.dll','-noconfig','@compile.rsp')
    dll = (project.parent/'DnfPixel.Campaign.dll').read_bytes()
    for token in (b'ToggleLab',b'DrawWardrobeLab',b'TurnLab','动作检查'.encode('utf-16le')):
        require((token in dll) == lab,token)
    print('PASS Campaign',len(inputs),'files, lab symbols:',lab,flush=True)


def replay(project,lab):
    runtime = MONO/'bin/mono.exe'
    args = ['/nologo','/langversion:7.3','/r:System.Web.Extensions.dll','/nowarn:0649','/out:Replay.exe']
    if lab: args.append('/define:DEVELOPMENT_BUILD')
    run(project.parent,runtime,MONO/'lib/mono/4.5/csc.exe',*args,HERE/'Replay.cs',*sorted((project/CODE).glob('*.cs')))
    run(project.parent,runtime,'Replay.exe',project/'Assets/Resources',BASE/'Assets/Resources')


def samples(project):
    records, seen = [], set()
    for idx in (project/ART).rglob('index.json'):
        book = read(idx)
        role, lab = book['actor'], idx.parent.parent.name == 'lab'
        pages = [Image.open(idx.parent/f'page{i}.png').convert('RGBA') for i in range(len(book['pages']))]
        def digest(n):
            img = Image.new('RGBA',(256,192))
            if n!=-1:
                c = book['cells'][n-1]
                page = pages[c['page']]
                x,y = c['x'], page.height-c['y']-c['h']
                img.paste(page.crop((x,y,x+c['w'],y+c['h'])), (128+c['dx'],180-c['dy']-c['h']))
            return sha(img.tobytes())
        for clip in book['clips']:
            supplier = ('J47' if lab else 'J53' if clip['id']=='angled' else 'J58') if role=='swordsman' else (
                'J48' if lab or clip['id']=='angled' else 'J54')
            files = [NEXT/supplier/'index.json']
            if supplier=='J48': files.append(NEXT/supplier/'bridge.json')
            originals = {f['key']:f for p in files for f in read(p)['frames']}
            for frame in clip['frames']:
                if frame.get('sheet'): continue
                raw = originals[frame['key']]
                require(frame['behind']==raw.get('weaponBehind',False) and frame['grip']==raw['gripMain'],frame['key'])
                def layer(name, ids):
                    rel = supplier+'/'+name
                    key = rel, tuple(ids)
                    if key in seen: return
                    seen.add(key)
                    records.append(dict(role=role,layer=rel,hashes=[digest(i) for i in ids]))
                for part in ('body','hands'): layer(raw[part],frame[part])
                for i,visual in enumerate(book['weapons']): layer(raw['weapons'][visual]['image'],[frame['weapon'][i]])
                if role=='swordsman':
                    for i,sleeve in enumerate(('base','sleeve')):
                        for part in ('back','front'): layer(raw['sleeves'][sleeve][part],frame[part][i*6:i*6+6])
    return records


def pixels(project):
    records = samples(project)
    (project.parent/'layers.json').write_text(json.dumps(records),encoding='utf8')
    with subprocess.Popen(['node', HERE/'pixels.cjs'],cwd=project.parent, stdin=subprocess.PIPE) as p:
        for rec in records:
            with Image.open(NEXT / rec['layer']) as image:
                p.stdin.write(image.convert('RGBA').tobytes())
        p.stdin.close()
        require(p.wait(timeout=15)==0,'Pixel comparison')


def main():
    WORK.mkdir(exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix='verify-',dir=WORK))
    print('Case',case,flush=True)
    for lab in (False,True):
        project = sources(case / ('development' if lab else 'release'), lab)
        apply(project,lab)
        require((project/ART/'lab').exists()==lab,'Unexpected lab resources')
        if not lab:
            for p in (project/ART).rglob('index.json'):
                doc = read(p)
                require(len(doc['clips'])==5 and all('grip' not in f and 'sheet' not in f
                    for c in doc['clips'] for f in c['frames']),'Debug data in release')
        compile_campaign(project,lab)
        replay(project,lab)
        if lab: pixels(project)
        entries = sorted(p for p in project.rglob('*') if p.is_file())
        fingerprint = ''.join(f'{sha(p.read_bytes())}  {p.relative_to(project).as_posix()}\n' for p in entries).encode()
        (project.parent/'assembled.sha256').write_bytes(fingerprint)
        print('Assembled:',sha(fingerprint),flush=True)


if __name__=='__main__': main()
