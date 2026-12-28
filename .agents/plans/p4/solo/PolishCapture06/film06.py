"""Rehearse and capture the isolated Win64 Chapter IV player with walk-in portals."""
import argparse
import inspect
import json
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'PolishCapture05'))
import film05 as prior
import board
from film05 import film, qa, original, check, digest, replace, old

film.PINS[Path(prior.__file__)] = '78cdcff2a4963f2f70300bfbc7fe33c6f7782e0b85a9f46f7883d11415b7de4d'
film.PINS[Path(board.__file__)] = 'b070b2f4da1c00b16c3a032a662be73cb5592baec9dfc3c8075eb41422a6bb2b'
film.__file__ = __file__
OUT = prior.OUT = film.OUT = qa.TMP / 'polish-film06'
CASE = prior.CASE = film.BUILD / 'run-polish06'
JOIN = qa.TMP / 'polish-join06'
tools = prior.setup
BANK = 'Campaign_Data/resources.assets.resS'
DONOR = film.BUILD / 'run-polish04'
DONOR_SHA = '0ab2d1ab4c98803b2f5e5754b018d59aa7f6a7e7e4e5cd8794741447e6113db4'
PRIVATE_ASSET = OUT / 'preview-i28jlgrk/Player' / BANK


def share_local_bank():
    """Link ONLY the disposable rehearsal's data file, never a build or a user file.

    The existing QA checks still read back both whole trees and compare every hash.
    Fall back to the usual copy if a later edition changed the bank.
    """
    check(digest(DONOR / 'raw.sha256') == DONOR_SHA, DONOR)
    expected = original.load_manifest(DONOR / 'raw.sha256')[BANK]
    source = inspect.getsource(qa.prepare_player)
    source = replace(source, 'copy_function=shutil.copyfile',
                     'copy_function=copy_asset if original.get(BANK)==expected else shutil.copyfile')

    def copy_asset(src, dst):
        path = Path(dst)
        if (path.name == 'resources.assets.resS' and PRIVATE_ASSET.is_file() and
                PRIVATE_ASSET.resolve() == PRIVATE_ASSET and path.resolve() == path and
                path.parents[3] == OUT and not path.exists()):
            os.link(PRIVATE_ASSET, path)
            print('Private asset reused; full copy hashes will be checked', flush=True)
            return dst
        return qa.shutil.copyfile(src, dst)

    scope = dict(vars(qa), copy_asset=copy_asset, BANK=BANK, expected=expected)
    exec(source, scope)
    qa.prepare_player = scope['prepare_player']

GATE = '''                case "GATE":
                    Require(world.Near=="gate" && game.Walking,"not at south gate");
                    Go("ROUTE"); Press(Z); return;'''
ENTER = '''                case "GATE":
                    Require(age<160 && game.Walking && !controls.Paused,"unexpected portal before movement");
                    if (world.Nav.Y > 739) { Press(UpArrow); return; }
                    Trace($"LEAVE_GATE x={world.Nav.X} y={world.Nav.Y}");
                    Go("APPROACH"); Press(DownArrow); return;
                case "APPROACH":
                    Require(age<640,"walk-in gate timeout");
                    if (game.ActiveSite=="gate" && game.SiteRoutes)
                    {
                        Trace($"ON_GATE x={world.Nav.X} y={world.Nav.Y}");
                        Go("ROUTE"); return;
                    }
                    Require(game.Walking,"unexpected panel while approaching gate");
                    Press(DownArrow); return;'''


def driver(text):
    text = replace(text, 'world.Near=="gate" && atlas==AtlasPage.Closed',
                   'world.Nav.X==720 && world.Nav.Y==716 && atlas==AtlasPage.Closed')
    return replace(text, GATE, ENTER)


def setup(run, sparse):
    compiler, play = tools(run, sparse)
    # Wait for a cold D3D11 load even on a heavily loaded disk. This only extends
    # the outer process watchdog. In-game clocks and input timeouts are separate.
    window = replace(inspect.getsource(original.graphics.graphics),
                     'time.monotonic()+240', 'time.monotonic()+900')
    marker = '                        visible = bool(ui.IsWindowVisible(child))'
    window = replace(window, marker, '''                        if observed is None:
                            (log.parent/'child.txt').write_text(str(child),encoding='ascii')
''' + marker)
    scope = dict(play.__globals__)
    exec(window, scope)

    def patch(text, before, after):
        # Only adapt the synthetic input driver; never edit town movement or UI logic.
        if before == 'FightTest(); return;':
            text = driver(text)
        return replace(text, before, after)

    compiler.__globals__['replace'] = patch
    return compiler, scope['graphics']


