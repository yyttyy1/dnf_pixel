"""Build and replay a fresh, private copy of the M4 .NET candidate. No Unity I/O."""
from pathlib import Path
import hashlib
import json
import os
import subprocess

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[2] / 'tmp'
SOURCE = TMP / 'm4-play-audio-join/Candidate'
OUT = TMP / 'm4-sfx-routing-fix'
BANK = HERE.parent / 'sfx-demo/bank.json'


def patch(source: str) -> str:
    """Pure source transform. Fail on upstream drift instead of silently dropping an edit."""
    changes = [
        ('HashSet<string> dedupe', 'HashSet<SfxEvent> dedupe'),
        ('public bool Enabled { get; private set; } = true;',
         'public bool Enabled { get; private set; }'),
        ('public void ApplyMix(AudioMix mix) { Enabled = mix.SfxGain > 0 && Focused && DeviceAvailable; if (!Enabled) dedupe.Clear(); }',
         'public void ApplyMix(AudioMix mix) => Enabled = mix.SfxGain > 0;'),
        ('public bool Push(SfxEvent e)\n    {\n        if (!Enabled || !Focused || !DeviceAvailable) return false;',
         '''public bool Push(SfxEvent e) => Push(e, null);
    internal bool Push(SfxEvent e, Predicate<PlayedSfx>? admit)
    {
        if (!dedupe.Add(e) || !Enabled || !Focused || !DeviceAvailable) return false;'''),
        ('SfxKind.Perfect or SfxKind.BreakSuccess or SfxKind.RoomClear',
         '''SfxKind.BreakFailed or SfxKind.RepairSuccess or SfxKind.RepairFailed or
            SfxKind.DeliverySuccess or SfxKind.DeliveryFailed or SfxKind.CraftSuccess or SfxKind.CraftFailed or
            SfxKind.Perfect or SfxKind.BreakSuccess or SfxKind.RoomClear'''),
        ('''var key = $"{e.Round}:{e.Step}:{e.Source}:{e.Kind}:{e.Detail}";
        if (!dedupe.Add(key)) return false;
        played.Add(new PlayedSfx(e, priority, priority == SfxPriority.A));''',
         '''var sound = new PlayedSfx(e, priority, priority == SfxPriority.A);
        if (admit != null && !admit(sound)) return false;
        played.Add(sound);'''),
        ('public void NotifyWarning(double now)',
         '''public void CancelWarning() { WarningDuck = false; warningUntil = 0; }
    public void NotifyWarning(double now)'''),
    ]
    for before, after in changes:
        if source.count(before) != 1:
            raise ValueError(f'candidate changed at {before[:50]}')
        source = source.replace(before, after)
    return source


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    files = [SOURCE / 'Program.cs', SOURCE / 'M4AudioJoin.csproj', BANK]
    inputs = {p.name: digest(p) for p in files}
    original = files[0].read_text(encoding='utf-8-sig')
    candidate = patch(original)
    project = files[1].read_text(encoding='utf-8-sig')
    if OUT.resolve() != OUT:
        raise SystemExit('private output redirected')
    OUT.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, 'TMP': str(OUT), 'TEMP': str(OUT),
           'M4_AUDIO_JOIN_RESULT': str(OUT / 'original-18.json'),
           'DOTNET_CLI_TELEMETRY_OPTOUT': '1'}
    for folder, code, entry in [('Baseline', original, 'Probe'), ('Candidate', candidate, 'Replay')]:
        dest = OUT / folder
        dest.mkdir(exist_ok=True)
        (dest / 'Program.cs').write_text(code, encoding='utf-8')
        (dest / 'Probe.cs').write_text((HERE / 'Probe.cs').read_text(encoding='utf-8'), encoding='utf-8')
        if entry == 'Replay':
            for name in ('SfxOutput.cs', 'Replay.cs'):
                (dest / name).write_text((HERE / name).read_text(encoding='utf-8'), encoding='utf-8')
        (dest / 'M4AudioJoin.csproj').write_text(project.replace('</PropertyGroup>',
            f'  <StartupObject>DnfPixel.M4AudioJoin.{entry}</StartupObject>\n  </PropertyGroup>'), encoding='utf-8')
        subprocess.run(['dotnet', 'run', '--project', str(dest / 'M4AudioJoin.csproj'),
                        '--', str(BANK), str(OUT)], check=True, cwd=dest, env=env)
    if inputs != {p.name: digest(p) for p in files}:
        raise SystemExit('upstream changed during replay; rerun')
    report = json.loads((OUT / 'routing.json').read_text(encoding='utf-8'))
    report['inputsSha256'] = inputs
    report['candidateSha256'] = digest(OUT / 'Candidate/Program.cs')
    report['originalChecks'] = json.loads((OUT / 'original-18.json').read_text(encoding='utf-8'))['checks']
    if len(report['originalChecks']) != 18:
        raise SystemExit('upstream suite changed')
    (OUT / 'verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
