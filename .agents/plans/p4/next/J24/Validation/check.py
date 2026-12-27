"""Run A and B as separate local processes. No editor, player or profile inputs."""
from collections import namedtuple
from contextlib import contextmanager
import subprocess
import time

from prepare import MONO, compile_peer, isolated, require, snapshot
from relay import Relay, listener


FIGHTER = 'hp damage saves rescue x y swing smash leap hurt input'.split()
Raid = namedtuple('Raid', 'round tick core pairs votes timer hold lane flash exposed'.split() +
                  [f'{key}{seat}' for seat in [0, 1] for key in FIGHTER])


class Peer:
    def __init__(self, folder, name):
        self.name = name
        self.folder = folder / name
        self.folder.mkdir()
        self.proc = subprocess.Popen([MONO, folder / 'Seat.exe', name], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, text=True, encoding='utf-8',
                                     cwd=self.folder, env=isolated(self.folder))
        self.cmd('idle')

    def cmd(self, text):
        self.proc.stdin.write(text + '\n')
        self.proc.stdin.flush()
        fields = self.proc.stdout.readline().lstrip('\ufeff').split()
        self.phase, self.seat, self.ready, self.names, self.note, *values = fields
        self.raid = Raid(*map(int, values)) if values else None

    def close(self):
        self.proc.stdin.close()
        require(self.proc.wait(timeout=5) == 0, 'seat failed: ' + self.name)
        require(not list(self.folder.iterdir()), 'unexpected profile or temp output under ' + self.name)


