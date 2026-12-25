"""Exercise the file:// page via Edge with a deterministic test animation clock."""
import os,subprocess,tempfile,time
from PIL import Image
from pathlib import Path
ROOT=Path(__file__).resolve().parent
EDGE='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
probe='''<script>
let cb; window.requestAnimationFrame=f=>{cb=f};
window.addEventListener('load',()=>{
  const eq=(cond,msg)=>{if(!cond)throw Error(msg)};
  let t=0;
  const go=n=>{while(n--)cb(t+=10)};
  const key=(code,type='keydown')=>window.dispatchEvent(new KeyboardEvent(type,{code,cancelable:true}));
  try {
    eq(ready && Object.keys(cache).length===296 && Object.values(cache).every(p=>p.naturalWidth===256),'load');
    key('ArrowRight');go(25);eq(m.frame.state==='walk','walk');
    key('ShiftLeft');go(41);eq(m.frame.state==='run','run');
    key('ArrowLeft');go(60);eq(m.frame.state==='idle','neutral');
    key('ArrowRight','keyup');go(65);eq(m.frame.state==='run'&&m.frame.face===-1,'mirror');
    window.dispatchEvent(new Event('blur'));go(70);eq(m.frame.state==='idle','blur');
    $('demo').click();go(165);eq(m.frame.state==='run','demo');
    key('Space');let id=m.frame.id;go(12);eq(m.frame.id===id,'pause');
    key('Period');eq(m.frame.id!==id,'step');
    key('Space');go(500);eq(!demo&&m.frame.state==='idle','end');
    $('reset').click();eq(m.frame.x===0,'reset');
    document.body.style.background='#147247';
  } catch(e) {document.body.textContent='FAIL '+e.message;}
});
</script>'''
with tempfile.TemporaryDirectory(dir=ROOT,ignore_cleanup_errors=True) as tmp:
    page=Path(tmp)/'probe.html'
    page.write_text((ROOT/'index.html').read_text(encoding='utf8').replace('<meta charset="utf-8">','<meta charset="utf-8"><base href="../">').replace('</html>',probe+'</html>'),encoding='utf8')
    result=subprocess.run([EDGE,'--headless','--no-first-run','--no-default-browser-check',
        '--disable-background-networking','--disable-sync','--disable-component-update',
        '--disable-gpu','--host-resolver-rules=MAP * ~NOTFOUND','--user-data-dir='+tmp+'/edge',
        '--window-size=1160,810','--screenshot='+str(page.with_suffix('.png')),page.as_uri()],env={**os.environ,'TEMP':tmp,'TMP':tmp},capture_output=True,timeout=24,check=True)
    for attempt in range(100):
        try:
            img=Image.open(page.with_suffix('.png')).convert('RGB');break
        except OSError:time.sleep(.1)
    else:raise RuntimeError('Edge screenshot unavailable')
    if img.getpixel((2,2))!=(20,114,71):
        img.save(ROOT/'browser-fail.png');raise RuntimeError('Inspect browser-fail.png')
    time.sleep(.7)  # Let Edge release its temporary files on Windows.
    print('Edge file:// images, keyboard, reverse, stop, demo, pause, step and reset passed')
