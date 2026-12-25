"""Offline verification: python -B verify.py. Requires Pillow, Node and PowerShell 7."""
from array import array
from collections import deque
from itertools import groupby
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from uuid import uuid4

sys.dont_write_bytecode = True
from apply import AGENTS, HERE, NAV, OWN, TMP, TOWN, install, read_v02, red_masks


def routes(mask, state, nav, results):
    """Find independent four-way paths from spawn. Collapse straight runs to stress long deltas."""
    width = nav['width']
    index = lambda p: p['y'] * width + p['x']
    start = index(nav['spawn'])
    prev = array('i', [-1]) * len(mask)
    prev[start] = start
    queue = deque([start])
    count = 0
    while queue:
        p = queue.popleft()
        count += 1
        # The measured masks have at least 28 px of solid border.
        for q in (p-1, p+1, p-width, p+width):
            if mask[q] == 255 and prev[q] < 0:
                prev[q] = p
                queue.append(q)
    assert count == mask.count(255) == results['states'][state]['reachable']
    for site in nav['interactables']:
        pos = index(site['approach'])
        steps = []
        while pos != start:
            assert prev[pos] >= 0
            steps.append(pos - prev[pos])
            pos = prev[pos]
        assert len(steps) == results['states'][state]['interactions'][site['id']]['steps']
        points = []
        for delta, same in groupby(reversed(steps)):
            pos += sum(same)
            points.extend([pos % width, pos // width])
        yield [state, site['id'], *points]
    if state == 'repaired':
        west = results['testPaths']['repairedWest']
        yield [state, 'west', 720, 466, *(v for point in west + west[-2::-1] for v in point)]
    print(state, count, 'reachable, nine shortest paths', flush=True)


def main():
    work = OWN / ('run-' + uuid4().hex)
    if work.resolve() != work:
        raise ValueError('Linked test directory')
    scripts = work / 'Project/Assets/Scripts'
    adventure = scripts / 'Adventure'
    adventure.mkdir(parents=True)
    print(work, flush=True)
    os.environ.update(TEMP=str(work), TMP=str(work), TMPDIR=str(work))
    src = TMP / 'm4-play-build/Project/Assets/Scripts/Adventure'
    for name in ('Campaign.cs', 'M4Game.cs'):
        shutil.copyfile(src / name, adventure / name)
    output = install(scripts)
    assert output.read_bytes() == (HERE / output.name).read_bytes()
    try:
        install(scripts)
        raise AssertionError('overwrite')
    except FileExistsError:
        pass
    for path in (AGENTS.parent / 'Assets/Scripts', HERE.parent / 'unity-join', src.parent,
                 TMP / 'm4-play-build-next/Project/Assets/Scripts', TMP / 'm4-unity-join/Project/Assets/Scripts',
                 TMP / 'm4-arbitrary/Project/Assets/Scripts', scripts / '..' / 'Scripts'):
        try:
            install(path)
            raise AssertionError('unsafe destination ' + str(path))
        except ValueError:
            pass
    nav = json.loads(read_v02('nav.json'))
    results = json.loads((NAV / 'validation.json').read_bytes())
    with (work / 'routes.txt').open('x', encoding='ascii') as out:
        for state, mask in zip(('broken', 'repaired'), red_masks()):
            (work / (state + '.bytes')).write_bytes(mask)
            for row in routes(mask, state, nav, results):
                print(*row, file=out)
    with (work / 'trace.txt').open('xb') as trace:
        subprocess.run(['node', HERE / 'trace.cjs', TOWN, work], stdout=trace, check=True)
    print('PASS: guards, 48 Edge legs, 12 interactions', flush=True)
    subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command',
                    "$ErrorActionPreference='Stop'\n"
                    "Add-Type -Path @($env:WALK_SOURCE, $env:WALK_PROBE)\n"
                    "[WalkProbe]::Run($env:WALK_DATA)"], check=True,
                   env=dict(os.environ, WALK_SOURCE=str(output), WALK_PROBE=str(HERE / 'WalkProbe.cs'), WALK_DATA=str(work)))


if __name__ == '__main__':
    main()
