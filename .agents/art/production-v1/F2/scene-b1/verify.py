# Run without arguments to compare deterministic outputs. --write refreshes this review package only.
import argparse, csv, hashlib, io, json, sys, tempfile
from pathlib import Path
from collections import defaultdict
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent/"source"))
from replay import simulate, OUT, ROOT, ART, SOURCE
from banks import hero, enemy, blade, clips, triggers, fx, image, getcsv, record, rel, fingerprints
from PIL import Image, ImageDraw, ImageFont, ImageOps


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def dump(d):
    return json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True)+"\n"


def to_csv(rows):
    f=io.StringIO(newline="")
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return f.getvalue()


def split_events(row):
    return [ev.split(":") for ev in row["events"].split("|") if ev]


def collect(trace):
    samples=defaultdict(list)
    for row in csv.DictReader(trace.splitlines()):
        samples[row["case"]].append(row)
    triggers_by_case={}
    for case,rows in samples.items():
        found=[]
        prev=False
        for n,r in enumerate(rows):
            require(int(r["tick"])==n,(case,n))
            now=r["jumping"]=="True"
            if r["reset_input"]=="True":
                prev=now
            if prev!=now:
                found.append((n,"launch" if now else "land", "jump-rise" if now else "jump-fall"))
            prev=now
            for ev in split_events(r):
                name,src,dst,detail,x,y,damage=ev
                if name not in triggers:
                    continue
                clip=triggers[name]
                if name=="Interrupted" and dst=="player":
                    continue
                if name=="Hit":
                    require(src=="player" and not dst and float(damage)>0,ev)
                if name in ("Blocked","PerfectBlocked"):
                    require(src=="player" and dst==r["id"],ev)
                if name in ("PlayerHurt","Blocked","PerfectBlocked","BreakFailed","Hit"):
                    require(x==r["x"] and y==r["y"],(case,n,ev))
                if name in ("WallStunned","EnteredPhase"):
                    require(src==r["id"],ev)
                if name in ("Interrupted","EnemyDied"):
                    require(dst==r["id"],ev)
                if case=="bell" and name=="Interrupted":
                    require(src=="world.bell",ev)
                if name=="EnemyDied":
                    require(float(r["hp"])==0 and x==r["ex"] and y==r["ey"],ev)
                found.append((n,clip,":".join(ev)))
        triggers_by_case[case]=found
    expected={"hit":["hit"],"whiff":[],"block":["block"],"perfect":["perfect"],"hurt":["hurt"],
              "air":["launch","hurt","land"],"back":["hurt"],"repel":["repel"],"interrupt":["interrupt","hit"],
              "phase":["phase","interrupt","hit"],"stun":["stun"],"vanish":["vanish","hit"],
              "jump":["launch","land"],"reset":["launch"],"bell":["interrupt"]}
    actual = {c:[tag for _,tag,_ in actions] for c,actions in triggers_by_case.items()}
    print("TRIGGERS",actual,flush=True)
    require(actual==expected, {k:actual.get(k) for k in set(actual)|set(expected) if actual.get(k)!=expected.get(k)})
    hit=samples["hit"]
    require(triggers_by_case["hit"][0][0]==35 and float(hit[34]["hp"])==70 and float(hit[35]["hp"])==58 and
            float(triggers_by_case["hit"][0][2].split(":")[-1])==12, "X did not hit for 12 at tick 35")
    require(all(float(r["hp"])==70 for r in samples["whiff"]), "whiff damaged foe")
    require(samples["whiff"][35]["action"]=="BasicAttack" and hit[35]["segment"]=="strike", "missing real X pose")
    require(samples["back"][93]["facing"]=="-1" and samples["back"][93]["action"]=="Guard", "back guard")
    require(float(samples["air"][93]["lift"])>0 and samples["hurt"][93]["x"]!=samples["hurt"][92]["x"],"no knockout displacement")
    return samples,triggers_by_case


