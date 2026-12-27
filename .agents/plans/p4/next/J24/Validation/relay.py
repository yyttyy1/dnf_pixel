"""FIFO jitter on real loopback TCP streams, in controlled 60 Hz frames."""
from collections import deque
import socket

from prepare import require


LOOP = '127.0.0.1'


def listener():
    return socket.create_server((LOOP, 0), backlog=1)


class Pipe:
    def __init__(self, src, dst, pattern):
        self.src, self.dst = src, dst
        self.pattern = pattern
        self.pending = deque()
        self.count = 0
        self.delays = set()

    def tick(self, frame):
        try:
            body = self.src.recv(65536)
        except BlockingIOError:
            body = None
        if body is not None:
            require(body, 'unexpected EOF at relay')
            wait = self.pattern[self.count % len(self.pattern)]
            self.pending.append((frame, wait, body))
            self.count += 1
        # Never overtake earlier data; leave TCP framing entirely to LanPeer.
        while self.pending:
            arrived, wait, body = self.pending[0]
            if arrived + wait > frame:
                break
            self.dst.sendall(body)
            self.delays.add(frame - arrived)
            self.pending.popleft()

    def record(self):
        require(self.count > 100 and len(self.delays) >= 3, 'jitter not exercised')
        return f'{self.count} bursts, {min(self.delays)}..{max(self.delays)} frames'


class Relay:
    def __init__(self, host_port, guest):
        with listener() as sock:
            sock.settimeout(5)
            guest.cmd('join ' + str(sock.getsockname()[1]))
            self.guest, _ = sock.accept()
        self.host = socket.create_connection((LOOP, host_port), timeout=5)
        for sock in (self.guest, self.host):
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            sock.setblocking(False)
        self.to_guest = Pipe(self.host, self.guest, [2, 5, 4, 3, 6, 2, 4])
        self.to_host = Pipe(self.guest, self.host, [4, 3, 2, 5, 2, 4, 6])
        self.frame = 0

    def tick(self):
        self.frame += 1
        self.to_host.tick(self.frame)
        self.to_guest.tick(self.frame)

    def close(self):
        self.host.close()
        self.guest.close()
