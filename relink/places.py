"""Everything starts from the running game: its process is found first, then the saves it uses."""
import ctypes as C
import os
from ctypes import wintypes as W

import live

k = live.k
k.QueryFullProcessImageNameW.argtypes = [W.HANDLE, W.DWORD, W.LPWSTR, C.POINTER(W.DWORD)]


def running():
    """(pid, folder) of the game that is open now, or None."""
    pid = live.find_pid()
    h = pid and k.OpenProcess(0x1000, False, pid)
    if not h:
        return None
    b, n = C.create_unicode_buffer(1024), W.DWORD(1024)
    ok = k.QueryFullProcessImageNameW(h, 0, b, C.byref(n))
    k.CloseHandle(h)
    return (pid, os.path.dirname(b.value)) if ok else None


def saves(folder):
    """The game writes its saves to the Windows profile; its own folder is checked as well."""
    tail = os.path.join("Saved", "SaveGames")
    for d in (os.path.join(os.environ.get("LOCALAPPDATA", ""), "GBFR", tail), os.path.join(folder, tail), os.path.join(folder, "GBFR", tail)):
        if any(os.path.isfile(os.path.join(d, f"SaveData{i}.dat")) for i in (1, 2, 3)):
            return os.path.normpath(d)
    return None
