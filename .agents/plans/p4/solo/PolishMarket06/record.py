"""Capture the validated 06 player once. Keep its raw, lossless take available for re-encoding."""
import argparse, csv, json, re, sys, tempfile
from pathlib import Path
from collections import Counter

sys.dont_write_bytecode=True
from preview import flow, movie, qa, check, digest, HERE, OUT, BUILD, preview

CASE=BUILD/'run-polish06'
PHASES=('TOWN SHOP BASKET CHECKOUT PAID MATERIALS GEAR DESIGNS SAMPLE GIFT WON EQUIPPED STREET '
        'AUCTION BROWSE FIRSTQUOTE DISMISS QTY BOUGHT CONSIGN LOTS PRICE REPRICE POSTED REVIEWCANCEL RETURNED STOCK END').split()
SOUNDS={**dict.fromkeys('SHOP BASKET GIFT AUCTION FIRSTQUOTE QTY BOUGHT LOTS POSTED REVIEWCANCEL RETURNED'.split(),'UiConfirm'),
        **dict.fromkeys('PAID WON EQUIPPED'.split(),'Saved'), **dict.fromkeys('STREET DISMISS END'.split(),'UiCancel')}

def validate_content(run,report,rows,phases):
    transitions=[(r['phase'],i) for i,r in enumerate(rows) if i==0 or r['phase']!=rows[i-1]['phase']]
    check([name for name,_ in transitions]==PHASES,'wrong transaction sequence')
    marks=dict(transitions)
    at={s:rows[marks[s]+10] for s in PHASES}
    text=(run/'game.log').read_text(encoding='utf-8-sig',errors='replace')
    gain,=re.findall(r'AWARD ([2-5]) (\S+)',text)
    check(at['WON']['digit_choice']==gain[0] and '获得' in at['WON']['status'],'gift not granted')
    check(at['SHOP']['shop_mode']=='False' and at['BASKET']['shop_qty']=='1' and at['CHECKOUT']['shop_qty']=='2','shop initial state')
    check(at['PAID']['shop_mode']=='False' and '4,800' in at['PAID']['status'],'wrong payment')
    check(at['FIRSTQUOTE']['qty']=='1' and at['QTY']['qty']=='1','auction initial quantity')
    quote=rows[marks['BOUGHT']-2]
    check((quote['selection'],quote['qty'],quote['unit'])==('iron_ore','2','18') and '3,600' in at['BOUGHT']['status'],'auction quote mismatch')
    check((at['REPRICE']['qty'],at['REPRICE']['unit'])==('2','10') and '已寄售' in at['POSTED']['status'],'posted price')
    check(at['POSTED']['selection']=='iron_ore' and '已取回' in at['RETURNED']['status'],'wrong order')
    for i,r in enumerate(rows):
        expected=540 if i<marks['PAID'] else 492 if i<marks['WON'] else 472 if i<marks['BOUGHT'] else 436
        posted=marks['POSTED']<=i<marks['RETURNED']
        ore=12+2*(i>=marks['PAID'])+2*(i>=marks['BOUGHT'])-2*posted
        store=marks['SHOP']<=i<marks['STREET']
        auction=marks['AUCTION']<=i<marks['END']
        focus={'FIRSTQUOTE':'Quantity','QTY':'Quantity','LOTS':'Quantity','PRICE':'Price','REPRICE':'Price','REVIEWCANCEL':'Review'}.get(r['phase'],'List')
        check(r['atlas']==('HubShop' if store else 'HubAuction' if auction else 'Closed'),('atlas',i))
        check((r['shop_mode']=='True')==(marks['BASKET']<=i<marks['PAID']),('store modal',i))
        check(r['focus']==focus and (not auction or r['orders']==str(int(posted))),('auction modal/order',i))
        check(r['digit']==('0' if i<marks['EQUIPPED'] else gain[0]),('style mismatch',i))
        check((int(r['gold']),r['displayed_gold'],int(r['ore']))==(expected,f'{expected*100:,}',ore),('economy',i))
    report.update(award=gain[1],marks=marks,auction_buy=at['BOUGHT']['status'],auction_post=at['POSTED']['status'],
                  auction_cancel=at['RETURNED']['status'],gold=43600,ore=16,
                  timeline={key:round(value/60,3) for key,value in transitions})

