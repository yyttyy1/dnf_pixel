"""Compare two captures of C1-02 from the same saved first win and final player."""
from pathlib import Path
import argparse, json, re, tempfile
from PIL import Image, ImageChops
from verify import BUILD, OUT, check, digest, execute, qa


def records(run, mode):
    text = (run/(mode+'.log')).read_text(encoding='utf-8-sig',errors='replace')
    clear = re.search(r'LOOK_CLEAR id=(\d) style=(\S+) frames=(\d+) combo=(\d+)',text)
    check(clear and int(clear[3])>24 and int(clear[4])>1, 'missing battle')
    hits = re.findall(r'LOOK_LABEL (\S+) style=(\d) x=(\d+) y=(\d+) label=(\S+) heavy=(\S+) time=(\S+)',text)
    check(hits and all(row[1]==clear[1] for row in hits),'wrong rendered style')
    if mode=='shopmovie':
        check(clear[1] in '2345' and ('LOOK_GAIN id='+clear[1]) in text and ('LOOK_ACTIVE id='+clear[1]) in text,'missing purchase')
    else: check(clear[1]=='0','default changed')
    return clear.groups(), [(key,int(x),int(y),n,heavy,age) for key,_,x,y,n,heavy,age in hits]


def compare(raw, base, purchase):
    a,left=records(base,'default')
    b,right=records(purchase,'shopmovie')
    check(left==right and a[2:]==b[2:], 'different combat results')
    prior=qa.payload(base/'profile-default')
    prior['gold']-=20
    prior['market']['revision']+=1
    prior['features'].extend(['digits.own.'+b[0], 'digits.use.'+b[0]])
    current=qa.payload(purchase/'profile-shopmovie')
    for p in (prior,current):
        p['features'].sort()
        # Independent room entries get distinct request IDs; compare the room and
        # retain the exact earlier request IDs from the common checkpoint.
        check(re.fullmatch('chapter:C1-02:[0-9a-f]{32}',p['processedRequests'][-1]),'missing C1-02 receipt')
        p['processedRequests'][-1]='chapter:C1-02'
    check(prior==current, ('non-style changes', [k for k in prior if prior[k]!=current.get(k)]))
    report=Path(tempfile.mkdtemp(dir=OUT,prefix='compare-'))
    sheet=Image.new('RGB',(128,42*len(left)))
    pixels={}
    for i,(key,x,y,n,heavy,age) in enumerate(left):
        crops=[]
        for j,(run,prefix) in enumerate([(base,'default-'),(purchase,'shopmovie-')]):
            with Image.open(run/(prefix+key+'.png')) as image:
                crop=image.crop((x-32,y-26,x+32,y+16)).convert('RGB')
                crops.append(crop)
                sheet.paste(crop,(j*64,i*42))
        pixels[key]=sum(ImageChops.difference(*crops).convert('L').histogram()[30:])
        check(pixels[key]>40,('no visible digit change',key))
    sheet.resize((sheet.width*3,sheet.height*3),Image.Resampling.NEAREST).save(report/'hits.png')
    body=dict(raw=raw,base=base.name,purchase=purchase.name,default=a,won=b,hits=left,pixels=pixels,
              evidence=[digest(path/'evidence.sha256') for path in [base,purchase]],image=digest(report/'hits.png'))
    (report/'result.json').write_text(json.dumps(body,ensure_ascii=False,indent=2),encoding='utf8')
    print('PASS both battles',report, a,b, 'samples',len(left),'changed pixels',min(pixels.values()),max(pixels.values()),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trial',type=Path)
    p.add_argument('raw')
    a=p.parse_args()
    runs=[execute(BUILD/'run-polish04',a.raw,None,mode,a.trial.absolute()) for mode in ('default','shopmovie')]
    compare(a.raw,*runs)
