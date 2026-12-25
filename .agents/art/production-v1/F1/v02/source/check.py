"""Read back the standalone F1 sheets, reconstruct each preview, and check its exact clock."""
import hashlib,json,math
from PIL import Image,ImageChops,ImageDraw
from read_frames import OUT,ROOT,SIZE,load,read


def rgba(path):
    with Image.open(path) as im:
        assert im.mode=="RGBA",path
        return im.copy()


def readback(k,action,source):
    # JSON keys for S sweep samples are strings after serialization.
    compare={field:value for field,value in action.items() if field not in ("layers","poses")}
    assert compare==json.loads(json.dumps({f:v for f,v in source.items() if f!="poses"})),k
    assert set(action["layers"])=={"back","front"}
    sheets={name:rgba(OUT/path) for name,path in action["layers"].items()}
    for name,sheet in sheets.items():
        assert sheet.getchannel("A").getextrema()[0]==0,(k,name)
    frames=[];rects=set();active=[]
    for pose,raw in zip(action["poses"],source["poses"],strict=True):
        assert {f:v for f,v in pose.items() if f!="rect"}==raw and pose["available"],(k,pose["ms"])
        t=pose["ms"];hold=pose["hold"]
        assert t*2==int(t*2) and hold*2==int(hold*2),(k,t,hold)
        actor=rgba(ROOT/pose["image"]); assert actor.size==SIZE
        mask=Image.new("L",SIZE)
        for rel in pose["masks"]:
            piece=rgba(ROOT/rel); assert piece.size==SIZE
            mask=ImageChops.lighter(mask,piece.getchannel("A"))
        aa=actor.getchannel("A")
        assert mask.getbbox() and aa.getbbox() and not ImageChops.subtract(mask,aa).getbbox(),(k,t,"mask")
        if not hold:
            assert pose["rect"] is None and t==action["end"]
            continue
        x,y,w,h=pose["rect"]
        assert (w,h)==SIZE and x>=0 and y>=0 and x%w==0 and y%h==0 and (x,y) not in rects
        rects.add((x,y))
        assert all(x+w<=s.width and y+h<=s.height for s in sheets.values())
        back,front=(sheets[n].crop((x,y,x+w,y+h)) for n in ("back","front"))
        protected=mask.point(lambda u:255 if u else 0)
        for cx,cy in (pose["main"],pose["off"]):
            ImageDraw.Draw(protected).ellipse((cx-8,cy-8,cx+8,cy+8),fill=255)
        assert not ImageChops.multiply(protected,front.getchannel("A")).getbbox(),(k,t,"occlusion")
        if any(image.getchannel("A").getbbox() for image in (back,front)): active.append(t)
        composite=Image.alpha_composite(Image.alpha_composite(back,actor),front)
        preview=Image.new("RGB",(w*2,h),"#283448")
        preview.paste(actor,(0,0),actor); preview.paste(composite,(w,0),composite)
        frames.append((t,hold,hashlib.sha256(preview.tobytes()).digest()))
    assert active and sum(d for _,d,_ in frames)==action["end"],k
    if k=="D": assert 270 in active and max(active)<310 and any(t==310 for t,_,_ in frames)
    if k=="X": assert min(active)==210
    lengths={}
    for suffix in (["native","slow","hit"] if action["stop"] else ["native","slow"]):
        with Image.open(OUT/"review"/f"{k}-{suffix}.apng") as seq:
            assert seq.n_frames==len(frames) and seq.size==(512,192),(k,suffix)
            total=0
            for i,(t,d,expected) in enumerate(frames):
                seq.seek(i)
                assert hashlib.sha256(seq.convert("RGB").tobytes()).digest()==expected,(k,suffix,t,"pixels")
                want=d*4 if suffix=="slow" else d+(action["stop"] if suffix=="hit" and t==action["event"] else 0)
                got=seq.info["duration"]
                assert math.isclose(got,want,rel_tol=0,abs_tol=0.001),(k,suffix,t,got,want)
                total+=got
        nominal=action["end"]*(4 if suffix=="slow" else 1)+(action["stop"] if suffix=="hit" else 0)
        assert math.isclose(total,nominal,rel_tol=0,abs_tol=0.001)
        lengths[suffix]=total
    return dict(input_poses=len(action["poses"]),frames=len(frames),lit=len(active),first_lit=active[0],last_lit=active[-1],duration_ms=lengths["native"],hitstop_ms=action["stop"],preview_ms=lengths,verified_preview_frames=len(frames)*len(lengths),pixels_same_in_hit_and_miss=True if "hit" in lengths else None)


def run():
    if not __debug__: raise RuntimeError("Checks require assertions")
    specs=load()
    data=read(OUT/"timing.json")
    assert data["pivot"]==[128,192] and data["ppu"]==32 and tuple(data["size"])==SIZE
    assert set(data["actions"])==set(specs)==set("XASD")
    checks={k:readback(k,data["actions"][k],s) for k,s in specs.items()}
    assert sum(v["input_poses"] for v in checks.values())==109 and sum(v["frames"] for v in checks.values())==106
    (OUT/"checks.json").write_text(json.dumps(checks,indent=2)+"\n",encoding="utf-8")
    print(checks)


if __name__=="__main__":run()
