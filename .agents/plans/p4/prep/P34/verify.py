"""Compile both J26 variants in temporary copies with P33+P34 and run the offline harness."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from PIL import Image
sys.dont_write_bytecode = True
from apply import HERE, WORK, RT, apply

SDK = Path(os.environ['ProgramFiles'])/'dotnet'
CSC = max((SDK/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
P33 = HERE.parent/'P33/Runtime'
P35 = HERE.parent/'P35/Mods'
HOME = WORK/'p4-prep-p34'


def compile_cs(directory, lines):
    (directory/'compile.rsp').write_text('\n'.join(lines)+'\n','utf8')
    subprocess.run(['dotnet',CSC,'/noconfig','@compile.rsp'],cwd=directory,check=True)


def variant(dest,development):
    source = WORK/'p4-j26'
    if not development: source /= 'release'
    lock = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e' if development else \
           '951819aa3da2fcd8b80f8c0e5279ad5de135cb62fddb27dca48c2ba01bfdb4b6'
    manifest = (source/'candidate.sha256').read_bytes()
    assert hashlib.sha256(manifest).hexdigest()==lock
    project = dest/'Project'
    shutil.copytree(source/'Project',project)
    for row in manifest.decode('utf8').splitlines():
        digest,name = row.split('  ',1)
        assert hashlib.sha256((project/name).read_bytes()).hexdigest()==digest,name
    shutil.copytree(P33,project/RT,dirs_exist_ok=True)
    apply(project)
    opts = (source/'compile.rsp').read_text('utf-8-sig').splitlines()
    lines = [line for line in opts if not line.startswith('"')]
    assert '-out:DnfPixel.Campaign.dll' in lines and ('-define:DEVELOPMENT_BUILD' in lines)==development
    cs = sorted((project/RT).rglob('*.cs'))
    compile_cs(dest,lines+['"'+p.as_posix()+'"' for p in cs])
    dll = (dest/'DnfPixel.Campaign.dll').read_bytes()
    assert (b'DrawWardrobeLab' in dll)==development and '皮肤 Mod'.encode('utf-16-le') in dll
    print('compiled',dest.name,len(cs),'files',hashlib.sha256(dll).hexdigest(),flush=True)
    return project


def probe(project):
    d = Path(tempfile.mkdtemp(prefix='probe-',dir=project.parent))
    refs = max((SDK/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    lines = ['-nologo','-nostdlib+','-langversion:latest','-target:exe','-out:Probe.dll','-nowarn:0649,0414']
    lines += ['-r:"'+p.as_posix()+'"' for p in sorted(refs.glob('*.dll'))]
    src = project/RT
    files = [HERE/'Probe.cs',src/'Progression/SaveJson.cs']
    files += sorted((src/'Features/wardrobe').glob('*.cs'))
    files += [src/'Features'/f for f in ['j50/WornAppearance.cs','j50/WornBook.cs','j50/LayeredHeroSprites.cs','j51/WornActions.cs']]
    compile_cs(d,lines+['"'+f.as_posix()+'"' for f in files])
    (d/'Probe.runtimeconfig.json').write_text(json.dumps({'runtimeOptions':{'tfm':'net8.0',
        'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}),'utf8')
    local = d/'isolated'
    shutil.copytree(P35,local/'Mods')
    subprocess.run(['dotnet','Probe.dll',project/'Assets/Resources',local],cwd=d,check=True)
    pixels(project,local)
    return local


def pixels(project,local):
    base=project/'Assets/Resources/P4/j56/swordsman'
    data=json.loads((base/'index.json').read_bytes())
    page=Image.open(base/'page0.png').convert('RGBA')
    bodies=[]
    for i in data['clips'][0]['frames'][0]['body']:
        c=data['cells'][i-1]
        x,y=c['x'],page.height-c['h']-c['y']
        bodies.append(page.crop((x,y,x+c['w'],y+c['h'])))
    folder=local/'Mods/Skins/ember-maple'
    spec=json.loads(next(folder.glob('*.json')).read_bytes())
    palette={bytes.fromhex(pair['from']):bytes.fromhex(pair['to']) for pair in spec['colors']}
    patch=Image.open(folder/'angled-5.png').convert('RGBA')
    tile=Image.frombytes('RGBA',patch.size,(local/'tile.rgba').read_bytes()).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    hits=skin=0
    for y in range(patch.height):
        for x in range(patch.width):
            src=[v.getpixel((x,y)) for v in bodies]
            r,g,b,a=src[0]
            if len(set(src))!=1: skin+=1
            out=(0,0,0,0)
            if len(set(src))==1 and a==255 and b-r>=22 and b-g>=10 and y*100>=patch.height*57:
                old=bytes([r,g,b]); png=patch.getpixel((x,y))
                rgb=bytes(png[:3]) if png[3] else palette.get(old,old)
                if rgb!=old: out=(*rgb,255); hits+=1
            assert tile.getpixel((x,y))==out,(x,y,out)
    assert skin and hits
    print('PASS sword #5 overlay vs original 6 cutouts:',hits,'edits;',skin,'tone pixels preserved')


if __name__ == '__main__':
    HOME.mkdir(parents=True,exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='run-',dir=HOME))
    print(run,flush=True)
    dev = variant(run/'development',True)
    rel = variant(run/'release',False)
    for path in (dev/'Assets/Resources/P4').glob('cloth-*'):
        assert path.read_bytes()==(rel/path.relative_to(dev)).read_bytes(),path
    print('identical P34 resource bytes in both variants',flush=True)
    probe(rel)
