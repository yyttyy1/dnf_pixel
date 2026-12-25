"""Build a fresh, standalone Windows candidate from the frozen sound integration."""
import hashlib, json, os, re, subprocess, sys, wave
from pathlib import Path

ROOT = Path('D:/dnf/.agents')
HERE = ROOT/'plans/m4/sound-win64'
BASE = ROOT/'tmp/m4-sound-integration/run-hdz4rz50'
WORK = ROOT/'tmp/m4-sound-win64'
PROJECT = WORK/'Project'
PLAYER = WORK/'Player'
DATA = Path('D:/Unity/2022.3.62f3/Editor/Data')
SHA = '96c6b6b6b2ea171b5f19d86611ab25f494d43a739d3d9e962d9286bc0f2c49d2'
EVIDENCE = 'fa48a48c02ea9edd2f3cf09e405aeac85b0696af40bf66603c0a91434c2e7d43'
PRODUCT = 'DuskTownAudioHdz4rz50'

def check(ok,msg):
    if not ok: raise ValueError(msg)

def clean(p):
    check(p.resolve()==p and not (p.is_file() and p.stat().st_nlink!=1),f'Linked path {p}')
    return p

def save(p,raw):
    check(p.is_relative_to(WORK) or p.parent==HERE,p)
    clean(p).parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f: f.write(raw if isinstance(raw,bytes) else raw.encode())

def digest(p): return hashlib.sha256(clean(p).read_bytes()).hexdigest()
def index(p): return {q.relative_to(p).as_posix():digest(q) for q in sorted(clean(p).rglob('*')) if clean(q).is_file()}

def frozen():
    check(digest(BASE/'inputs.json')==SHA and digest(BASE/'verification.json')==EVIDENCE,'Evidence drift')
    inputs=json.loads((BASE/'inputs.json').read_bytes())['files']
    check(len(inputs)==419 and index(BASE/'Project')==inputs,'Frozen project drift')
    return inputs

def env(folder=WORK):
    proxy='http://127.0.0.1:9'
    return dict(os.environ,TEMP=str(folder),TMP=str(folder),HTTP_PROXY=proxy,HTTPS_PROXY=proxy,ALL_PROXY=proxy,
                NO_PROXY='127.0.0.1,localhost',DOTNET_PROCESSOR_COUNT='2',DOTNET_CLI_TELEMETRY_OPTOUT='1',
                M4_PRIVATE_OUTPUT=str(WORK),UNITY_NOPROXY='127.0.0.1,localhost')

def idle():
    cmd='Get-Process -ErrorAction Stop | Where-Object ProcessName -Match "^(Unity|UnityShaderCompiler|UnityPackageManager|bee_backend|il2cpp|UnityLinker|Campaign)$" | Select-Object -ExpandProperty ProcessName'
    result=subprocess.run(['pwsh','-NoProfile','-NonInteractive','-Command',cmd],check=True,capture_output=True)
    check(not result.stdout.strip(),f'Other build/player active: {result.stdout!r}')

def audio(p):
    rows={}
    for path in sorted((p/'Assets/Resources/CampaignSounds').glob('*.wav')):
        with wave.open(str(path),'rb') as wav:
            check(wav.getframerate()==48000 and wav.getsampwidth()==2,path)
            ch=wav.getnchannels(); n=wav.getnframes()
            check(ch==(2 if path.stem in ('town','field','boss') else 1) and n>0,path)
            rows[path.stem]=[ch,n]
    check(len(rows)==47 and sum(c==2 for c,n in rows.values())==3,'Audio count')
    return rows

