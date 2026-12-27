"""Smoke-test file:// in Edge, with local PNGs embedded exactly as in an offline cache."""
from base64 import b64encode
import os
from pathlib import Path
import subprocess
import tempfile
import time
from PIL import Image
from build import OUT, NEXT, SWORD, MAGE, frames, read

def run():
    exe = os.getenv('CHROME', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
    tmp = OUT.parents[3] / 'tmp/p4-j55'
    tmp.mkdir(exist_ok=True, parents=True)
    work = Path(tempfile.mkdtemp(dir=tmp))
    page = work/'check.html'
    inputs = []
    for pack, index, layer in [('J47',18,'hands'), ('J53',4,'body'), ('J58',0,'body'),
                               ('J48',0,'hands'), ('J54',180,'hands')]:
        path = pack+'/'+list(frames(pack))[index][layer]
        role = MAGE if pack in ('J48', 'J54') else SWORD
        pixels = sum(read(OUT/'palette.json')['masks'][role][path][1::2])
        uri = 'data:image/png;base64,'+b64encode((NEXT/path).read_bytes()).decode()
        assert pixels > 0
        inputs.append(f'<img data-role="{role}" data-path="{path}" data-count="{pixels}" src="{uri}">')
    html = '<!doctype html><meta charset="utf-8"><script src="'+(OUT/'palette.js').as_uri()+'"></script>'
    html += '<body>' + ''.join(inputs) + '''<script>
    addEventListener('load', () => {
      const c = document.createElement('canvas'); c.width=256; c.height=192;
      const ctx = c.getContext('2d',{willReadFrequently:true});
      let count = 0;
      for (const img of document.images) {
        ctx.clearRect(0,0,256,192); ctx.drawImage(img,0,0);
        const ref = ctx.getImageData(0,0,256,192).data;
        for (const {id} of window.J55.tones) {
          const im = ctx.getImageData(0,0,256,192);
          const bytes = J55.apply(im,img.dataset.role,id,img.dataset.path).data;
          let changed=0;
          for (let p=0;p<bytes.length;p+=4) {
            if (bytes[p+3] !== ref[p+3]) throw Error('alpha');
            if (bytes[p]!==ref[p] || bytes[p+1]!==ref[p+1] || bytes[p+2]!==ref[p+2]) changed++;
          }
          if(changed !== (id==='original'?0:+img.dataset.count)) throw Error(img.dataset.path);
          count++;
        }
      }
      document.body.textContent = 'PASS '+count;
      if (count === 30) document.body.style.backgroundColor = '#20ab72';
    });</script>'''
    page.write_text(html,encoding='utf8')
    shot = work/'result.png'
    child = subprocess.run([exe,'--headless=new','--no-first-run','--disable-gpu',
        '--disable-background-networking','--no-default-browser-check','--user-data-dir='+str(work/'profile'),
        '--screenshot='+str(shot),'--window-size=320,240',page.as_uri()],capture_output=True,timeout=25)
    for _ in range(100):
        if shot.is_file() and shot.stat().st_size:
            break
        time.sleep(.1)
    assert child.returncode == 0 and shot.exists(), child.stderr[-500:]
    with Image.open(shot) as image:
        assert image.getpixel((160,90))[:3] == (32,171,114), str(shot)
    print('file:// PASS: 5 PNG layers x 6 tones in Canvas ImageData')

if __name__ == '__main__':
    run()
