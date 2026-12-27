"""Install into an unfrozen V15 copy after P48 and P50. Preflight every edit."""
import csv
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
RT = Path('Assets/Campaign/Runtime')
CLIPS = Path('Assets/Resources/CampaignSounds')


def apply(project):
    root = Path(project).absolute()
    if (root.resolve(strict=True) != root or not any(root.is_relative_to(TMP / name)
            for name in ('p4-prep-p69', 'p4-v15-join')) or (root.parent / 'candidate.sha256').exists()):
        raise ValueError('Need an independent P69 or V15-Join project copy')
    adventure = root / RT / 'Adventure'
    bank = root / CLIPS
    if not any((root/RT).rglob('ReviewPanel.cs')) or not any((root/RT).rglob('MirrorFrame.cs')):
        raise ValueError('Install P48 and P50 first')
    files = {}

    def add(path, data):
        if path.exists() or path.is_symlink() or path in files:
            raise ValueError('P69 collision: '+path.name)
        files[path] = data

    def edit(file, anchor, replacement):
        path = adventure / (file+'.cs')
        raw = files[path] if path in files else path.read_bytes()
        nl = b'\r\n' if b'\r\n' in raw else b'\n'
        key = anchor.encode().replace(b'\n', nl)
        if raw.count(key) != 1:
            raise ValueError('P69 stale anchor: '+file+': '+anchor)
        files[path] = raw.replace(key, replacement.encode().replace(b'\n', nl))

    def guid(path):
        return sha256(('dnf_pixel:P69:'+path.name).encode()).hexdigest()[:32]

    listener = adventure / 'MirrorSounds.cs'
    add(listener, (HERE/'Runtime'/listener.name).read_bytes())
    add(listener.with_suffix('.cs.meta'), f'fileFormatVersion: 2\nguid: {guid(listener)}\n'.encode())
    template = (bank/'UiConfirm.wav.meta').read_text('utf8')
    old, = [line for line in template.splitlines() if line.startswith('guid: ')]
    rows = []
    for row in csv.DictReader((HERE/'bank.csv').read_text('utf8').splitlines()):
        name = row['id']
        if not name.isascii() or not name.isalpha() or not name.startswith(('Mirror', 'UiMirror')):
            raise ValueError(name)
        dest = bank / (name+'.wav')
        raw = (HERE/'Wav'/dest.name).read_bytes()
        if sha256(raw).hexdigest() != row['sha256'] or f'"{name}"' in (adventure/'SoundBank.cs').read_text('utf8'):
            raise ValueError('P69 broken or duplicate asset: '+name)
        add(dest, raw)
        add(dest.with_suffix('.wav.meta'), template.replace(old,'guid: '+guid(dest)).encode())
        rows.append(f'            "{name}" => ({int(row["rank"])}, {int(row["ms"])}),\n')
    anchor = '            _ => (4,0)'
    edit('SoundBank', anchor, ''.join(rows)+anchor)
    anchor = 'else if (item.id=="StopPreview")'
    edit('CampaignSounds', anchor, 'else if (item.id=="StopMirror") MirrorSounds.Stop(mixer);\n                    '+anchor)
    anchor = 'if (ms==0) return false;'
    edit('CampaignMixer', anchor, anchor+'\n            if (!MirrorSounds.TakeVoice(this,id)) return false;')

    edit('MirrorVisit', 'using DnfPixel.MirrorHall;', '''using DnfPixel.MirrorHall;
using DnfPixel.MirrorTrace;
using System.Collections.Generic;''')
    edit('MirrorVisit', 'readonly MirrorRun run;', '''readonly MirrorRun run;
            internal readonly MirrorSounds Audio;''')
    edit('MirrorVisit', 'this.hud=hud;', '''this.hud=hud;
                Audio=new MirrorSounds(hud.game.Sound);''')
    edit('MirrorVisit', 'run.Retry();', 'Audio.Clear(); run.Retry();')
    edit('MirrorVisit', 'hud.OnMirrorTick(id,run.Frame);', 'Audio.Push(run.Frame); hud.OnMirrorTick(id,run.Frame);')
    edit('MirrorVisit', 'hud.OnMirrorTick(id,f);', 'Audio.Push(f); hud.OnMirrorTick(id,f);')
    edit('MirrorVisit', 'public void Dispose() { clock.Clear(); }', 'public void Dispose() { Audio.Dispose(); clock.Clear(); }')
    edit('MirrorVisit', 'readonly MirrorVisit screen;', '''readonly MirrorVisit screen;
            // Call from the accepted snapshot pump, never OnGUI. One panel per RunId.
            internal void Listen(MirrorFrame? frame,IReadOnlyList<MirrorEvent> recent)
            {
                if (frame.HasValue) screen.Audio.Push(frame.Value,recent);
            }
            internal void BindReview(ReviewPanel panel) => screen.Audio.Bind(panel);''')
    edit('MirrorVisit', 'partial void OnMirrorTick(string runId, MirrorFrame frame);', '''partial void OnMirrorTick(string runId, MirrorFrame frame);
        internal void BindMirrorReview(ReviewPanel panel)
        {
            if (world.Ferries.Visit is MirrorVisit visit) visit.Audio.Bind(panel);
        }''')

    for path in files:
        if path.resolve() != path or path.is_symlink() or (path.exists() and path.stat().st_nlink != 1):
            raise ValueError('Not an independent copy: '+str(path))
    for path,data in files.items():
        path.write_bytes(data)
    return files


if __name__ == '__main__':
    print('P69 files:',len(apply(sys.argv[1])))
