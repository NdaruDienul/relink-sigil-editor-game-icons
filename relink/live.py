"""Finds and edits sigils/summons inside the running game (single player, v2.1.1).

Every write needs the exact bytes that were read before, so nothing is written blindly.
"""
import ctypes as C
import os
import struct
import sys
from ctypes import wintypes as W

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from format import EMPTY  # noqa: E402
from memori import SIDIK, ProsesCatat, k  # noqa: E402

EXE = "granblue_fantasy_relink.exe"
RVA = 0x7AB730  # checked against a byte signature before every call
SIGIL, SUMMON = struct.Struct("<IiIiIIiII"), struct.Struct("<IIIIiiIIII")
N_SIGIL, N_SUMMON = 5100, 1000


class LiveError(Exception):
    pass


class PE(C.Structure):
    _fields_ = [("size", W.DWORD), ("u", W.DWORD), ("pid", W.DWORD), ("heap", C.c_size_t), ("mod", W.DWORD),
                ("threads", W.DWORD), ("parent", W.DWORD), ("pri", W.LONG), ("flags", W.DWORD),
                ("name", W.WCHAR * 260)]


k.CreateToolhelp32Snapshot.restype = W.HANDLE
k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [W.HANDLE, C.POINTER(PE)]
k.K32EnumProcessModules.argtypes = [W.HANDLE, C.POINTER(C.c_void_p), W.DWORD, C.POINTER(W.DWORD)]


def find_pid():
    h, e = k.CreateToolhelp32Snapshot(2, 0), PE()
    e.size = C.sizeof(PE)
    ok = k.Process32FirstW(h, C.byref(e))
    try:
        while ok:
            if e.name.lower() == EXE:
                return e.pid
            ok = k.Process32NextW(h, C.byref(e))
    finally:
        k.CloseHandle(h)
    return None


def sigil_records(s):
    out = []
    for u in range(30000, 30000 + N_SIGIL):
        t = 120000000 + (u - 30000) * 100
        g = lambda a, b: s.one(a, b).values[0]
        out.append((g(1701, t), g(1702, t), g(1701, t + 1), g(1702, t + 1), g(2703, u), g(2706, u),
                    g(2704, u), g(2702, u), g(2707, u)))
    return out


def summon_records(s):
    out = []
    for u in range(N_SUMMON):
        a, b = s.one(1458, u, 2).values, s.one(1459, u, 2).values
        out.append((s.one(1457, u).values[0], s.one(1456, u).values[0], *a, *b, s.one(1460, u).values[0], 0, 0, 0))
    return out


class Game:
    def __init__(self, save, cached=None):
        """save: a parsed Save of the slot that is loaded in the game. cached: addresses found earlier."""
        self.pid = find_pid()
        if not self.pid:
            raise LiveError("The game is not running.")
        self.p = ProsesCatat(self.pid)
        m, n = C.c_void_p(), W.DWORD()
        if not k.K32EnumProcessModules(self.p.h, C.byref(m), 8, C.byref(n)):
            raise LiveError("Could not read the game's module list.")
        self.fn = m.value + RVA
        d = self.p.baca(self.fn, 28)
        if d[:21] != SIDIK[0] or d[25:28] != SIDIK[1]:
            raise LiveError("Unknown game version (it may have been updated). Live editing is disabled.")
        rows = sigil_records(save), summon_records(save)
        if cached and self._same(SIGIL, cached[0], rows[0], 7) and self._same(SUMMON, cached[1], rows[1], 1):
            self.a_sigil, self.a_summon = cached
        else:
            self.a_sigil, self.a_summon = self._locate(*rows)

    def _same(self, st, start, rows, serial):
        x = self.p.baca(start, st.size * len(rows))
        return len(x) == st.size * len(rows) and \
            sum(r[serial] == w[serial] for r, w in zip(st.iter_unpack(x), rows)) >= len(rows) * 0.9

    def _locate(self, sig, summ):
        kinds = ((SIGIL, sig, 7, 4, "sigil"), (SUMMON, summ, 1, 0, "summon"))
        size = [st.size * len(rows) for st, rows, *_ in kinds]
        picks = []
        for st, rows, serial, empty, name in kinds:
            used = [i for i, r in enumerate(rows) if r[empty] != EMPTY]
            if len(used) < 8:
                raise LiveError("Not enough items in this save to locate the inventory safely.")
            picks.append([used[len(used) * n // 4] for n in (1, 2, 3)])
        found = [set(), set()]
        # One item per list is searched at a time; a hit only counts when 90% of the whole list matches.
        for n in range(3):
            todo = [q for q in (0, 1) if not found[q]]
            for base, length in self.p.wilayah():
                if length < min(size[q] for q in todo):
                    continue
                for o in range(0, length, 1 << 26):
                    d = self.p.baca(base + o, min((1 << 26) + 64, length - o))
                    for q in todo:
                        st, rows, serial, _, _ = kinds[q]
                        i, pat = picks[q][n], st.pack(*rows[picks[q][n]])
                        at = d.find(pat)
                        while at >= 0:
                            start = base + o + at - i * st.size
                            if self._same(st, start, rows, serial):
                                found[q].add(start)
                            at = d.find(pat, at + 1)
            if all(found):
                break
        for q in (0, 1):
            if len(found[q]) != 1:
                raise LiveError(f"Found {len(found[q])} possible {kinds[q][4]} lists in the game, expected 1. "
                                "Load the matching save slot in the game, save once, then try again.")
        return [f.pop() for f in found]

    def alive(self):
        return find_pid() == self.pid

    def sigils(self):
        return list(SIGIL.iter_unpack(self.p.baca(self.a_sigil, SIGIL.size * N_SIGIL)))

    def summons(self):
        return list(SUMMON.iter_unpack(self.p.baca(self.a_summon, SUMMON.size * N_SUMMON)))

    def write(self, kind, i, old, new):
        """Replace one record and let the game register the change so its own Save keeps it."""
        if not self.alive():
            raise LiveError("The game was closed or restarted. Connect again.")
        st, base, cols = ((SIGIL, self.a_sigil, (0, 4, 8, 12, 16, 24)) if kind == "sigil" else
                          (SUMMON, self.a_summon, (0, 8, 16)))
        serial = 7 if kind == "sigil" else 1
        if old[serial] != new[serial]:
            raise LiveError("Serial numbers must not change.")
        a = base + i * st.size
        self.p.ganti(a, st.pack(*old), st.pack(*new))
        for c in cols:
            self.p.catat(self.fn, a + c)
