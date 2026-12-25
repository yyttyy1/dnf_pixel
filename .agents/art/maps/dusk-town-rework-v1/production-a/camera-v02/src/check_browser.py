"""Open the finished page with local Microsoft Edge, without a web server."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
TMP = ROOT / '.check'
TMP.mkdir(exist_ok=True)
PAGE = TMP if '--draft' in sys.argv else ROOT
EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'


def edge(local_page, size, name):
    output = TMP / (name + '.png')
    output.unlink(missing_ok=True)
    subprocess.run([EDGE, '--headless','--no-first-run','--no-default-browser-check',
        '--disable-background-networking','--disable-sync','--disable-component-update',
        '--disable-gpu','--host-resolver-rules=MAP * ~NOTFOUND','--force-device-scale-factor=1',
        '--user-data-dir='+str(TMP / ('edge-'+name)), '--window-size='+size,
        '--screenshot='+str(output), local_page.as_uri()],
        env={**os.environ, 'TEMP':str(TMP), 'TMP':str(TMP)},capture_output=True,
        timeout=25,check=True)
    for _ in range(200):
        try:
            with Image.open(output) as shot:
                return shot.convert('RGB')
        except OSError:
            time.sleep(.1)
    raise RuntimeError('Edge did not write '+name)


edge(PAGE / 'index.html','1200,740','desktop')
edge(PAGE / 'index.html','560,930','portrait')
# Keep test code out of the actual deliverable. Dispatch real DOM controls and feed the
# registered callback deterministic frame times so the same checks work on a busy PC.
probe = r'''
<script>
addEventListener('load', () => {
  function require(ok,name) { if (!ok) throw Error(name); }
  const sheet = document.createElement('canvas');
  sheet.width = 1920; sheet.height = 1080;
  const paint = sheet.getContext('2d');
  try {
    require(world.naturalWidth === town.width && world.naturalHeight === town.height,'decoding');
    require(canvas.clientWidth === 640 && canvas.clientHeight === 360,'native display');
    require(canvas.width === 640 && canvas.height === 360,'source viewport');
    pin.click();
    for (const [i, button] of buttons.entries()) {
      button.click();
      require($('#location').textContent === town.sites[i].label, 'station '+i);
      paint.drawImage(canvas,(i%3)*640,Math.floor(i/3)*360);
    }
    pin.click();
    let callback;
    window.requestAnimationFrame = fn => {callback = fn; return 1;};
    const step = count => {while (count--) callback(previous+1000/60);};
    const key = (code,type='keydown') => window.dispatchEvent(new KeyboardEvent(type,{code,cancelable:true}));
    buttons[0].click();
    play.click(); step(120);
    require(lens.y < town.sites[0].y && playing,'tour travelling');
    key('Space'); const paused = lens.time; step(1);
    require(lens.time === paused && !playing,'pause');
    key('Space'); step(5); key('Escape');
    require(lens.time > paused && !playing,'resume and escape');
    const x = lens.x, y = lens.y;
    key('ArrowRight'); step(8); key('ArrowRight','keyup');
    require(lens.x > x && lens.y === y && !playing,'arrow keys');
    for (const [dirX,dirY] of [['Left','Up'],['Right','Up'],['Right','Down'],['Left','Down']]) {
      const pair = ['Arrow'+dirX, 'Arrow'+dirY]; pair.forEach(k=>key(k)); step(680);
      pair.forEach(k=>key(k,'keyup')); step(1);
      const f = lens.frame();
      require(f.left === (dirX === 'Left' ? 0 : town.width-640),'horizontal bound');
      require(f.top === (dirY === 'Up' ? 0 : town.height-360),'vertical bound');
    }
    play.click(); step(1);
    require(lens.offRoute && playing && lens.x < 5,'smooth rejoin');
    step(450); require(!lens.offRoute && playing,'rejoined');
    track.value = 888; track.dispatchEvent(new Event('input'));
    require(!playing && Math.abs(lens.travel - 888) < .001,'distance scrub');
    track.value = track.max; track.dispatchEvent(new Event('input'));
    require(!playing && lens.site === town.sites[0] && lens.time === lens.duration,'route end');
    track.value = 0; track.dispatchEvent(new Event('input'));
    require(!playing && lens.time === 0,'scrub');
    $('#speed').click(); play.click(); step(950);
    require(!playing && lens.time === lens.duration && lens.site === town.sites[0],'round trip');
    $('#zoom').click();
    require(canvas.clientWidth === 1280 && canvas.width === 640,'zoom');
    document.body.style.cssText = 'margin:0;padding:0;background:#11cc44';
    document.body.replaceChildren(sheet);
  } catch(error) {
    document.body.style.background = '#a22';
    document.body.textContent = error.message;
  }
});
</script>'''
trial = TMP / 'probe.html'
trial.write_text((PAGE/'index.html').read_text('utf-8').replace('</html>',probe+'</html>'),encoding='utf-8')
screen = edge(trial,'1920,1100','probe')
assert screen.getpixel((0,1090)) == (17,204,68), 'See .check/probe.png for the failed interaction'
data = json.loads((PAGE/'checks.json').read_text('utf-8'))
for i,site in enumerate(data['sites']):
    x = i%3*640
    y = i//3*360
    with Image.open(PAGE/site['view']) as still:
        assert ImageChops.difference(still,screen.crop((x,y,x+640,y+360))).getbbox() is None,site['id']
print('Edge file:// verified:',len(data['sites']),'views (exact RGB), tour, pause, seek, free move, 2x, four corners')
