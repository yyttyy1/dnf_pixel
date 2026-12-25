"""Generate tagged Aseprite masters and read back the composited cels."""
import os, subprocess
from build import *

def main():
    src=OUT/'source'
    tmp=ROOT/'.agents/tmp/i1-blades-v02'
    tmp.mkdir(exist_ok=True, parents=True)
    skin,patch,front=actor()
    skin.save(tmp/'Actor.png')
    hand=new()
    hand.paste(skin,mask=front)
    hand.save(tmp/'Hand.png')
    layers=['Grip','Blade','Guard']
    sheets={'icons':{'size':[24,24],'names':['Icon']},
            'held':{'size':SIZE,'names':['Actor','Reveal',*layers,'Hand']}}
    for key,draft in ART.items():
        for name,block in zip(layers,draft[1:4]):
            im=new(); paint(im,block)
            im.save(tmp/f'{name}_{key}.png')
    ase=Path(os.environ['LOCALAPPDATA'])/'Programs/Aseprite-1.3.18.2/aseprite.exe'
    opts={'tmp':str(tmp),'src':str(src),'sheets':json.dumps(sheets),'ids':json.dumps(list(ART))}
    args=[v for k,t in opts.items() for v in ('--script-param',k+'='+t)]
    p=subprocess.run([ase,'-b',*args,'--script',src/'edit.lua'],capture_output=True,
                     creationflags=subprocess.CREATE_NO_WINDOW)
    log=(p.stdout+p.stderr).decode('utf8','replace').strip()
    print(log)
    p.check_returncode()
    assert log.count('4 ID and pixel matches') == 2

if __name__=='__main__':main()
