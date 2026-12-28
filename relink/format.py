"""Pembaca save Granblue Fantasy: Relink (hanya baca).

Tata letak file:
  0x00 u32 versi utama | 0x04 u64 id akun | 0x0C u32 nol | 0x10 u32 subversi
  0x14 u64 offset blok 1 | 0x1C u64 offset slot | 0x24 u64 ukuran blok 1
  0x2C u64 ukuran slot
Slot = FlatBuffers + 10 hash XXH64 + footer 0x14 byte.
"""
import struct
from collections import defaultdict

M = (1 << 64) - 1
P1, P2, P3, P4, P5 = (11400714785074694791, 14029467366897019727,
                      1609587929392839161, 9650029242287828579, 2870177450012600261)
HASH_SEED = 0x2F1A43EBCD
HASH_SECTIONS = [(0x58, 0x80), (0x30, 0xA0), (0x28, 0x30), (0x38, 0xC0), (0x40, 0xB0),
                 (0x68, 0x50), (0x48, 0x60), (0x70, 0x90), (0x50, 0x40), (0x60, 0x70)]
EMPTY = 0x887AE0B0
# nomor field pada tabel akar -> (nama, kode struct)
TABLES = {1: ("bool", "B"), 2: ("byte", "b"), 3: ("ubyte", "B"), 4: ("short", "h"),
          5: ("ushort", "H"), 6: ("int", "i"), 7: ("uint", "I"), 8: ("long", "q"),
          9: ("ulong", "Q"), 10: ("float", "f")}


class SaveError(Exception):
    pass


def _rotl(x, r):
    return ((x << r) | (x >> (64 - r))) & M


def xxh64(data, seed=0):
    n, p = len(data), 0

    def rnd(a, v):
        return _rotl((a + v * P2) & M, 31) * P1 & M

    if n >= 32:
        v1, v2, v3, v4 = (seed + P1 + P2) & M, (seed + P2) & M, seed, (seed - P1) & M
        p = n // 32 * 32
        for a, b, c, d in struct.iter_unpack("<4Q", memoryview(data)[:p]):
            x = (v1 + a * P2) & M
            v1 = (((x << 31) | (x >> 33)) & M) * P1 & M
            x = (v2 + b * P2) & M
            v2 = (((x << 31) | (x >> 33)) & M) * P1 & M
            x = (v3 + c * P2) & M
            v3 = (((x << 31) | (x >> 33)) & M) * P1 & M
            x = (v4 + d * P2) & M
            v4 = (((x << 31) | (x >> 33)) & M) * P1 & M
        h = (_rotl(v1, 1) + _rotl(v2, 7) + _rotl(v3, 12) + _rotl(v4, 18)) & M
        for v in (v1, v2, v3, v4):
            h = ((h ^ rnd(0, v)) * P1 + P4) & M
    else:
        h = (seed + P5) & M
    h = (h + n) & M
    while p + 8 <= n:
        h = (_rotl(h ^ rnd(0, struct.unpack_from("<Q", data, p)[0]), 27) * P1 + P4) & M
        p += 8
    if p + 4 <= n:
        h = (_rotl(h ^ (struct.unpack_from("<I", data, p)[0] * P1 & M), 23) * P2 + P3) & M
        p += 4
    while p < n:
        h = _rotl(h ^ (data[p] * P5 & M), 11) * P1 & M
        p += 1
    h = (h ^ (h >> 33)) * P2 & M
    h = (h ^ (h >> 29)) * P3 & M
    return h ^ (h >> 32)


class Unit:
    __slots__ = ("table", "id_type", "unit_id", "offset", "values")

    def __init__(self, table, id_type, unit_id, offset, values):
        self.table, self.id_type, self.unit_id = table, id_type, unit_id
        self.offset, self.values = offset, values  # offset absolut di file


class Save:
    def __init__(self, data):
        self.data = bytes(data)
        if len(self.data) < 0x34:
            raise SaveError("The file is too small to be a Relink save.")
        (self.version, self.account, _, self.subversion, self.sys_off, self.slot_off,
         self.sys_size, self.slot_size) = struct.unpack_from("<IQIIQQQQ", self.data)
        if self.slot_off + self.slot_size > len(self.data) or self.slot_size < 0x100:
            raise SaveError("The slot offset or size is outside the file.")
        self.slot = self.data[self.slot_off:self.slot_off + self.slot_size]
        self.hash_off, self.hash_len, self.footer = struct.unpack_from("<QQI", self.slot, self.slot_size - 0x14)
        if self.hash_len != 0x50 or self.hash_off + 0x50 + 0x14 != self.slot_size:
            raise SaveError("Unknown checksum footer.")
        self.hashes = struct.unpack_from("<10Q", self.slot, self.hash_off)
        self.units = []
        self.index = defaultdict(list)
        self._parse()

    def _field(self, table, i):
        s = self.slot
        vt = table - struct.unpack_from("<i", s, table)[0]
        size = struct.unpack_from("<H", s, vt)[0]
        if 4 + i * 2 + 2 > size:
            return None
        o = struct.unpack_from("<H", s, vt + 4 + i * 2)[0]
        return table + o if o else None

    def _vector(self, pos):
        v = pos + struct.unpack_from("<I", self.slot, pos)[0]
        return struct.unpack_from("<I", self.slot, v)[0], v + 4

    def _parse(self):
        s = self.slot
        root = struct.unpack_from("<I", s, 0)[0]
        pos = self._field(root, 0)
        self.slot_version = struct.unpack_from("<I", s, pos)[0] if pos else 0
        for i, (name, code) in TABLES.items():
            pos = self._field(root, i)
            if pos is None:
                continue
            count, base = self._vector(pos)
            for k in range(count):
                e = base + k * 4
                rec = e + struct.unpack_from("<I", s, e)[0]
                a, b, c = self._field(rec, 0), self._field(rec, 1), self._field(rec, 2)
                idt = struct.unpack_from("<I", s, a)[0] if a else 0
                uid = struct.unpack_from("<I", s, b)[0] if b else 0
                vals, off = (), None
                if c:
                    n, d = self._vector(c)
                    vals, off = struct.unpack_from(f"<{n}{code}", s, d), self.slot_off + d
                u = Unit(name, idt, uid, off, vals)
                self.units.append(u)
                self.index[idt, uid].append(u)

    def compute_hash(self, i):
        start, sub = HASH_SECTIONS[i]
        # panjang = hash_off - (start + sub), sama seperti rujukan GBFRDataTools
        return xxh64(self.slot[start:start + self.hash_off - (start + sub)], HASH_SEED)

    def one(self, id_type, unit_id, count=1):
        found = self.index.get((id_type, unit_id), [])
        if len(found) != 1 or len(found[0].values) != count:
            raise SaveError(f"Record {id_type}/{unit_id} is missing or duplicated.")
        return found[0]
