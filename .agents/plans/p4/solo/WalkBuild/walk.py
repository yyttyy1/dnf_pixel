"""Build the five-view walking update from pinned offline inputs. Python 3.12+, Pillow."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent/'WinSword/Build'))
import build
import smoke
import package
from build import check, digest, manifest, output, worker

OUT = build.TMP/'p4-walkbuild'
BASE = build.TMP/'p4-ui-hub/sword-revtwq0e'
CACHE = build.TMP/'p4-win-sword/run-uzww46nv'
PIN = 'c86bbd6531145c14d6910fa43315ce944907832151519cd07de1a3731de943a6'
BASE_INPUTS = 'f7c5ecb42df49dbdbd2ebd76c76c845498d2f31fb37e663e6c91d27c6a1e590d'
WARM_INPUTS = 'fd268ea566b82a4f0af98d70d39bd99de6e6be6b0020931fdb1c145c48f1da15'
ART = HERE.parent/'WalkArt/overlay'
TOWN = 'Assets/Resources/P4/j51/town/'
build.OUT = OUT
scan = build.load(build.PLAYER/'Atlas/scan.py')


def rows(path):
    return {n:h for h,n in (line.split('  ',1) for line in path.read_text('utf8').splitlines())}


def warm(case):
    """Use a private artifact cache, never the previous Bee dependency graph or process locks."""
    check(case.resolve() == case and not case.exists(), case)
    case.mkdir(parents=True)
    shutil.copyfile(CACHE/'packages.json',case/'packages.json')
    shutil.copytree(CACHE/'pkgs',case/'pkgs')
    shutil.copytree(CACHE/'Project/Library',case/'Library',ignore=shutil.ignore_patterns(
        'Bee','TempArtifacts','ilpp.pid','ArtifactDB-lock','SourceAssetDB-lock','LastBuild.buildreport'))
    build.prepare(BASE,PIN,case.name)
    manifest(case/'Project',case/'base.sha256')


def prepare(case):
    project = case/'Project'
    check(digest(case/'base.sha256') == BASE_INPUTS and digest(case/'hub-candidate.sha256') == PIN,'Base drift')
    check((case/'Library').is_dir() and not (project/'Library').exists(),case)
    pkgs = {p.relative_to(CACHE/'pkgs') for p in (CACHE/'pkgs').rglob('*') if p.is_file()}
    check(len(pkgs)==6443 and pkgs == {p.relative_to(case/'pkgs') for p in (case/'pkgs').rglob('*') if p.is_file()},'Packages')
    for p in pkgs:
        check(digest(CACHE/'pkgs'/p) == digest(case/'pkgs'/p),p)
    print('Offline packages verified:',len(pkgs),flush=True)
    # Same importer output as the original five-view player. Only textureShape 2 -> 1 (2D).
    files = rows(case/'base.sha256')
    converted = {}
    for name in files:
        if name.startswith('Assets/Resources/P4/') and name.endswith('.png.meta'):
            p = project/name
            value = p.read_bytes().replace(b'textureShape: 2',b'textureShape: 1')
            check(value == (CACHE/'Project'/name).read_bytes(),name)
            converted[name] = value
    check(len(converted)==174,'Texture import count')
    lock = 'Packages/packages-lock.json'
    converted[lock] = (CACHE/'Project'/lock).read_bytes()
    deps = json.loads(converted[lock])['dependencies']
    check({k:v['version'] for k,v in deps.items()} == json.loads((case/'packages.json').read_bytes())['dependencies'],lock)
    for name,value in converted.items():
        (project/name).write_bytes(value)
        files[name] = digest(project/name)
    manifest(project,case/'warm.sha256')
    check(rows(case/'warm.sha256') == files,'Unexpected project drift')
    # The previous package manager and compiler entries may contain absolute paths.
    for name in ('PackageManager','ScriptAssemblies'):
        src = case/'Library'/name
        check(src.resolve() == src and src.is_relative_to(case),src)
        src.rename(case/('unused-'+name))
    (case/'Library').rename(project/'Library')
    print('Ready for overlays',case,flush=True)


def inspect_art():
    check(ART.resolve(strict=True)==ART,ART)
    changes = {}
    for f in ART.rglob('*'):
        check(f.resolve() == f and not f.is_junction() and not f.is_symlink(),f)
        if f.is_file():
            n = f.relative_to(ART).as_posix()
            check(re.fullmatch(TOWN+r'(?:page[0-5]\.png|index\.json)',n),n)
            changes[n] = digest(f)
    check(TOWN+'index.json' in changes and len(changes)>1,'No walking atlas')
    pin = hashlib.sha256(package.RELEASE.manifest(changes)).hexdigest()
    print('Overlay',pin,changes,flush=True)
    return pin,changes


def validate_art(project):
    base = json.loads((BASE/'Project'/TOWN/'index.json').read_bytes())
    data = json.loads((project/TOWN/'index.json').read_bytes())
    for k in ('actor','tones','weapons'):
        check(base[k]==data[k],k)
    check(len(data['pages'])==6 and len(data['clips'])==1 and data['clips'][0]['id']=='town',TOWN)
    frames = data['clips'][0]['frames']
    check([f.get('ms') for f in frames]==[f.get('ms') for f in base['clips'][0]['frames']],'Animation timing drift')
    for old,new in zip(base['clips'][0]['frames'],frames):
        check(old.keys()==new.keys(),'Missing animation layer')
        if not old:
            continue
        for key in ('body','hands','weapon','front','back'):
            check(len(old[key])==len(new[key]) and all(j==-1 or 1<=j<=len(data['cells']) for j in new[key]),key)
    for i,page in enumerate(data['pages']):
        with Image.open(project/TOWN/f'page{i}.png') as im:
            check(im.size==(page['w'],page['h']) and max(im.size)<=2048 and im.mode=='RGBA',page)
            im.verify()
    for c in data['cells']:
        check(0<=c['page']<6,c)
        page = data['pages'][c['page']]
        check(0<=c['x']<c['x']+c['w']<=page['w'] and 0<=c['y']<c['y']+c['h']<=page['h'],c)
    print(len(frames),'slots, timing preserved;',len(data['cells']),'cells in bounds',flush=True)


def inputs(case):
    project = case/'Project'
    return {p.relative_to(project).as_posix():digest(p) for d in ('Assets','Config','Packages','ProjectSettings','Tools')
            for p in (project/d).rglob('*') if p.is_file()}


def assemble(case, approved):
    pin,changes = inspect_art()
    check(approved==pin,'Review changed')
    check(digest(case/'base.sha256')==BASE_INPUTS and digest(case/'warm.sha256')==WARM_INPUTS,'Base mismatch')
    project = case/'Project'
    check(not (case/'inputs.sha256').exists() and not (project/'Builds').exists(),'Fresh case required')
    expected = rows(case/'warm.sha256')
    for name in changes:
        dest = project/name
        check(name in expected and dest.resolve()==dest,dest)
        shutil.copyfile(ART/name,dest)
    expected.update(changes)
    check(inputs(case)==expected,'Non-art changes')
    check(all(digest(CACHE/'Project'/n)==h for n,h in expected.items() if n.endswith('.cs')),'Production code changed')
    print(sum(n.endswith('.cs') for n in expected),'original C# files match',flush=True)
    validate_art(project)
    build.full.source(project)
    (case/'inputs.sha256').write_bytes(package.RELEASE.manifest(expected))
    (case/'walk.sha256').write_bytes(package.RELEASE.manifest(changes))
    print('Inputs',digest(case/'inputs.sha256'),flush=True)


def verify_atlas(case):
    data = output(case)/'Campaign_Data'
    resources = scan.objects(data/'resources.assets')
    keys = scan.resource_map(scan.objects(data/'globalgamemanagers'))
    folder = case/'Project'/TOWN
    tid,body = resources[keys['p4/j51/town/index']]
    name,i = scan.text(body,0)
    length = scan.u32(body,i)
    check(tid==49 and name=='index' and body[i+4:i+4+length]==(folder/'index.json').read_bytes(),'Index differs')
    with (data/'resources.assets.resS').open('rb') as stream:
        for k in range(6):
            tid,body = resources[keys[f'p4/j51/town/page{k}']]
            name,i = scan.text(body,0)
            w,h,_,_,fmt,_ = struct.unpack_from('<6I',body,i+8)
            start,size = struct.unpack_from('<QI',body,i+96)
            check(tid==28 and fmt==4 and name==f'page{k}',name)
            stream.seek(start)
            with Image.open(folder/(name+'.png')) as im:
                check((w,h)==im.size and stream.read(size)==im.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes(),name)
    print('Player index and all six raw RGBA textures match',flush=True)


def il(path):
    tools = worker.UNITY.parent/'Data/MonoBleedingEdge'
    result = subprocess.run([tools/'bin/mono.exe',tools/'lib/mono/4.5/ikdasm.exe',path],check=True,
                            capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    check(b'.method ' in result.stdout and result.stdout.count(b'// MVID: {')==1,path)
    body = re.sub(rb'(?m)^// MVID: \{[A-Fa-f0-9-]+\}',b'',result.stdout)
    # The PDB path changes with the case directory. Compare relocated static data by relative RVA;
    # keep every field, its offset in the data section, and every initializer byte in the comparison.
    labels = rb'(?m)(^\.data cil |^  \.field [^\r\n]+ at )I_([A-F0-9]{8})\b'
    rvas = [int(m[2],16) for m in re.finditer(labels,body)]
    start = min(rvas,default=0)
    return re.sub(labels,lambda m:m[1]+b'I_%08X'%(int(m[2],16)-start),body),start


def verify_code(case):
    reports = {}
    for dll in ('DnfPixel.Campaign.dll','DnfPixel.Characters.dll','Assembly-CSharp.dll'):
        rel = 'Campaign_Data/Managed/'+dll
        before,after = output(CACHE)/rel,output(case)/rel
        check(digest(before)==rows(CACHE/'raw.sha256')[rel],dll)
        record = {'before':digest(before),'after':digest(after)}
        if record['before'] != record['after']:
            (old,base),(new,current) = il(before),il(after)
            check(old==new,'Production IL changed: '+dll)
            record['il_relative_data_excluding_mvid'] = hashlib.sha256(new).hexdigest()
            record['data_rva_delta'] = current-base
        reports[dll] = record
    (case/'code.json').write_text(json.dumps(reports,indent=2),encoding='utf8')
    print('Original production code verified:',reports,flush=True)


def compile_player(case):
    project = case/'Project'
    worker.process(project,worker.UNITY,['-quit','-disable-assembly-updater','-projectPath',project,
        '-executeMethod','BuildCampaign.Build','-disablePackageManagerTraces','-noanalytics',
        '-disableManagedDebugger','-disableUnityConnect','-disableUpdateCheck','-silent-crashes'],case/'offline.log',3600)
    build.ready(case)
    manifest(output(case),case/'raw.sha256')
    print('Hand off to QA:',case,flush=True)


def validate_player(case):
    build.ready(case)
    check(inputs(case)==rows(case/'inputs.sha256'),'Post-build inputs changed')
    build.full.player(case,scan)
    smoke.textures(case)
    verify_atlas(case)
    verify_code(case)
    (case/'validated.json').write_text(json.dumps({n:digest(case/n) for n in
        ('raw.sha256','walk.sha256','inputs.sha256','offline.log','code.json')},indent=2),encoding='utf8')


def qa_smoke(case, native):
    check(native.resolve(strict=True)==native and native.parent==build.TMP/'p4-walkqa',native)
    source = json.loads((native/'inputs.json').read_bytes())
    record = json.loads((native/'record.json').read_bytes())
    check(source['source']==case.name and source['raw']==digest(case/'raw.sha256') and
          all(record[k]==v for k,v in source.items()) and len(record['times'])>30,'QA evidence mismatch')
    for name,sha in rows(case/'raw.sha256').items():
        if 'DoNotShip' in name:
            continue
        other = native/'Player'/name
        if name in ('Campaign_Data/globalgamemanagers','Campaign_Data/app.info'):
            expected = (output(case)/name).read_bytes().replace(b'SwordJourney',source['identity'].encode())
            check(other.read_bytes()==expected,name)
        else:
            check(digest(other)==sha,name)
    log = native/'native.log'
    text = log.read_text(encoding='utf8',errors='replace')
    check(all(s in text for s in ('Direct3D 11','M4 campaign ready:','Town v02 ready:')) and
          'Exception' not in text and 'ERROR' not in text,log)
    for f in ('native.log','inputs.json','record.json'):
        shutil.copyfile(native/f,case/('qa-'+f))
    data = {'log':'qa-native.log','sha':digest(log),'raw':source['raw'],'record':digest(native/'record.json')}
    (case/'smoke.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    print('D3D11 production player and QA recording match',native,flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('prepare','inspect','build','verify','publish'))
    cli.add_argument('run')
    cli.add_argument('--approved',help='SHA-256 of the approved art manifest')
    cli.add_argument('--qa',type=Path,help='Verified native WalkQA run directory')
    opts = cli.parse_args()
    case = OUT/opts.run
    check(case.parent==OUT and case.resolve()==case and case.name.startswith('run-'),case)
    if opts.action=='prepare':
        warm(case)
        prepare(case)
    elif opts.action=='inspect':
        inspect_art()
    elif opts.action=='build':
        assemble(case,opts.approved)
        compile_player(case)
        validate_player(case)
    elif opts.action=='verify':
        validate_player(case)
    else:
        evidence = json.loads((case/'validated.json').read_bytes())
        check(all(digest(case/n)==h for n,h in evidence.items()),'Validation changed')
        check(digest(case/'walk.sha256')==opts.approved,'Unexpected art revision')
        qa_smoke(case,opts.qa.resolve())
        package.pack(case,'五景-剑士比例修正',True)


if __name__=='__main__':
    main()