def preview(folder):
    check(folder.parent == JOIN and folder.name.startswith(('preview-', 'freeze-')) and
          folder.resolve(strict=True) == folder, folder)
    pins = original.load_manifest(folder / 'runtime.sha256')
    OUT.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='preview-', dir=OUT))
    print('Isolated sparse rehearsal', run, flush=True)
    compile_driver, play = setup(run, True)
    hashes = compile_driver(folder / 'Project', run, True)
    sources = json.loads((run / 'sources.json').read_bytes())
    check(all(pins.get(k) == v for k, v in sources.items()) and
          any(k.endswith('ComboArt.cs') for k in sources), folder)
    # Only the private, byte-verified rehearsal bank may be shared within this group.
    exe = qa.prepare_player(DONOR / 'Project/Builds/Campaign', run, hashes)
    qa.seed(run, original.SEED)
    (run / 'Local').mkdir()
    play(exe, run / 'game.log', dict(P4_SOLO_TEST='chapter4', P4_SOLO_NAME='独行实测',
         P4_SOLO_DIR=str(run / 'User/CampaignProfile'), LOCALAPPDATA=str(run / 'Local')))
    log = (run / 'game.log').read_text(encoding='utf8', errors='replace')
    check(' PASS saved ' in log and 'Exception' not in log and 'SOLO FAIL' not in log and
          'count=1696' in log and not (run / 'Local/DnfPixel').exists(), run)
    check((run / 'frames.rgb').stat().st_size == len(prior.PICKS) * old.BYTES, 'sparse output length')
    with (run / 'frames.rgb').open('rb') as src:
        for i, n in enumerate(prior.PICKS):
            old.frame(src, i).save(run / f'frame-{n}.png')
    check_portals(run)
    board.stages(run, run / 'stages.png')
    print('Rehearsal only', run, len(prior.PICKS), flush=True)


def check_portals(run):
    lines = (run / 'game.log').read_text(encoding='utf8', errors='replace').splitlines()
    # The driver calls Go("STEP") before Press(Z), so the adapter records the
    # confirmation under STEP, in the same frame as the ROUTE selection.
    routes = ['C4-01', 'C4-01', 'C4-02', 'C4-02', 'C4-A', 'C4-03', 'C4-03', 'C4-04', 'C4-04']
    events = [s.split(maxsplit=3) for s in lines if s.startswith('SOLO ') and
              any(tag in s for tag in (' LEAVE_GATE ', ' ON_GATE ', ' ROUTE row=',
                                       ' ROUTE adapter=Z', ' STEP adapter=Z'))]
    check(len(events) == 4 * len(routes), ('portal event count', len(events)))
    for i, route in enumerate(routes):
        leave, enter, select, confirm = events[4*i:4*i+4]
        check(leave[2] == 'GATE' and enter[2] == 'APPROACH' and select[2] == 'ROUTE' and
              select[3].split()[0] == 'row=' + route and confirm[2:] == ['STEP', 'adapter=Z'] and
              int(leave[1]) < int(enter[1]) < int(select[1]) == int(confirm[1]),
              ('portal sequence', route, leave, enter, select, confirm))
    print('Chapter 4 walk-in portal confirmations:', len(routes), flush=True)
    return len(routes)


def compare(run, rows, report):
    prior.compare(run, rows, report)
    report['portals'] = check_portals(run)
    board.stages(run, run / 'stages.png')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task', choices=('prepare', 'preview', 'capture', 'evidence', 'movie'))
    parser.add_argument('arg', nargs='?')
    args = parser.parse_args()
    prior.setup = setup
    film.compare = compare
    capture = prior.full_prepare()
    if args.task in ('preview', 'capture'):
        share_local_bank()
    if args.task == 'prepare':
        driver(qa.DRIVER.read_text(encoding='utf-8-sig'))
    elif args.task == 'preview':
        preview(Path(args.arg).absolute())
    elif args.task == 'capture':
        capture(CASE, args.arg)
    else:
        getattr(film, args.task)(Path(args.arg).absolute())


if __name__ == '__main__':
    main()
