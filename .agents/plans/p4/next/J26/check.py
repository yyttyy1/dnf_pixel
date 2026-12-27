"""Read-only check of the signed J26 integration records. Does not inspect other J26 seats."""
from compose import HERE, WORK, PINS, read, digest, files, require
from proof import LOCKS


def check(base, name):
    index = read(HERE/name)
    for key, value in index.items():
        path = base/key
        require(path.is_relative_to(base) and path.resolve() == path and digest(path) == value, path)
    print(name, len(index), digest(HERE/name), flush=True)


if __name__ == '__main__':
    check(HERE,'evidence.sha256')
    check(HERE.parents[4], 'upstream.sha256')
    check(WORK,'originals.sha256')
    for mode, pin in LOCKS.items():
        folder = WORK if mode == 'development' else WORK/'release'
        expected = read(folder/'candidate.sha256')
        require(digest(folder/'candidate.sha256') == pin and digest(folder/'source.sha256') == PINS[mode], mode)
        baseline = read(folder/'source.sha256')
        require(expected == {**baseline, **read(HERE/f'{mode}.sha256')} == files(folder/'Project'), mode)
        print(mode, len(expected), pin, flush=True)
