from __future__ import annotations
import json, re, hashlib
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
CANDIDATE = REPO / '.agents' / 'plans' / 'm4' / 'data-bridge' / 'candidate' / 'Assets' / 'Data' / 'CombatConfig.json'
PACKS = ['F5-whirlwind','F6-parry','F7-skyfall','F8-edge-storm']

def read_json(p):
    return json.loads(p.read_text(encoding='utf-8'))

def find_skill(table, sid):
    for s in table.get('skills', []):
        if s.get('id') == sid:
            return s
    raise KeyError(sid)

def config_timing(table, skill):
    animations = {a['id']: a for a in table.get('animations', [])}
    segs=[]; events=[]; at=0.0
    for seg in skill['segments']:
        anim = animations[seg['anim']]
        frames = anim.get('frames', [])
        frame_ms = float(anim.get('frameMs', 0))
        duration = len(frames) * frame_ms * float(seg.get('durationScale', 1))
        segs.append({'id':seg['id'], 'atMs':at, 'duration':duration, 'carrier':seg.get('carrier'), 'cancelWindow':seg.get('cancelWindow',0)})
        for event in seg.get('events', []):
            if event.get('type') == 'hitbox' and event.get('active'):
                active = at + duration * float(event['at'])
                events.append({'activeMs':active, 'hitstopMs':float(event.get('hitstopMs',0)), 'offset':event.get('offset'), 'size':event.get('size'), 'type':event.get('type')})
        at += duration
    return segs, events, at

def file_info(path):
    with Image.open(path) as im:
        rgba = im.convert('RGBA')
        return {'size':[rgba.width,rgba.height], 'mode':im.mode, 'alphaExtrema':list(rgba.getchannel('A').getextrema()), 'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def check_pack(folder, table):
    pack = ROOT.parent / folder
    atlas = read_json(pack/'atlas.json')
    sid = atlas['skillId']
    skill = find_skill(table, sid)
    cfg_segments, cfg_events, cfg_total = config_timing(table, skill)
    frame_size = atlas['frameSize']; atlas_size = atlas['meta']['size']
    files = {'atlas':file_info(pack/'atlas.png')}
    for name, rel in atlas['layers'].items(): files[name] = file_info(pack/rel)
    errors=[]
    if files['atlas']['size'] != atlas_size: errors.append('atlas size differs from metadata')
    for name in ('back','front','hit'):
        if files[name]['size'] != atlas_size: errors.append(f'{name} size differs from atlas')
        if files[name]['mode'] not in ('RGBA','P'): errors.append(f'{name} not RGBA/P')
    seen=[]; duration_sum=0
    for f in atlas['frames']:
        r=f['frame']; rect=(r['x'],r['y'],r['w'],r['h'])
        seen.append(rect); duration_sum += float(f['duration'])
        if r['w'] != frame_size[0] or r['h'] != frame_size[1]: errors.append(f"{f['filename']} frame size")
        if r['x'] < 0 or r['y'] < 0 or r['x']+r['w'] > atlas_size['w'] or r['y']+r['h'] > atlas_size['h']: errors.append(f"{f['filename']} frame outside atlas")
        if f['duration'] <= 0: errors.append(f"{f['filename']} nonpositive duration")
    if len(seen) != len(set(seen)): errors.append('duplicate frame rectangles')
    if abs(duration_sum - atlas['activeMs']) > 0.01: errors.append('frame durations do not sum to activeMs')
    atlas_events=[]
    for e in atlas['events']:
        atlas_events.append({k:e.get(k) for k in ('activeMs','hitstopMs','offset','size','type')})
        hits=[f for f in atlas['frames'] if f.get('event') == len(atlas_events)]
        if not hits or hits[0]['activeMs'] != e['activeMs']: errors.append(f"event {len(atlas_events)} has no matching frame")
    if len(atlas_events) != len(cfg_events): errors.append('event count differs from candidate config')
    for i,(ae,ce) in enumerate(zip(atlas_events,cfg_events),1):
        if abs(float(ae['activeMs'])-ce['activeMs']) > .01: errors.append(f'event {i} activeMs differs')
        if float(ae['hitstopMs']) != ce['hitstopMs']: errors.append(f'event {i} hitstop differs')
        if ae['offset'] != ce['offset']: errors.append(f'event {i} offset differs')
        if ae['size'] != ce['size']: errors.append(f'event {i} size differs')
    if abs(float(atlas['activeMs'])-cfg_total) > .01: errors.append('total differs from candidate config')
    if len(atlas['segments']) != len(cfg_segments): errors.append('segment count differs')
    for a,c in zip(atlas['segments'],cfg_segments):
        for key in ('id','atMs','duration','carrier','cancelWindow'):
            if key in ('atMs','duration'):
                if abs(float(a[key])-float(c[key])) > .01: errors.append(f"segment {a['id']} {key} differs")
            elif a.get(key) != c.get(key): errors.append(f"segment {a['id']} {key} differs")
    timeline=[]; wall=atlas['activeMs']
    for e in atlas['events']:
        timeline.append({'event':len(timeline)+1,'activeMs':e['activeMs'],'hitstopMs':e['hitstopMs'],'freezeStartMs':e['activeMs'],'freezeEndMs':e['activeMs']+e['hitstopMs'],'allHitWallMs':e['wallMsIfAllHit']})
        wall += e['hitstopMs']
    timing={'skillId':sid,'name':atlas['name'],'frameSize':frame_size,'pivot':atlas['pivot'],'durationMs':atlas['activeMs'],'facing':skill.get('facing'),'moveAllowed':skill.get('moveAllowed'),'interruptible':skill.get('interruptible'),'segments':atlas['segments'],'events':atlas['events'],'hitstopTimeline':timeline,'allHitMs':atlas['allHitMs'],'effectOnly':True,'role':'back/front/hit effect layers; actor supplied by runtime'}
    source_text=(pack/atlas['source']).read_text(encoding='utf-8')
    forbidden=sorted(set(re.findall(r'(?i)\b(?:skeleton|character|bodyLayer|drawActor)\b', source_text)))
    result={'folder':folder,'skillId':sid,'passed':not errors,'errors':errors,'configMatch':not any('differs' in e for e in errors),'artFiles':files,'frameCount':len(atlas['frames']),'durationSumMs':duration_sum,'timing':timing,'sourceForbiddenTokens':forbidden,'sourceContainsActorLayer':bool(forbidden),'notes':['Facing is applied by runtime mirror around actor foot root.','onInterrupted clears remaining layers/events.','onMiss omits hit.png.','hitstop values are absolute milliseconds.']}
    (pack/'readback.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (pack/'timing-anchors.json').write_text(json.dumps(timing,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return result

def main():
    table=read_json(CANDIDATE)
    results=[check_pack(p,table) for p in PACKS]
    summary={'passed':all(r['passed'] for r in results),'packs':results,'generatedBy':'fx-four-recovery/readback.py'}
    (ROOT/'readback-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':summary['passed'],'packs':[(r['folder'],r['passed'],len(r['errors'])) for r in results]},ensure_ascii=False))
    if not summary['passed']: raise SystemExit(1)

if __name__=='__main__': main()
