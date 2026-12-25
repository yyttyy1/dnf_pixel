# Native-scale B1 contact poses. All pivots are source edge coordinates; never normalize by canvas width.
import csv, json, hashlib
from functools import lru_cache
from PIL import Image, ImageOps
from replay import ROOT, ART, HERO

fingerprints = {}


def rel(p):
    return p.relative_to(ROOT).as_posix()


def record(p):
    fingerprints[rel(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    return p


def getjson(p):
    return json.loads(record(p).read_text(encoding="utf-8-sig"))


def getcsv(p):
    with record(p).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


@lru_cache(None)
def image(p):
    with Image.open(record(p)) as im:
        im.load()
        return im.convert("RGBA")


def select(rows, key, ms):
    return next(r for r in rows if float(r[key]) <= ms < float(r[key])+float(r["hold_ms"]))


class Plate:
    def __init__(self, path, ground, root, flip=False):
        self.file, self.im, self.flip = path, image(path), flip
        x,y = root
        if flip:
            x = self.im.width-x
            self.im = ImageOps.mirror(self.im)
        self.xy = (round(ground[0])-x, round(ground[1])-y)
        self.foot = (self.xy[0]+x, self.xy[1]+y)

    def at(self, xy):
        x,y = xy
        return (self.xy[0]+(self.im.width-1-x if self.flip else x), self.xy[1]+y)

    def opaque(self, xy):
        x,y = xy[0]-self.xy[0], xy[1]-self.xy[1]
        return 0<=x<self.im.width and 0<=y<self.im.height and self.im.getpixel((x,y))[3]>0

    def draw(self, canvas):
        canvas.alpha_composite(self.im,self.xy)


fx = ART/"F2/render"
clips = {x["id"]:x for x in getjson(fx/"index.json")}
triggers = {x["trigger"]:x["id"] for x in clips.values()}
hit = HERO/"H7/clean-b"
breaker = HERO/"H9/clean-b"
guard = HERO/"H10/clean-b"
hurt = HERO/"hit-v3/clean-b"
jump = HERO/"jump-v3/clean-b"
watch = ART/"E1/edge-v02"
stones = ART/"E2"
boss = ART/"E3"
watch_data = getjson(watch/"frames.json")
stone_data = getcsv(stones/"timing.csv")
boss_data = getjson(boss/"timeline.json")


def hero(r, case, ms):
    side = int(r["facing"])<0
    foot = (float(r["x"]),float(r["y"])-float(r["lift"]))
    pts = {}
    root = (128,180)
    if case in ("hit","whiff","vanish"):
        pose = select(getcsv(hit/"timing.csv"), "source_frame", 249)
        path = hit/pose["full"]
        pts = {k:json.loads(pose[k]) for k in ("Guard","Tip")}
    elif case in ("phase","repel","interrupt"):
        pose = select(getcsv(breaker/"frames.csv"), "source_frame", 343)
        path = breaker/pose["file"]
        pts = {k:[int(pose[k+"_"+ax]) for ax in "xy"] for k in ("Guard","Tip")}
    elif case in ("block","perfect"):
        elapsed = float(r["progress"])*(160 if case=="block" else 150)+(150 if case=="block" else 0)
        pose = select(getjson(guard/"anchors.json")["frames"], "source_frame", elapsed)
        path = guard/pose["file"]
        pts["Guard"] = pose["measured"]["Guard"]
    elif case in ("hurt","back","air"):
        pose = getjson(hurt/"playback.json")["hurt"][0]
        path = hurt/pose["image"]
        neck,waist = (pose["points"][k] for k in ("neck","waist"))
        pts["Chest"] = [round((a+b)/2) for a,b in zip(neck,waist)]
    elif case in ("jump","reset"):
        rows = getcsv(jump/"frames.csv")
        if ms==560:
            pose = next(row for row in rows if float(row["ms"])==560)
        else:
            pose = select(rows,"ms",ms)
        path = jump/pose["png"]
    else:
        path = ROOT/"Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png"
        root=(64,116)
    p = Plate(path,foot,root,side)
    return p,{name:p.at(xy) for name,xy in pts.items()}


def enemy(r, case):
    xy = float(r["ex"]),float(r["ey"])
    flip = int(r["dir"])>0
    ms = float(r["state_ms"])
    if r["id"].startswith("gatekeeper"):
        name = {"stun":"p2_wall_stun", "phase":"p2_phase", "repel":"p1_gate_slam", "interrupt":"p1_break", "bell":"p1_bell"}[case]
        pose = select(boss_data["clips"][name],"clip_ms",ms)
        p = Plate(boss/pose["file"],xy,pose["origin"],flip)
        # Use the eye line and last sole as landmarks; crest uses the actual occupied top edge.
        eye = p.at(pose["eye"])
        chest = (round((p.foot[0]+eye[0])/2),round(eye[1]+(p.foot[1]-eye[1])*.35))
        crown = (eye[0],p.xy[1]+p.im.getbbox()[1]-18)
        return p,{"Chest":chest,"Crown":crown}
    if r["id"].startswith("watcher"):
        clip = {"Warning":"warning", "Attacking":"active", "Recovering":"recover", "Approaching":"move"}.get(r["state"],"idle")
        frames = watch_data["clips"][clip]
        pose = select(frames,"start_ms",ms%watch_data["duration_ms"][clip])
        return Plate(watch/pose["file"],xy,pose["root"],flip),{}
    clip = "move" if case=="vanish" else "recover"
    pool = [x for x in stone_data if x["clip"].startswith(clip)]
    if not pool:
        pool=[x for x in stone_data if x["state"].lower().startswith(clip)]
    # Only the state at the release tick is visible on the E2 cards. Death contact
    # uses the moving silhouette for the intersection study but hides it in the panel.
    pose=pool[0]
    return Plate(stones/pose["source_frame"],xy,(int(pose["root_x"]),int(pose["root_y"])),flip),{}


def blade(hero, foe, pts):
    a,b=pts["Guard"],pts["Tip"]
    n=max(abs(i-j) for i,j in zip(a,b))
    line = [(round(a[0]+(b[0]-a[0])*i/n),round(a[1]+(b[1]-a[1])*i/n)) for i in range(n+1)]
    mask_path = (hero.file.parent / "masks/Weapon.png" if hero.file.name=="Full.png"
                 else breaker/"pixel"/hero.file.stem/"masks/Weapon.png")
    visible = image(mask_path)
    if hero.flip:visible=ImageOps.mirror(visible)
    def blade_pixel(pt):
        return hero.opaque(pt) and visible.getpixel((pt[0]-hero.xy[0],pt[1]-hero.xy[1]))[3]>0
    # Exclude the guard itself; the bind is between exposed blade and enemy.
    common = [p for p in line[1:] if blade_pixel(p) and foe.opaque(p)]
    if common:
        return common[0], "guard_to_tip_first_overlap"
    # No invented hit coordinate. Keep the flash at the visible blade tip and disclose the absence of overlap.
    return next(p for p in reversed(line) if blade_pixel(p)), "visible_blade_only"