def inspect_preview(run):
    check(run.resolve(strict=True)==run and run.parent==OUT and run.name.startswith('preview-'),run)
    with (run/'frames.tsv').open(encoding='utf-8-sig') as src:
        rows=list(csv.DictReader(src,delimiter='\t'))
    report={'preview':True,'count':len(rows)}
    validate_content(run,report,rows,Counter(r['phase'] for r in rows))
    print('Preview checks passed:',report,flush=True)
    return report, rows

def trial(run):
    meta,rows=inspect_preview(run)
    info=movie.read(run/'inputs.json')
    check(info['source']=='run-polish04' and digest(BUILD/'run-polish04/raw.sha256')==info['raw'],'wrong preview player')
    i0=int(rows[0]['frame'])
    check(all(int(r['index'])==i and int(r['frame'])==i+i0 for i,r in enumerate(rows)),'preview gap')
    roll=dict(source=info['source'],raw=info['raw'],runtime=info['runtime'],branch=info['branch'],
              index=0,first=i0,count=len(rows),offset=0,lossless=True,take=run.relative_to(qa.TMP).as_posix(),
              changes=[dict(index=i,phase=k) for k,i in meta['marks'].items()])
    export(roll,meta)

def publish(take,raw):
    check(take.resolve(strict=True)==take and take.parent==OUT and take.name.startswith('take-'),take)
    roll=movie.approve(take,0,0,None)
    check(roll['source']==CASE.name and roll['raw']==raw and roll['lossless'],'wrong capture')
    meta=movie.read(take/'report.json')
    check(list(meta['marks'])==PHASES and meta['gold']==43600 and meta['ore']==16,'incomplete evidence')
    export(roll,meta)

def export(roll,meta):
    trial=meta.get('preview',False)
    folder=Path(tempfile.mkdtemp(prefix='test-' if trial else 'encode-',dir=OUT))
    takes=[roll]
    pcm=movie.audio(folder,takes)
    check(roll['tracks']=={'Town':roll['count']},'unexpected sound track')
    events=[(e['index'],e['voice'].split(':',1)[1]) for e in roll['events']]
    check(events==[(meta['marks'][k],SOUNDS[k]) for k in PHASES if k in SOUNDS],('sound sync',events))
    target=movie.encode(folder,takes,pcm)
    report=movie.verify(target,takes)
    target=target.rename(folder/('暮铃镇-商城与拍卖-六版预演.mp4' if trial else '暮铃镇-商城与拍卖-第六版.mp4'))
    check(digest(target)==report['movie'],target)
    report.update(output=target.name,timeline=meta['timeline'],award=meta['award'],gold=meta['gold'],ore=meta['ore'],
                  recorder=digest(Path(__file__)),script=digest(HERE/'Market.cs'),preview=trial,
                  freeze=None if trial else digest(CASE/'polish.sha256'))
    snap=['SHOP','CHECKOUT','PAID','DESIGNS','GIFT','WON','AUCTION','QTY','BOUGHT','REPRICE','POSTED','RETURNED']
    points={meta['marks'][s]+42:s for s in snap}
    for index,frame in movie.references(takes,points):
        frame.save(folder/f'{index:04d}-{points[index]}.png')
    (folder/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    with (folder/'evidence.sha256').open('x',encoding='utf8') as out:
        for p in sorted(folder.iterdir()):
            if p.name!='evidence.sha256': out.write(f'{digest(p)}  {p.name}\n')
    print('Full decode passed:',target,report['duration'],report['movie'],flush=True)
    print('Events:',report['timeline'],flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('raw',nargs='?')
    p.add_argument('--take',type=Path)
    p.add_argument('--preview',type=Path)
    p.add_argument('--trial',type=Path)
    args=p.parse_args()
    if args.preview: return inspect_preview(args.preview.absolute())
    if args.trial:
        path=args.trial.absolute()
        return trial(path if path.parent==OUT else preview(path,full=True))
    validation=json.loads((CASE/'validated.json').read_bytes())
    check(digest(CASE/'raw.sha256')==args.raw==validation['raw.sha256'],'player changed')
    check(digest(CASE/'polish.sha256')==validation['polish.sha256']==digest(HERE.parent/'PolishJoin06/SHA256SUMS'),'freeze changed')
    flow.validate_content=validate_content
    run=args.take.absolute() if args.take else flow.record(CASE,args.raw)
    if not (run/'evidence.sha256').is_file(): flow.validate(run)
    publish(run,args.raw)

if __name__=='__main__': main()
