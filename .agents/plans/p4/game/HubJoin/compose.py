"""Rebuild the dual-class UI on a frozen V13 in a fresh private directory. No editor, Git or player."""
from pathlib import Path
import argparse, difflib, re, sys, tempfile, zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'V13'))
from join import TMP, V13, RT, ADV, files, listing, manifest, need, once, read, sha, write

WORK = TMP/'p4-game-hubjoin'
PARENT = TMP/'p4-game-v13'
HUB = TMP/'p4-ui-hub/sword-revtwq0e'
ENTRY_PIN = '4e0ee0a7f36601794881288b41880c2326722a7f9f1d2b20dddf04bbf4e29cf8'
HUB_PIN = 'c86bbd6531145c14d6910fa43315ce944907832151519cd07de1a3731de943a6'
MARKET = RT+'Features/Market/'


def atlas(s):
    # Keep the original role gates, F2/F3, lobby pump, closing a connection and both practice tabs.
    s = once(s, s[s.index('EchoHunt = 102'):s.index('        AtlasPage atlas;')], '''EchoHunt = 102,
            HubCharacter = 110, HubItems, HubJournal, HubShop, HubSalvage, HubAuction, HubMail, HubTrade, HubSkills }
''')
    s = once(s, 'if (blocked) return false;', '''if (blocked || UnityKeyboardAdapter.IsDown(keys.Profile.GetKey(InputActionId.Pause))) return false;
            if (HubShortcut()) return true;''')
    s = once(s, '            if (world.Party != null', '''            if (next != TownStylePage && !HubAllowed(next)) return;
            if (world.Party != null''')
    s = once(s, '            CancelRosterForm();', '''            HubFind(atlas)?.Close?.Invoke();
            CancelRosterForm();''')
    s = once(s, '            atlas = next;\n            Fence();', '''            if (atlas == TownStylePage) canvas.ReleasePreviews();
            atlas = next;
            if (atlas == TownStylePage) styleNotice = null;
            Fence();
            HubFind(next)?.Open?.Invoke();''')
    s = once(s, 'if (PreferencesFrame()) return true;', '''if (PreferencesFrame()) return true;
            if (atlas == TownStylePage) { TownStyleKeys(); return true; }''')
    s = once(s, 'if (CancelRosterForm()) { Fence();',
             'if (CancelRosterForm() || HubFind(atlas)?.Back?.Invoke() == true) { Fence();')
    s = once(s, 'TickSummon(Time.unscaledDeltaTime);', 'TickSummon(Time.unscaledDeltaTime);\n            else HubKeys();')
    s = once(s, 'if (clearAtlasFocus) { GUI.FocusControl(null); clearAtlasFocus = false; }',
             'if (atlas == TownStylePage) { DrawTownStyle(); return; }')
    s = once(s, s[s.index('            int visible = 0;'):s.index('atlas == AtlasPage.Lobby && HasExpedition')],
             '            if (HubMenu()) return;\n            Label(318,595,892,')
    return once(s, 'case AtlasPage.Lobby: DrawLobby(area); break;', '''case AtlasPage.Lobby: DrawLobby(area); break;
                    default: HubFind(atlas)?.Draw?.Invoke(area); break;''')


def merge(k, old, new, base):
    if k == ADV+'TownAtlas.cs': return atlas(base)
    # Diff *after* sword Entry, not against J34. Only transplant uniquely matching UI hunks.
    a, b = old.splitlines(True), new.splitlines(True)
    for op, i, j, u, w in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == 'equal': continue
        before, after = ''.join(a[i:j]), ''.join(b[u:w])
        if k == ADV+'CampaignHud.cs' and '城镇风格' in after:
            base = once(base, 'Label(38,28,312,game.Ended ? "旅程已完成" : game.Summoner ? "暮铃镇  /  召唤师" : "暮铃镇   /   铃庭环街",title);',
                        '''Label(33,28,180,game.Ended ? "旅程已完成" : "暮铃镇 · " + CharacterClassCatalog.Name(game.P.classId),body);
                if (Button(219,25,128,"城镇风格")) { SetAtlas(TownStylePage); return; }''')
        elif k == ADV+'CampaignTown.cs' and '冒险手记' in after:
            base = once(base, 'journal ? "冒险手记"', 'journal ? "任务  ·  冒险手记"')
            base = once(base, '查看各章进度与传闻', '查看主线、支线和委托。交付请选下方的委托。')
        elif k == ADV+'QuayHud.cs' and '沿金点' in after:
            base = once(base, before.strip(), after.strip())
        elif base.count(a[i-1]+before+a[j]) == 1:
            base = once(base, a[i-1]+before+a[j], a[i-1]+after+a[j])
        elif before and base.count(before) == 1:
            base = once(base, before, after)
        else:
            base = once(base, a[i-1]+before, a[i-1]+after)
    if k == ADV+'QuayHud.cs':
        base = once(base, 'Key(Interact)+"   摆渡牌', 'RouteKey+"   摆渡牌')
    return base


