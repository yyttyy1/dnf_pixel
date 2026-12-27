"""Overlay for the V14 join owner, after P57 / P56 / P46 and optional P51, before P52."""
from pathlib import Path
from hashlib import sha256
import re

HERE = Path(__file__).resolve().parent
PREP = HERE.parent
TMP = HERE.parents[3]/'tmp'
RT = Path('Assets/Campaign/Runtime')
P62 = PREP/'P62/atlas/06A.png'
FESTIVAL = PREP/'P63/Resources/TownV02/Festival'

def read(file): return file.read_text('utf-8-sig')
def changed(s, old, new):
    if s.count(old) != 1: raise ValueError('missing/ambiguous anchor: '+old)
    return s.replace(old, new)

def apply(project):
    project = Path(project).resolve(strict=True)
    if project.name != 'Project' or not project.is_relative_to(TMP) or not project.relative_to(TMP).parts[0].startswith(('p4-prep-p', 'p4-v14-', 'p4-v15-')):
        raise ValueError('use a disposable .agents/tmp/.../Project copy')
    runtime = project/RT
    adv = runtime/'Adventure'
    out = {}
    def text(path, s): out[path] = s.encode('utf8')
    def add(file, data=None, template=None):
        if file.exists() or Path(str(file)+'.meta').exists(): raise ValueError('already exists: '+str(file))
        guid = sha256(('dnf_pixel:P45:'+file.relative_to(project).as_posix()).encode()).hexdigest()[:32]
        if data is not None: out[file] = data
        meta = 'fileFormatVersion: 2\nguid: '+guid+'\n'+('folderAsset: yes\n' if data is None else '')
        if template: meta = re.sub('guid: [0-9a-f]{32}', 'guid: '+guid, read(template), count=1)
        text(Path(str(file)+'.meta'), meta)

    path = adv/'CampaignTown.cs'
    s = changed(read(path),'ActiveSite = null;', 'EndLantern();\n            ActiveSite = null;')
    s = changed(s,'if (dialog.Count == 1) SiteTab = tab;', 'if (journal) OfferLantern();\n                    if (dialog.Count == 1) SiteTab = tab;')
    s = changed(s,'var item = dialog[index];', 'if (PickLantern(index)) return;\n            var item = dialog[index];')
    text(path, s)
    path = adv/'CampaignHud.cs'
    s = changed(read(path),'if (tab == 5) { StreetMap(); return; }', '''if (game.ActiveSite == "notice_board" && game.Festival?.Open == true) { DrawLanternNotice(); return; }
            if (tab == 5) { StreetMap(); return; }''')
    text(path, s)
    path = adv/'TownCanvas.cs'
    s = changed(read(path), 'DrawSouth(world, -2*f.X, -2*f.Y, 2);', '''DrawFestival(world.StreetLamps, dest, uv);
            DrawSouth(world, -2*f.X, -2*f.Y, 2);''')
    s = changed(s, 'internal void Overview(WorldDriver world)', '''internal void Overview(WorldDriver world) => Overview(world, world.StreetLamps, false);
        internal void Overview(WorldDriver world, DnfPixel.SideAdventures.LanternScene scene, bool preview)''')
    s = changed(s, 'var r=new Rect(160,90,960,540);', '''int left = preview ? 626 : 160, top = preview ? 128 : 90;
            float scale = preview ? .375f : .625f;
            var r=new Rect(left,top,1536*scale,864*scale);''')
    s = changed(s, 'DrawChapterDecorations(world, 160, 90, .625f);', 'DrawChapterDecorations(world, left, top, scale);')
    s = changed(s, 'DrawLandmarks(world.Rumors, 160, 90, .625f);', '''DrawLandmarks(world.Rumors, left, top, scale);
            DrawFestival(scene, r, new Rect(0,0,1,1));
            if (preview) return;''')
    s = changed(s, 'DisposeQuay();', '''foreach (var lamp in flowerLamps) if (lamp) UnityEngine.Object.Destroy(lamp);
            DisposeQuay();''')
    text(path, s)

    path = runtime/'Features/residents/ResidentStreet.cs'
    s = changed(read(path),'static class ResidentStreet','static partial class ResidentStreet')
    s = changed(s, 'var image = Art(i, false);', 'var image = StreetImage(i, world.GuardInFestivalDress, out bool idle);')
    lo = s.index('int count = HasIdle[i] ? IdleCount : 4;')
    hi = s.index('\n',s.index('GUI.DrawTextureWithTexCoords(rect, image,',lo))
    s = changed(s,s[lo:hi],'DrawIdle(i, image, idle, rect);')
    p51 = 'ResidentModView.Resolve(' in s
    if p51:
        s = changed(s, '                image = ResidentModView.Resolve(ResidentStories.People[i].id, DefaultSkin(ResidentStories.People[i].id), image, HasIdle[i]);\n', '')
        s = changed(s, 'ResidentStreet.DefaultSkin(npc.id)', 'ResidentStreet.ActiveSkin(npc.id, world.GuardInFestivalDress)')
    text(path, s)
    sub = Path('Features/lanternTown')
    add(runtime/sub)
    for src in (HERE/'Runtime'/sub).glob('*.cs'):
        s = read(src)
        if p51 and src.name == 'LanternView.cs':
            s = changed(s,'// P51 optional skin resolver','if (skin != null) image = ResidentModView.Resolve(id, skin, image, idle);')
        add(runtime/sub/src.name,s.encode())
    res = project/'Assets/Resources'
    suit = res/'P4/idle/06A.png'
    if suit.exists() and suit.read_bytes() != P62.read_bytes(): raise ValueError('06A drift')
    if not suit.exists() or not Path(str(suit)+'.meta').exists():
        if suit.exists() and p51 and not Path(str(suit)+'.meta').exists():
            guid = sha256(('dnf_pixel:P45:'+suit.relative_to(project).as_posix()).encode()).hexdigest()[:32]
            text(Path(str(suit)+'.meta'), re.sub('guid: [0-9a-f]{32}', 'guid: '+guid, read(res/'P4/idle/06B.png.meta'),count=1))
        else: add(suit, P62.read_bytes(), res/'P4/idle/06B.png.meta')
    lamps = res/'TownV02/Festival'
    add(lamps)
    for image in ['copper_leaf.bytes','paper_kite.bytes']:
        add(lamps/image, (FESTIVAL/image).read_bytes(), lamps.parent/'chapter_decor.bytes.meta')
    for file, data in out.items():
        if file.resolve() != file or (file.exists() and file.stat().st_nlink != 1): raise ValueError(file)
    for file, data in out.items():
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
    return out