class Pair:
    def __init__(self, host, guest, jitter):
        self.h, self.g = self.peers = host, guest
        self.jitter = jitter
        self.label = host.name + ' hosts ' + ('jitter' if jitter else 'direct')
        self.wire = None

    def step(self, action='idle'):
        if self.wire:
            self.wire.tick()
        for p in self.peers:
            p.cmd(action)

    def until(self, done, action='idle', limit=450):
        for _ in range(limit):
            if done():
                return
            self.step(action)
            if any(p.phase == 'joining' for p in self.peers):
                time.sleep(.002)
        raise RuntimeError(f'{self.label}: {action} timeout: ' +
                           str([(p.phase, p.ready, p.note, p.raid) for p in self.peers]))

    def both(self, phase):
        return all(p.phase == phase for p in self.peers)

    def clear(self):
        require(all(p.ready == '00' and p.raid is None for p in self.peers), 'lingering state')

    @contextmanager
    def connect(self):
        with listener() as sock:
            port = sock.getsockname()[1]
        self.h.cmd(f'host {port}')
        require(self.h.phase == 'joining', 'failed to open room')
        if self.jitter:
            self.wire = Relay(port, self.g)
        else:
            self.g.cmd(f'join {port}')
        try:
            self.until(lambda: self.both('hall'))
            self.clear()
            for seat, p in enumerate(self.peers):
                require(p.seat == str(seat) and p.names == self.h.name + self.g.name, 'wrong seats')
            yield
        finally:
            if self.wire:
                self.wire.close()
                self.wire = None
            for p in self.peers:
                if p.phase != 'off':
                    p.cmd('leave')

    def start(self):
        self.clear()
        for p in self.peers:
            p.cmd('ready')
        self.until(lambda: self.h.ready == self.g.ready == '11')
        self.h.cmd('start')
        self.fresh(1)

    def fresh(self, number):
        self.until(lambda: self.both('playing') and all(p.raid.round == number for p in self.peers))
        for p in self.peers:
            r = p.raid
            require(r.core == 860 and r.hp0 == r.hp1 == 100 and r.tick < 180 and
                    r.pairs == r.votes == r.hold == r.exposed == r.damage0 == r.damage1 ==
                    r.saves0 == r.saves1 == r.rescue0 == r.rescue1 == 0, 'dirty restart')

    def retry(self, first):
        number = self.h.raid.round
        self.peers[first].cmd('retry')
        self.until(lambda: self.both('over') and self.h.raid.votes == self.g.raid.votes == 1 << first)
        require(self.h.raid == self.g.raid, 'one-sided vote mismatch')
        self.peers[1 - first].cmd('retry')
        self.fresh(number + 1)

    def back(self, seat):
        self.peers[seat].cmd('back')
        self.until(lambda: self.both('hall'))
        self.clear()

    def fight(self, action):
        if action.startswith('down'):
            victim = int(action[-1])
            self.until(lambda: all(getattr(p.raid, f'hp{victim}') == 0 and
                                   getattr(p.raid, f'rescue{victim}') > 0 for p in self.peers), action, 1200)
            self.until(lambda: all(getattr(p.raid, f'hp{victim}') == 60 for p in self.peers), action)
        self.until(lambda: self.both('over'), action, 5500)
        r = self.h.raid
        require(r == self.g.raid, f'final mismatch {r} vs {self.g.raid}')
        if action == 'idle':
            require(r.hp0 == r.hp1 == r.pairs == r.damage0 == r.damage1 == 0 and r.core == 860,
                    'expected team wipe')
            return
        saves = {'down0': (0, 1), 'down1': (1, 0), 'attack': (0, 0)}[action]
        require(r.core == 0 and r.damage0 > 0 and r.damage1 > 0 and r.damage0 + r.damage1 == 860
                and r.pairs >= 2 and (r.saves0, r.saves1) == saves, f'bad score: {r}')
        print(f'PASS {self.label} {action} R{r.round}: {r.tick} ticks, {r.pairs} shields, '
              f'damage {r.damage0}+{r.damage1}, rescues {r.saves0}+{r.saves1}; 32/32 fields match', flush=True)

    def disconnect(self, timeout):
        self.until(lambda: self.g.raid.pairs > 0, 'attack')
        if self.wire:
            print(f'PASS {self.label} H>G {self.wire.to_guest.record()}; '
                  f'G>H {self.wire.to_host.record()}', flush=True)
            if timeout:
                # Leave sockets open, freeze both streams; LanPeer uses real elapsed time.
                started = time.monotonic()
                while not self.both('off'):
                    require(time.monotonic() - started < 16, 'no heartbeat timeout')
                    for p in self.peers:
                        p.cmd('idle')
                    time.sleep(1 / 60)
                elapsed = time.monotonic() - started
                require(elapsed >= 11 and all(p.note == '2' for p in self.peers), 'incorrect timeout')
                print(f'PASS {self.label} blackout: both timed out after {elapsed:.2f}s wall', flush=True)
            else:
                self.wire.close()
                self.wire = None
        else:
            self.peers[0 if self.h.name == 'A' else 1].cmd('leave')
        self.until(lambda: self.both('off'))
        self.clear()
        require(all(p.note != '0' for p in self.peers), 'silent disconnect')

    def run(self):
        with self.connect():
            self.start()
            self.fight('down0')
            self.retry(1)
            self.fight('down1')
            self.retry(0)
            self.fight('idle')
            self.retry(1)
            self.back(1)
            self.start()
            self.disconnect(self.jitter and self.h.name == 'B')
        with self.connect():
            self.start()
            self.fight('attack')
            self.back(0)
        print(f'PASS {self.label}: wipe, 3 vote/reset cycles, both returns, disconnect + fresh victory', flush=True)


def main():
    folder = snapshot()
    compile_peer(folder)
    a, b = Peer(folder, 'A'), Peer(folder, 'B')
    try:
        for jitter in (False, True):
            for host, guest in ((a, b), (b, a)):
                Pair(host, guest, jitter).run()
    finally:
        a.close()
        b.close()
    print('PASS 2 processes, 4 host/network cases. Practice-only build: no campaign/storage linkage; both scratch profiles empty.')


if __name__ == '__main__':
    main()
