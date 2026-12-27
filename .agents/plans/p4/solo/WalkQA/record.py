"""Capture the Win64 player via its own HWND and send window-scoped messages only."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from native import check, screenshot, private, play, OLD, TMP, w
import argparse, json, time, statistics

# Seconds from first sample (wall clock). Opposing directions exchange within one pump.
plan = [(0,''), (.8,'L'), (1.95,'R'), (3.25,''), (4,'R'), (4.10,''),
        (4.6,'U'), (5.5,'D'), (6.45,''), (6.9,'LU'), (7.85,'RD'), (8.85,''),
        (9.32,'move'), (9.43,'click'), (9.55,'release'), (9.75,'away'),
        (10,'L'), (11.8,''), (12.15,'R'), (13,''), (13.85,'end')]
codes = dict(L=(0x25,0x4b),U=(0x26,0x48),R=(0x27,0x4d),D=(0x28,0x50))

def record(case, tag, schedule):
    run, info = private(case,tag)
    folder=run/'frames'; folder.mkdir()
    start=None; current=''; sent=[]; times=[]; tasks=[]; quit_at=None
    log=run/'native.log'
    def probe(proc,child,ui):
        nonlocal start,current,quit_at
        now=time.perf_counter()
        if quit_at: return now-quit_at>4
        if start is None:
            if not log.exists() or 'M4 campaign ready:' not in log.read_text(encoding='utf8',errors='replace'): return False
            start=now+1.75
            ui.PostMessageW.argtypes = [w.HWND,w.UINT,w.WPARAM,w.LPARAM]
            info.update(pid=proc.pid,hwnd=child)
        t=now-start
        if t<0: return False
        def post(msg,p1,p2): check(ui.PostMessageW(child,msg,p1,p2),msg)
        if t>=schedule[len(sent)][0]:
            action=schedule[len(sent)][1]
            sent.append((round(t,6),action))
            if action=='end':
                check(not current,current)
                post(0x10,0,0); quit_at=now; return False
            if action in ('move','click','release','away'):
                msg,button={'move':(0x200,0),'click':(0x201,1),'release':(0x202,0),'away':(0x200,0)}[action]
                post(msg,button,((50<<16)+744) if action!='away' else (6<<16)+6)
            else:
                for key in current:
                    if key not in action:
                        vk,scan=codes[key]; post(0x101,vk,0xc1000001|(scan<<16))
                for key in action:
                    if key not in current:
                        vk,scan=codes[key]; post(0x100,vk,0x01000001|(scan<<16))
                current=action
        if not times or t-times[-1][0]>=.023:
            image=screenshot(child,True)
            done=time.perf_counter()-start
            tasks.append(pool.submit(image.save,folder/f'{len(times):04}.png',compress_level=1))
            times.append((round(t,6),round(done,6)))
        return False
    with ThreadPoolExecutor(max_workers=3) as pool:
        play(run,case,info,probe,0.002)
        for job in tasks: job.result()
    check(len(sent)==len(schedule) and len(times)>30,run)
    dt=[round((b[0]-a[0])*1000,2) for a,b in zip(times,times[1:])]
    info.update(sent=sent,times=times,schedule=schedule,max_gap_ms=max(dt),median_gap_ms=statistics.median(dt))
    (run/'record.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    print('Verified raw + identity + DLL + log',len(times),'frames. Median',info['median_gap_ms'],'ms, max',max(dt),'ms',sent)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--case',type=Path,default=OLD); args=p.parse_args()
    record(args.case.resolve(),'before' if args.case.resolve()==OLD else 'after',plan)
