"""Easy Loop: widens Zeta's timing window for the loop combo in the running game (solo only).

Only one number in memory changes, no file; the game's own value returns when it restarts.
Read from the game's code (v2.1.1, 0x3495598): every bounce starts a countdown of
justInputFrameBase_ * (3 - loops so far) frames, at least 1 * base, and a press only loops while it runs.
The game uses 10, so the window shrinks 30, 20, 10. With 120 it stays open for 2 seconds or more.
rapidInputCancelFrame_ (15) belongs to another attack and is left alone.
The other half is keeper.py: it forgives a press that comes just before the spear lands.
"""
import ctypes as C
import os
import struct
import subprocess
import sys
import threading
import time
from ctypes import wintypes as W

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live  # noqa: E402
from keeper import PARAM as LINK, SIZE as OBJ, SLOT  # noqa: E402
from memori import ProsesTulis  # noqa: E402

VALS = struct.Struct("<iiff")  # timing window, early input, fall speed, rapid input cancel
NORMAL, EASY = VALS.pack(10, 15, 2.0, 15.0), VALS.pack(120, 15, 2.0, 15.0)
KNOWN = {VALS.pack(j, 15, 2.0, r) for j in (10, 30, 120) for r in (15.0, 0.0)}  # 30 and 0.0: earlier versions
HEAD = struct.pack("<3f", 0.08, 0.15, 0.6)
TAIL = struct.pack("<5fi2f", 0.7, 0.3, 0.25, 1.0, 4.0, 6, 7.0, 1.5)  # the values that follow
ZETA = 0x5DD1850  # type of her character object, relative to the game module
PARAM = 0x178  # the values start this far into Zeta's parameter object
SIZE = len(HEAD) + VALS.size + len(TAIL)


class EasyLoop:
    def __init__(self):
        self.on, self.pid, self.p, self.at, self.next = False, None, None, [], 0
        self.lock = threading.Lock()
        self.helper, self.helps = None, None

    def _value(self, a):
        d = self.p.baca(a, SIZE)
        v = d[len(HEAD):-len(TAIL)]
        return v if d.startswith(HEAD) and d.endswith(TAIL) and v in KNOWN else None

    def _find(self):
        """Zeta's character object exists as soon as she is in the party, on the ship too. It leads to the values."""
        m, n, out = C.c_void_p(), W.DWORD(), []
        if not live.k.K32EnumProcessModules(self.p.h, C.byref(m), 8, C.byref(n)):
            raise live.LiveError("Could not read the game's module list.")
        kind = struct.pack("<Q", m.value + ZETA)
        for base, size in self.p.wilayah():
            for o in range((base + SLOT - 1) // SLOT * SLOT, base + size - OBJ, SLOT):
                if self.p.baca(o, 8) == kind:
                    a = struct.unpack("<Q", self.p.baca(o + LINK, 8))[0] + PARAM
                    if a not in out and self._value(a) is not None:
                        out.append(a)
        return out

    def _set(self, want):
        n = 0
        for a in self.at:
            v = self._value(a)
            if v is not None:
                if v != want:
                    self.p.ganti(a + len(HEAD), v, want)
                n += 1
        return n

    def _attach(self):
        pid = live.find_pid()
        if pid != self.pid:
            if self.p:
                live.k.CloseHandle(self.p.h)
            self.pid, self.p, self.next = pid, ProsesTulis(pid) if pid else None, 0
            self.at = []
        return bool(pid)

    def _help(self, start):
        """Run the loop helper for the current game, or end it."""
        want = (self.pid, self.at[0] - PARAM) if start and self.at else None
        if self.helper and (want != self.helps or self.helper.poll() is not None):
            died = self.helper.poll()
            self.helper.terminate()
            self.helper = None
            if want and want == self.helps:
                raise live.LiveError(f"The loop helper stopped (code {died}). Turn Easy Loop off and on again.")
        if want and not self.helper:
            self.helps = want
            own = ["--keeper"] if getattr(sys, "frozen", False) else [os.path.join(os.path.dirname(os.path.abspath(__file__)), "keeper.py")]
            self.helper = subprocess.Popen([sys.executable, *own, *map(str, want), str(os.getpid())], creationflags=0x08000000)

    def tick(self):
        """Keep the wanted value in place. Returns 'off', 'closed', 'waiting' (Zeta is not in the party) or 'on'."""
        with self.lock:
            if not self.on:
                return "off"
            r = self._tick()
            self._help(r == "on")
            return r

    def _tick(self):
        if not self._attach():
            return "closed"
        if self._set(EASY):
            return "on"
        if time.monotonic() >= self.next:
            found = self._find()
            self.at = found or self.at
            self.next = time.monotonic() + 5
            if self._set(EASY):
                return "on"
        return "waiting"

    def stop(self):
        """Put the game's own value back."""
        self.on = False
        with self.lock:
            self._help(False)
            if self.p and live.find_pid() == self.pid:
                self._set(NORMAL)
