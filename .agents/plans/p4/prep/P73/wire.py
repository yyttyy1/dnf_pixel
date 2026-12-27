"""Apply P73 only to a disposable staged Project. Both edits are anchored, never whole-file copies."""
from pathlib import Path
from difflib import unified_diff

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3]/'tmp'
RT = Path('Assets/Campaign/Runtime')


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError('P73 anchor drift: '+old[:100])
    return s.replace(old, new)


def span(s, start, end, new):
    left = s.index(start)
    return once(s, s[left:s.index(end,left+len(start))], new)


def rules(n,s):
    if n == 'Campaign.cs':
        s = once(s,'Service = new ProgressionService(config, new ProfileStorage(path), classId);',
                 'journalPath = path;\n            Service = new ProgressionService(config, new ProfileStorage(path), classId);')
        s = span(s, 'string title = step.Trigger switch {','int xp = Routes.Where(',
                 'string title = FirstReport(step.Trigger, way);\n                ')
        s = once(s, 'internal readonly string[] Actions;', 'internal readonly List<JournalTask> Tasks = new List<JournalTask>();\n        internal readonly string[] Actions;')
        s = once(s, 'return book;', 'ListJournalTasks(book, progress);\n            return book;')
    if n == 'CampaignTown.cs':
        s = once(s, 'if (id == TrackedSite) StopTracking();', 'if (id == TrackedSite) ReleaseRumorLead();')
        s = once(s, 'siteOffers.Clear();', 'siteOffers.Clear();\n            leadSource = null;')
    if n == 'WorldDriver.cs':
        s = once(s, 'shortcut = 0; game.StopTracking();', 'shortcut = 0; game.ReleaseRumorLead();')
    if n == 'TownRumors.cs':
        s = once(s,'internal void StopTracking() => TrackedChapter = 0;', '''internal void ReleaseRumorLead() => TrackedChapter = 0;
        internal void StopTracking() { ReleaseRumorLead(); pinnedId = null; leadSource = null; }''')
        s = once(s, 'TrackedChapter = chapter;', 'StopTracking();\n            TrackedChapter = chapter;')
    return s


def hud(n,s):
    if n == 'CampaignHud.cs':
        s = once(s,'if (game.GateLead || trackingRumor || world.Destination >= 0) DrawGateLead();',
                 '''if (trackingRumor || world.Destination >= 0) DrawGateLead();
                else if (game.JournalLead?.Site is string site && site != "atlas") DrawGateLead(site);''')
        s = span(s, '                else\n                {\n                    Label(40,y+3,692,game.GateLead',
                 '                if (near != null)', '                else JournalStreet(y);\n')
        s = once(s,'        int journalChapter;\n', '')
        s = once(s,'journalChapter = Math.Max(0, journal.Current);', '''var focus = journal.Tasks.Find(t => t.CanTrack && game.JournalPinned(t));
            JournalFilter(focus?.Category ?? (game.Ended ? JournalGroup.Rumor : JournalGroup.Main),focus);
            world.JournalInput = JournalKeys;''')
        s = span(s,'        void ShowJournal()','\n    }\n}\n\nnamespace DnfPixel.Adventure', '''        void ShowJournal() => JournalPanel();''')
        s = once(s,'            Label(52,619,1176,game.Message,body,72);','''            if (tab == 4)
                Label(52,619,1176,Key(MoveLeft)+" / "+Key(MoveRight)+" 分类     "+Key(MoveUp)+" / "+Key(MoveDown)+" 选条目     "+Key(Pause)+" 返回    ·    翻阅和追踪不领取奖励",small,72);
            else Label(52,619,1176,game.Message,body,72);''')
    if n == 'BountyHud.cs':
        s = once(s,'        BountyBook bounty;\n','')
        s = once(s,'bounty ??= new BountyBook(config, RosterSavePath(), game.P)', 'game.Marks')
        s = once(s,'!bounty.Ready(bounty.Worn)', '!BookOfMarks.Ready(BookOfMarks.Worn)')
        s = once(s,'Jobs[bounty.Worn]', 'Jobs[BookOfMarks.Worn]')
    if n == 'WhiteStoneHud.cs':
        s = once(s,'void DrawGateLead()', 'void DrawGateLead(string journalSite = null)')
        s = once(s,'(game.TrackedSite ?? (world.Destination', '(journalSite ?? game.TrackedSite ?? (world.Destination')
    if n == 'WorldDriver.cs':
        s = once(s,'internal void Frame(float ms, bool blocked)','internal Action JournalInput;\n        internal void Frame(float ms, bool blocked)')
        s = once(s,'if (shortcut != 0)\n            {\n                keys.Poll();',
                 'if (shortcut != 0 || Panel == 4)\n            {\n                keys.Poll();')
        s = once(s, 'if (keys.IsPressed(Pause)) Close();', 'if (keys.IsPressed(Pause)) Close();\n                else if (Panel == 4) JournalInput?.Invoke();')
    return s


def apply(project):
    project = Path(project).resolve(strict=True)
    if project.name != 'Project' or not project.is_relative_to(TMP) or not any(
            p.startswith('p4-prep-') for p in project.relative_to(TMP).parts[:1]):
        raise ValueError('Use a disposable p4-prep-* / ... / Project under .agents/tmp')
    changed = {}
    patches = {}
    for transform, files in [(rules, ['Adventure/Campaign.cs','Adventure/CampaignTown.cs','Adventure/WorldDriver.cs','Features/j09/TownRumors.cs']),
                             (hud, ['Adventure/CampaignHud.cs','Adventure/WorldDriver.cs','Features/j01/WhiteStoneHud.cs','Features/bounty/BountyHud.cs'])]:
        patch = []
        for name in files:
            path = project/RT/name
            raw = changed.get(path, path.read_bytes())
            text = raw.decode('utf8').replace('\r\n','\n')
            new = transform(path.name, text)
            if new == text: raise ValueError(name)
            label = (RT/name).as_posix()
            patch.extend(unified_diff(text.splitlines(True), new.splitlines(True),'a/'+label,'b/'+label,n=3))
            changed[path] = (new.replace('\n','\r\n') if b'\r\n' in raw else new).encode()
        patches[transform.__name__+'.patch'] = ''.join(patch).encode()
    for src in sorted((HERE/'Runtime').glob('*.cs*')):
        path = project/RT/'Adventure'/src.name
        if path.exists(): raise ValueError('Already staged: '+str(path))
        changed[path] = src.read_bytes()
    for path, raw in changed.items():
        if path.resolve() != path or path.exists() and path.stat().st_nlink > 1: raise ValueError('Linked input: '+str(path))
    for path,raw in changed.items(): path.write_bytes(raw)
    return changed, patches