def from_hub(parent):
    entry = manifest(HUB/'entry.sha256', ENTRY_PIN)
    complete = manifest(HUB/'candidate.sha256', HUB_PIN)
    need(len(complete) == 1557 and len(entry) == 1488 and set(entry) <= set(complete), 'UI manifest')
    delta = {}
    for k, v in complete.items():
        if v == entry.get(k): continue
        data = read(HUB/'Project'/k, v)
        if k in entry:
            need(k in parent and k.startswith(RT) and k.endswith('.cs'), k)
            previous = read(HUB/'before'/k, entry[k])
            original = read(PARENT/'Project'/k, parent[k])
            data = merge(k, previous.decode(), data.decode(), original.decode()).encode()
        else:
            need(k not in parent and k.startswith((MARKET,MARKET[:-1]+'.meta',ADV+'TownStyle','Assets/Resources/TownV02/town_style_')), k)
            if k == MARKET+'TownHub.cs': data = read(HERE/'TownHub.cs')
            if k == MARKET+'StreetRoute.cs':
                data = once(data.decode(), '                "notice_board" =>', '''                "south_ring" when Id.StartsWith("sail:",StringComparison.Ordinal) => "去候钟埠找摆渡牌",
                _ when Id.StartsWith("hunt:",StringComparison.Ordinal) => "回访原址，选择挑战",
                "notice_board" =>''').encode()
        delta[k] = data
    need(len(delta) == 84 and len(delta.keys()-parent.keys()) == 69, 'unexpected UI diff')
    return delta


def parent_index():
    before = manifest(PARENT/'candidate.sha256', V13)
    need(len(before) == 1769 and before == manifest(HERE.parent/'V13/candidate.sha256', V13), 'wrong V13')
    return before


def export(out, delta, before):
    diff = []
    with zipfile.ZipFile(out/'overlay.zip','x') as z:
        for k, data in sorted(delta.items()):
            z.writestr(zipfile.ZipInfo(k), data, compress_type=zipfile.ZIP_DEFLATED)
            if k.endswith('.cs'):
                old = read(PARENT/'Project'/k, before[k]).decode() if k in before else ''
                diff.extend(difflib.unified_diff(old.splitlines(True), data.decode().splitlines(True),
                                                'a/'+k if k in before else '/dev/null','b/'+k))
    write(out/'changes.patch',''.join(diff).encode())


def build(out, from_source):
    need(out.resolve() == out and out.is_relative_to(WORK), out)
    before = parent_index()
    if from_source:
        delta = from_hub(before)
    else:
        changed = manifest(HERE/'delta.sha256')
        with zipfile.ZipFile(HERE/'overlay.zip') as z:
            need(sorted(z.namelist()) == sorted(changed),'overlay entries')
            delta = {k:z.read(k) for k in changed}
        need(changed == {k:sha(v) for k,v in delta.items()}, 'delta drift')
    changed = {k:sha(v) for k,v in delta.items()}
    after = before | changed
    if not from_source:
        need(after == manifest(HERE/'candidate.sha256'), 'expected candidate')
    need(all(v != before.get(k) for k,v in changed.items()), 'empty replacement')
    print(out, 'added',len(after)-len(before), 'changed',len(changed.keys() & before.keys()), flush=True)
    for k in sorted(after):
        src = read(PARENT/'Project'/k, before[k]) if k in before else None
        write(out/'Project'/k, delta.get(k,src))
    need(files(out/'Project') == after, 'independent copy')
    write(out/'delta.sha256',listing(changed))
    write(out/'candidate.sha256',listing(after))
    if from_source: export(out,delta,before)
    print('Built', len(after), sha(listing(after)), flush=True)
    return out/'Project'


def undo(p, out):
    before = parent_index()
    need(out.resolve() == out and out.is_relative_to(WORK), out)
    need(p.resolve() == p and p.is_relative_to(WORK) and p.name == 'Project',p)
    current = files(p)
    need(current == manifest(p.parent/'candidate.sha256') == manifest(HERE/'candidate.sha256'), 'edited copy')
    delta = manifest(HERE/'delta.sha256')
    need(before | delta == current, 'delta mismatch')
    for k,v in before.items():
        write(out/'Project'/k,read((PARENT/'Project' if k in delta else p)/k,v))
    need(files(out/'Project') == before, 'rollback drift')
    write(out/'candidate.sha256',listing(before))
    print('Restored',out,len(before),sha(listing(before)),flush=True)
    return out/'Project'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--from-hub',action='store_true')
    group.add_argument('--undo',type=Path)
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix='undo-' if args.undo else 'build-', dir=WORK))
    if args.undo: undo(args.undo.absolute(), output)
    else: build(output,args.from_hub)