def locate(clip,r,p,q,h,e):
    if clip in ("hit","repel"):
        return blade(p,q,h)
    if clip in ("perfect","block"):
        require(p.opaque(h["Guard"]),h)
        return h["Guard"],"H10_guard"
    if clip=="hurt":
        require(p.opaque(h["Chest"]),h)
        return h["Chest"],"H6_neck_waist_midpoint_after_lift"
    if clip in ("interrupt","phase"):
        require(q.opaque(e["Chest"]),e)
        return e["Chest"],"E3_upper_torso"
    if clip=="stun":
        require(e["Crown"][1]<q.xy[1]+q.im.getbbox()[1],e)
        return e["Crown"],"E3_crest_minus_18"
    if clip=="vanish":
        return q.foot,"EnemyDied_ground"
    require(clip in ("launch","land"),clip)
    return (round(float(r["x"])),round(float(r["y"]))),"ground_only"


def frame_scene(scene, case, r, p, q, sparks):
    # Single-actor cards intentionally omit the distant bystander rather than cut it off.
    focus = [q] if case=="stun" else [p,q] if case in ("hit","repel","interrupt","phase","bell") else [p]
    for layer in sorted(focus,key=lambda plate: plate.foot[1]):
        layer.draw(scene)
    rects=[]
    for plate in focus:
        x,y=plate.xy
        left,top,right,bottom=plate.im.getbbox()
        rects.append((left+x,top+y,right+x,bottom+y))
    for key,x,y,d in sparks:
        spec=clips[key]
        for name in spec["files"]:
            left,top,right,bottom=image(fx/key/name).getbbox()
            ox,oy=spec["origin"]
            if d<0:left,right,ox=128-right,128-left,128-ox
            rects.append((x+left-ox,y+top-oy,x+right-ox,y+bottom-oy))
    left=min(b[0] for b in rects); top=min(b[1] for b in rects)
    right=max(b[2] for b in rects); bottom=max(b[3] for b in rects)
    w,h=320,244
    require(right-left<=w and bottom-top<=h,(case,left,top,right,bottom))
    # All hero-only cards share ground height. Only the highest shield can move the crop.
    sx=max(0,min(scene.width-w,(left+right-w)//2))
    sy=round(float(r["ey"] if case=="stun" else r["y"]))-204
    sy=max(0,min(scene.height-h,min(top,max(bottom-h,sy))))
    require(left>=sx and right<=sx+w and top>=sy and bottom<=sy+h,(case,sx,sy,rects))
    return scene.crop((sx,sy,sx+w,sy+h)),sx,sy


def capture(samples,logs):
    manifest=[]; shots={}
    for case,rows in samples.items():
        events=logs[case]
        ticks={t for t,_,_ in events}
        if case=="whiff":ticks.add(35)
        if case=="reset":ticks.add(29)
        for t in sorted(ticks):
            r=rows[t]; group=[(name,data) for tick,name,data in events if tick==t]
            tags=[k for k,_ in group]
            when=560 if "land" in tags else 200 if case=="reset" and t==29 and r["jumping"]=="True" else 0
            pose = "jump" if set(tags)&{"launch","land"} else case
            if case=="reset" and t==29 and r["jumping"]=="False":pose="idle"
            p,h=hero(r,pose,when)
            q,e=enemy(r,case)
            sparks=[]
            for name,data in group:
                pos,method=locate(name,r,p,q,h,e)
                xx,yy=pos
                if name=="hurt": direction=1 if float(r["ex"])>float(r["x"]) else -1
                elif name in ("phase","interrupt","stun","vanish"):direction=1
                else:direction=int(r["facing"])
                if name=="hit" and case=="hit":
                    require(method=="guard_to_tip_first_overlap",(case,method,pos))
                # Each clip is sampled independently at simulation time, never by changing the attack clock.
                spec=clips[name]; end=t+(spec["play_ms"]*120+999)//1000
                cancel=next((int(s["tick"]) for s in rows[t+1:] if s["reset_input"]=="True"),None)
                if cancel is not None:end=min(end,cancel)
                manifest.append(dict(case=case,tick=t,clip=name,event=data,x=xx,y=yy,method=method,facing=direction,
                                     end_tick_exclusive=end,hero=rel(p.file),enemy=rel(q.file),pivot_x=spec["origin"][0],pivot_y=spec["origin"][1]))
                sparks.append((name,xx,yy,direction))
            if case=="air" and not "hurt" in tags:continue
            if case=="reset" and t!=29: continue
            key=(tags[0] if case=="jump" else case)
            tower=r["id"].startswith("gatekeeper")
            bg = ART/("S2/preview/used.png" if case=="bell" else "S2/preview/base.png" if tower else "S1/preview/battle_mountain_pair.png" if r["id"].startswith("thrower") else "S1/preview/battle_mountain.png")
            bg_img=image(bg).copy()
            require(bg_img.size==(1194,672),bg)
            panel,sx,sy = frame_scene(bg_img,case,r,p,q,sparks)
            shots[key]=(panel,t,[(k,x-sx,y-sy,d) for k,x,y,d in sparks])
    return shots,manifest


LABELS=[("hit","普攻命中"), ("whiff","空挥"), ("vanish","击杀"), ("bell","钟声打断"),
        ("block","普通挡"), ("perfect","精准挡"), ("back","背向受击"), ("hurt","地面受击"),
        ("launch","起跳"), ("land","落地"), ("air","空中受击"), ("reset","取消跳跃"),
        ("repel","破势被拒"), ("interrupt","破势打断"), ("phase","首领转阶段"), ("stun","撞墙眩晕")]


def draw_contact(shot,ms):
    blank,t,events=shot
    panel=blank.copy()
    for key,x,y,d in events:
        spec=clips[key]
        if ms<0 or ms>=spec["play_ms"]:continue
        cell=image(fx/key/spec["files"][ms//spec["frame_ms"]])
        ox,oy=spec["origin"]
        if d<0:
            cell=ImageOps.mirror(cell); ox=cell.width-ox
        left,top=x-ox,y-oy
        box=cell.getbbox()
        require(0<=left+box[0] and left+box[2]<=panel.width and 0<=top+box[1] and top+box[3]<=panel.height,(key,x,y,ms,box))
        panel.alpha_composite(cell,(left,top))
    return panel.convert("RGB")


def output_images(shots,dest):
    font_path=Path("C:/Windows/Fonts/msyh.ttc")
    fn=ImageFont.truetype(str(font_path),16) if font_path.is_file() else ImageFont.load_default(size=15)
    sm=ImageFont.truetype(str(font_path),12) if font_path.is_file() else ImageFont.load_default(size=12)
    def board(ms):
        page=Image.new("RGB",(1344,1186),"#10192a"); pen=ImageDraw.Draw(page)
        pen.text((16,12),"F2     /     事件挂点     ·     定格动作，独立播放特效" if font_path.is_file() else "F2    /    CONTACT POSES",fill="#f1d699",font=fn)
        pen.text((990,14),"M4     /     120 Hz     /     B1     /     32 PPU",fill="#a2cfda",font=sm)
        for i,(k,name) in enumerate(LABELS):
            x=14+(i%4)*332; y=48+(i//4)*284
            pen.rectangle((x,y,x+319,y+29),fill="#202f49")
            pen.text((x+9,y+4),name if font_path.is_file() else k.upper(),font=fn,fill="#f4eee4")
            pen.text((x+196,y+7),f"{k.upper()}    T{shots[k][1]:03d}",font=sm,fill="#97c8e9")
            elapsed = (90 if k in ("phase","land","launch","stun","bell") else 0) if ms is None else ms
            page.paste(draw_contact(shots[k],elapsed),(x,y+30))
        return page
    board(None).save(dest/"contacts.png")
    off=board(-1)
    off.save(dest/"without.png")
    times=sorted({-120}|{j*spec["frame_ms"] for spec in clips.values() for j in range(len(spec["files"])+1)})
    frames=[]; holds=[]
    for i,ms in enumerate(times):
        frame=board(ms)
        if i==len(times)-1:require(frame.tobytes()==off.tobytes(),"residual effect")
        length=times[i+1]-ms if i+1<len(times) else 300
        if frames and frames[-1].tobytes()==frame.tobytes():holds[-1]+=length
        else:frames.append(frame);holds.append(length)
    for file,speed in (("contacts.apng",1),("slow.apng",4)):
        frames[0].save(dest/file,format="PNG",save_all=True,append_images=frames[1:],duration=[x*speed for x in holds],loop=0,disposal=0,blend=0)
        with Image.open(dest/file) as decoded:
            require(decoded.n_frames==len(frames),file)
            for n,f in enumerate(frames):
                decoded.seek(n)
                require(decoded.convert("RGB").tobytes()==f.tobytes() and decoded.info["duration"]==holds[n]*speed,(file,n))


def run():
    args=argparse.ArgumentParser();args.add_argument("--write",action="store_true");write=args.parse_args().write
    stamp,trace=simulate()
    samples,logs=collect(trace)
    for spec in clips.values():
        require(spec["ppu"]==32 and not spec["loop"] and spec["play_ms"]==len(spec["files"])*spec["frame_ms"],spec)
        for file in spec["files"]:
            im=image(fx/spec["id"]/file)
            require(im.size==(128,128) and im.getbbox() and im.getchannel("A").getextrema()[0]==0,file)
    require(len(clips)==11 and sum(len(spec["files"]) for spec in clips.values())==97,"fx count")
    shots,manifest=capture(samples,logs)
    print("ANCHORS",[(r["case"],r["clip"],r["tick"],r["x"],r["y"],r["method"]) for r in manifest],flush=True)
    require(len(shots)==16 and len(manifest)==21 and {r["clip"] for r in manifest}==set(clips),"coverage")
    keyed={(r["case"],r["clip"]):r for r in manifest}
    require(keyed["reset","launch"]["end_tick_exclusive"]==29,"reset must truncate dust")
    require(keyed["hurt","hurt"]["y"]-keyed["air","hurt"]["y"]==round(float(samples["air"][93]["lift"])),"air offset")
    require(keyed["jump","launch"]["x"] < keyed["jump","land"]["x"] and keyed["jump","launch"]["y"]==keyed["jump","land"]["y"],"dust moved vertically")
    require(keyed["block","block"]["hero"]!=keyed["perfect","perfect"]["hero"],"guard pose was reused")
    event_map = getcsv(OUT/"event-map.csv")
    require({r["event"]:r["clip"] for r in event_map if r["clip"]}=={t:k for t,k in triggers.items() if ":" not in t}, "event mapping drift")
    # Machine-readable attachment data references original transparent PNGs only.
    atlas={key:{"frame_ms":row["frame_ms"],"origin":row["origin"],"ppu":row["ppu"],"loop":False,
                "files":[rel(fx/key/file) for file in row["files"]]} for key,row in clips.items()}
    interface=dump({"coordinates":"1194x672, screen x right y down, native pixels, simulation tick 120 Hz, project-relative PNG paths", "tick_hz":120,
                    "clips":atlas,"events":manifest})
    with tempfile.TemporaryDirectory(dir=OUT,prefix="review-") as tmp:
        dest=Path(tmp).resolve();require(dest.parent==OUT,"bad output")
        output_images(shots,dest)
        for p in [SOURCE/"trace.ps1", SOURCE/"Fixture.cs", SOURCE/"replay.py", SOURCE/"banks.py",SOURCE/"contact.mjs",OUT/"event-map.csv",OUT/"verify.py"]:record(p)
        (dest/"trace.csv").write_text(trace,encoding="utf-8",newline="\n")
        (dest/"index.json").write_text(interface,encoding="utf-8",newline="\n")
        (dest/"anchors.csv").write_text(to_csv(manifest),encoding="utf-8",newline="\n")
        (dest/"inputs.json").write_text(dump(fingerprints),encoding="utf-8",newline="\n")
        stats={"journeySha256":stamp,"cases":len(samples),"witnesses":len(shots),"rows":sum(map(len,samples.values())),"spawns":len(manifest),"fxFiles":97,
               "clips":len(clips),"tickHz":120,"X":{"tick":35,"before":70,"after":58,"damage":12},"events":logs,
               "limits":"M4 combat fixtures with frozen native event poses, not Unity, real-time animation or target-specific Hit telemetry.",
               "outputs":{("render/" if p.name=="index.json" else "review/")+p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir()}}
        (dest/"checks.json").write_text(dump(stats),encoding="utf-8",newline="\n")
        for p in dest.iterdir():
            tgt=OUT/("render" if p.name=="index.json" else "review")/p.name
            if write:tgt.write_bytes(p.read_bytes())
            require(tgt.is_file() and p.read_bytes()==tgt.read_bytes(),f"Review changed {tgt.name}")
    print("PASS",stamp,"M4 fixtures",len(samples),"contacts",len(manifest),"sheets and APNG readback")

if __name__=="__main__":run()
