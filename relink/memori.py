"""Akses memori proses game (Windows). Default hanya baca."""
import ctypes as C
from ctypes import wintypes as W

k = C.WinDLL("kernel32", use_last_error=True)


class MBI(C.Structure):
    _fields_ = [("base", C.c_ulonglong), ("ab", C.c_ulonglong), ("ap", W.DWORD), ("pid", W.WORD),
                ("size", C.c_ulonglong), ("state", W.DWORD), ("prot", W.DWORD), ("type", W.DWORD), ("p2", W.DWORD)]


k.OpenProcess.restype = W.HANDLE
k.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
k.CloseHandle.argtypes = [W.HANDLE]
k.VirtualQueryEx.argtypes = [W.HANDLE, C.c_ulonglong, C.POINTER(MBI), C.c_size_t]
k.VirtualQueryEx.restype = C.c_size_t
k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_ulonglong, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]


class Proses:
    AKSES = 0x0400 | 0x0010  # QUERY_INFORMATION | VM_READ

    def __init__(self, pid):
        self.h = k.OpenProcess(self.AKSES, False, pid)
        if not self.h:
            raise OSError(f"Cannot open the game process (code {C.get_last_error()}).")

    def baca(self, a, n):
        b, g = C.create_string_buffer(n), C.c_size_t()
        k.ReadProcessMemory(self.h, a, b, n, C.byref(g))
        return b.raw[:g.value]

    def wilayah(self):
        """Memori privat yang bisa ditulis (heap)."""
        a, m = 0, MBI()
        while k.VirtualQueryEx(self.h, a, C.byref(m), C.sizeof(m)):
            if m.state == 0x1000 and m.type == 0x20000 and m.prot & 0xFF in (4, 0x40) and not m.prot & 0x100:
                yield m.base, m.size
            a = m.base + m.size

    def cari(self, pola, langkah=1 << 25):
        """Cari beberapa pola bytes sekaligus. Hasil: {pola: [alamat]}."""
        hasil, ekor = {p: [] for p in pola}, max(map(len, pola)) - 1
        for base, size in self.wilayah():
            for o in range(0, size, langkah):
                d = self.baca(base + o, min(langkah + ekor, size - o))
                for p in pola:
                    i = d.find(p)
                    while i >= 0:
                        if i < langkah:
                            hasil[p].append(base + o + i)
                        i = d.find(p, i + 1)
        return hasil


k.WriteProcessMemory.argtypes = [W.HANDLE, C.c_ulonglong, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]


class ProsesTulis(Proses):
    AKSES = Proses.AKSES | 0x0020 | 0x0008  # + VM_WRITE | VM_OPERATION

    def ganti(self, a, lama, baru):
        """Tulis hanya kalau isi sekarang persis `lama`; baca ulang sesudahnya."""
        if len(lama) != len(baru) or self.baca(a, len(lama)) != lama:
            raise OSError("The item changed in the game since it was read; nothing was written.")
        g = C.c_size_t()
        if not k.WriteProcessMemory(self.h, a, baru, len(baru), C.byref(g)) or g.value != len(baru):
            raise OSError(f"Writing to the game failed (code {C.get_last_error()}).")
        if self.baca(a, len(baru)) != baru:
            raise OSError("Read-back from the game did not match.")


k.CreateRemoteThread.restype = W.HANDLE
k.CreateRemoteThread.argtypes = [W.HANDLE, C.c_void_p, C.c_size_t, C.c_ulonglong, C.c_ulonglong, W.DWORD, C.c_void_p]
k.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]
# Awal fungsi game yang mencatat satu kolom sebagai "berubah"; None = byte bebas
SIDIK = bytes.fromhex("554883EC60488D6C246048C745F8FEFFFFFF488B05"), bytes.fromhex("4885C0")


class ProsesCatat(ProsesTulis):
    AKSES = ProsesTulis.AKSES | 0x0002  # + CREATE_THREAD

    def catat(self, fungsi, alamat):
        """Jalankan fungsi pencatat milik game untuk satu alamat kolom."""
        d = self.baca(fungsi, 28)
        if d[:21] != SIDIK[0] or d[25:28] != SIDIK[1]:
            raise OSError("Unknown game version (it may have been updated). Live editing is disabled.")
        t = k.CreateRemoteThread(self.h, None, 0, fungsi, alamat, 0, None)
        if not t:
            raise OSError(f"Could not call the game function (code {C.get_last_error()}).")
        r = k.WaitForSingleObject(t, 5000)
        k.CloseHandle(t)
        if r:
            raise OSError("The game function did not finish within 5 seconds.")
