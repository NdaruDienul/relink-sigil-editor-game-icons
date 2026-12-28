"""Helper process for Easy Loop: forgives a click that comes too early in Zeta's loop combo.

A press while she dives (action 0x5f, step 3) before the spear lands sets a "too early" mark, and the game
then refuses every press until the dive is over. Once the spear has landed (the loop countdown runs) the
mark is cleared here, so the next press loops. Checked on 40 recorded dives, v2.1.1.
Runs on its own to stay on time while the app is busy, and ends with the app.
usage: keeper.py <game pid> <address of Zeta's parameters> <app pid>
"""
import os
import struct
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from memori import ProsesTulis, k  # noqa: E402

DIVE = struct.pack("<2i", 0x5F, 3)
ACT, EARLY, PARAM, TIMER, SLOT, SIZE = 0x40, 0x2B63, 0x15388, 0x1CE5C, 0x20000, 0x1D150


class Keeper:
    def __init__(self, pid, param):
        self.p, self.want, self.objs = ProsesTulis(pid), struct.pack("<Q", param), []

    def find(self):
        """Zeta's objects sit on 128 KB boundaries, so only those spots are checked."""
        out, n = [], 0
        for base, size in self.p.wilayah():
            for a in range((base + SLOT - 1) // SLOT * SLOT, base + size - SIZE, SLOT):
                if self.p.baca(a + PARAM, 8) == self.want:
                    out.append(a)
                n += 1
                if n % 400 == 0:
                    time.sleep(.001)
        self.objs = out

    def step(self):
        n = 0
        for a in self.objs:
            if self.p.baca(a + ACT, 8) != DIVE or self.p.baca(a + EARLY, 1) != b"\1":
                continue
            t = self.p.baca(a + TIMER, 4)
            if len(t) == 4 and 0 < struct.unpack("<f", t)[0] < 60 and self.p.baca(a + PARAM, 8) == self.want:
                try:
                    self.p.ganti(a + EARLY, b"\1", b"\0")
                    n += 1
                except OSError:  # the game changed it first
                    pass
        return n


def main(pid, param, app):
    keep, h = Keeper(int(pid), int(param, 0)), k.OpenProcess(0x100000, False, int(app))
    if not h:
        return
    threading.Thread(target=lambda: (k.WaitForSingleObject(h, 0xFFFFFFFF), os._exit(0)), daemon=True).start()

    def look():
        while True:
            keep.find()
            time.sleep(3)
    threading.Thread(target=look, daemon=True).start()
    while True:
        keep.step()
        time.sleep(.003)


if __name__ == "__main__":
    main(*sys.argv[1:4])
