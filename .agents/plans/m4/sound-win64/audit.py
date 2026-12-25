"""Check the actual player, freeze its manifest and gate smoke tests."""
from build import *
import struct

DLL='Campaign_Data/Managed/Assembly-CSharp.dll'
SOURCE='3338dba68f32945facfbc02ca76c8fe5a6d13fac625be28381fa1aeccaa6bda4'
OLD=HERE.parent/'play-world-join'

def content():
    check(digest(WORK/'inputs.json')==SOURCE,'Wrong staging manifest')
    inputs=json.loads((WORK/'inputs.json').read_bytes())
    original=frozen()
    for k,v in inputs['files'].items():
        if k=='Assets/Editor/BuildCampaign.cs': continue
        check(original[k]==v,k)
        if k.endswith(('.cs','.unity','.wav','.bytes')): check(digest(PROJECT/k)==v,k)
    files=index(PLAYER)
    check(not os.path.lexists(PLAYER/'CampaignProfile'),'Player has a profile')
    check(digest(OLD/'Player.sha256')=='e904a8d57e3b0793bb2b5267d611ed5078668ea02d86e4b2352230042485cacd','Base inventory')
    baseline={s.split('  ')[1] for s in (OLD/'Player.sha256').read_text('utf8').splitlines()}
    check(set(files)|{'玩法说明.txt'}==baseline|{'Campaign_Data/resources.resource'},'Unexpected files')
    data=PLAYER/'Campaign_Data'
    check((data/'app.info').read_text('utf8').splitlines()==['CampaignPlay',PRODUCT],'Product name')
    boot=(data/'boot.config').read_text('utf8')
    check('wait-for-native-debugger=0' in boot and not re.search('player-connection|development|profiler',boot),'Development boot config')
    check(files[DLL]=='bf80609a697eec2cc2483a3713cd0f432c5a18ea4985edd4a4e6decd35957905','Runtime hash')
    runtime=(PLAYER/DLL).read_bytes()
    for n in ('GmHud','GmMemoryStore','CampaignGm','GmFrame','OpenGm','GmPreview','DrawGm','CampaignProbe','HudProbe','TrialInputs','SoundProbe'):
        check(n.encode() not in runtime,n)
    check('GM 窗口'.encode('utf-16-le') not in runtime,'GM string')
    for n in ('CampaignSounds','CampaignMixer','SoundBank','PreferenceStore','SettingsSession','SettingsHud','TownCanvas','WorldDriver','TrialCues'):
        check(n.encode() in runtime,n)
    return inputs,files

def resources(inputs):
    data=PLAYER/'Campaign_Data'
    meta=(data/'resources.assets').read_bytes()
    streams=(data/'resources.resource').read_bytes()
    paths=(data/'globalgamemanagers').read_bytes().lower()
    maps=list((PROJECT/'Assets/Resources/TownV02').rglob('*.bytes'))
    check(len(maps)==30 and all(p.read_bytes() in meta for p in maps),'Town resources')
    check(paths.count(b'campaignsounds/')==meta.count(b'resources.resource')==streams.count(b'FSB5')==47,'Stream count')
    evidence={}
    for k,(ch,n) in inputs['clips'].items():
        check(('campaignsounds/'+k.lower()).encode() in paths,k)
        tag=struct.pack('<I',len(k))+k.encode()
        i=meta.rfind(tag); check(i>=0,k)
        q=(i+len(tag)+3)&~3
        channels,sr,bits,sec=struct.unpack_from('<iiif',meta,q+4)
        off,size=struct.unpack_from('<QQ',meta,q+56)
        check((channels,sr,bits,round(sec*sr))==(ch,48000,16,n),k)
        with wave.open(str(PROJECT/f'Assets/Resources/CampaignSounds/{k}.wav'),'rb') as w: pcm=w.readframes(n)
        block=streams[off:off+size]
        check(len(block)==size and block.startswith(b'FSB5') and block[96:96+len(pcm)]==pcm,k)
        evidence[k]=dict(offset=off,size=size,channels=ch,rate=sr,frames=n,pcmSHA256=hashlib.sha256(pcm).hexdigest())
    check(len(set(c['offset'] for c in evidence.values()))==47,'Duplicate offsets')
    return evidence

def guide():
    old=OLD/'玩法说明.txt'
    check(digest(old)=='9a8fe35e6d21334512943f24b0e18e18533f93cd4226394db62433ca7f5c8e15','Guide drift')
    text=old.read_text('utf8').replace('铃庭环街与战场提示版','音乐、音效与设置试玩版').replace('存档和改键','存档、改键和游戏设置')
    text=text.replace('右上角「按键设置」可改键或恢复默认。','')
    return text.replace('先逛暮铃镇','''声音和显示怎么调
在镇内点右上角「游戏设置」，或按 Esc 暂停后选「游戏设置」。方向键上下选行，左右切换页签或调节，Z 确认，Esc 取消。也可用鼠标点击和拖动。
声音页可调总音量、音乐、音效和分轨静音。「试听音效」会播放短音。M 只切换音效，不影响音乐。显示页可选窗口或无边框全屏。试用后请在 15 秒内选择「保留」，再点「保存并返回」；超时或失去焦点会还原试用。
「恢复本页默认」只重置当前页。声音和显示需要保存；按键更改独立即时生效，取消声音和显示不会撤销改键。

先逛暮铃镇''').replace('。\n\n这是','。\n\n这是').replace('\n','\r\n').encode()

def freeze(p,raw):
    if p.exists(): check(clean(p).read_bytes()==raw,p)
    else: save(p,raw)

def main():
    inputs,files=content()
    evidence=resources(inputs)
    check(digest(HERE.parent/'gm-release-check/Inspect.cs')=='e1480d79b7446a1c20ef5a14fcca8ce6233835b77ff37d48622a65281f3c8278','Inspector')
    result=subprocess.run(['pwsh','-NoProfile','-NonInteractive','-File',HERE/'inspect.ps1'],cwd=WORK,env=env(),stdout=subprocess.PIPE,check=True)
    print(result.stdout.decode())
    freeze(WORK/'inspect.log',result.stdout)
    freeze(WORK/'audio.json',json.dumps(evidence,indent=2).encode())
    freeze(HERE/'玩法说明.txt',guide())
    freeze(PLAYER/'玩法说明.txt',guide())
    files=index(PLAYER)
    freeze(HERE/'Player.sha256',''.join(f'{h}  {k}\n' for k,h in sorted(files.items())).encode())
    print('PASS 30 town resources, 47 byte-identical PCM streams;',len(files),'files,',sum((PLAYER/k).stat().st_size for k in files),'bytes')
    print('Manifest',digest(HERE/'Player.sha256'))

if __name__=='__main__': main()