def builder():
    src=(BASE/'Project/Assets/Editor/BuildCampaign.cs').read_text('utf8')
    for a,b in [('m4-play-world-join','m4-sound-win64'),('isolated play-world-join','isolated sound-win64'),('DuskTownWorldJoin',PRODUCT)]:
        check(src.count(a)==1,a)
        src=src.replace(a,b)
    calls='\n'.join(f'        Audio("{k}", {v[0]}, {v[1]});' for k,v in audio(PROJECT).items())
    src=src.replace('        string output =',calls+'\n        string output =')
    return src.replace('    public static void Build()', '''    static void Audio(string id, int channels, int frames)
    {
        var path = "Assets/Resources/CampaignSounds/" + id + ".wav";
        var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
        if (!clip || clip.frequency != 48000 || clip.channels != channels || clip.samples != frames)
            throw new InvalidOperationException("Unexpected import: " + path);
        Debug.Log("M4 imported: " + id + " " + clip.channels + " " + clip.samples + " " + clip.frequency);
    }

    public static void Build()''')

def stage():
    check(Path(__file__).resolve().parent==clean(HERE) and not os.path.lexists(clean(WORK)), 'Use fresh directory only')
    idle()
    files=frozen()
    for k in files:
        check(k.split('/')[0] in ('Assets','Packages','ProjectSettings'),k)
        if k.endswith('.cs'):
            text=(BASE/'Project'/k).read_text('utf8')
            check(not re.search(r'\bGM\b|[a-z]Gm\b|Gm[A-Z]|DEVELOPMENT_BUILD|PlayerPrefs|System\.Net|UnityWebRequest|OpenURL|DllImport|persistentDataPath',text),k)
    deps=json.loads((BASE/'Project/Packages/manifest.json').read_bytes())['dependencies']
    for name,ver in deps.items():
        manifest=DATA/'Resources/PackageManager/BuiltInPackages'/name/'package.json'
        check(json.loads(manifest.read_bytes())['version']==ver,name)
    check('m_Enabled: 1' not in (BASE/'Project/ProjectSettings/UnityConnectSettings.asset').read_text(), 'Online services')
    WORK.mkdir()
    for k in files:
        if k!='Assets/Editor/BuildCampaign.cs': save(PROJECT/k,(BASE/'Project'/k).read_bytes())
    save(PROJECT/'Assets/Editor/BuildCampaign.cs',builder())
    staged=index(PROJECT)
    check(staged.keys()==files.keys() and [k for k,v in staged.items() if files[k]!=v]==['Assets/Editor/BuildCampaign.cs'],'Runtime changed')
    save(WORK/'inputs.json',json.dumps(dict(frozen=SHA,files=staged,clips=audio(PROJECT)),indent=2))
    print('PASS staged',len(files),'inputs; editor-only diff; checked built-in dependencies')

def build():
    idle()
    check(not os.path.lexists(clean(PLAYER)) and not (PROJECT/'Temp/UnityLockfile').exists(),'Output exists or Unity lock')
    files=frozen()
    check(clean(PROJECT/'Assets/Editor/BuildCampaign.cs').read_text('utf8')==builder(),'Builder drift')
    files['Assets/Editor/BuildCampaign.cs']=digest(PROJECT/'Assets/Editor/BuildCampaign.cs')
    check(index(PROJECT)==files==json.loads(clean(WORK/'inputs.json').read_bytes())['files'],'Input drift')
    log=clean(WORK/'build.log')
    check(not log.exists(),'Existing build log')
    si=subprocess.STARTUPINFO(); si.dwFlags|=subprocess.STARTF_USESHOWWINDOW; si.wShowWindow=subprocess.SW_HIDE
    subprocess.run([DATA.parent/'Unity.exe','-batchmode','-nographics','-noUpm','-job-worker-count','2',
                    '-projectPath',PROJECT,'-logFile',log,'-executeMethod','BuildCampaign.Build','-quit'],
                   cwd=PROJECT,env=env(),startupinfo=si,timeout=450,check=True)
    text=log.read_text('utf8',errors='replace')
    check('M4 player ready:' in text and text.count('M4 imported: ')==47 and (PLAYER/'Campaign.exe').is_file(),'Missing output')
    print('PASS Unity standalone',PLAYER/'Campaign.exe')

if __name__=='__main__':
    {'stage':stage,'build':build}[sys.argv[1]]()
