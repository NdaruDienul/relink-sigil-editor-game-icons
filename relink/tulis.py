"""Penambah sigil dan summon. Hasil selalu ditulis ke file baru di folder hasil/."""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from format import EMPTY, HASH_SECTIONS, HASH_SEED, Save, SaveError, xxh64  # noqa: E402

AKAR = os.path.dirname(os.path.abspath(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__)))
KAT = json.load(open(os.path.join(AKAR, "data", "katalog.json"), encoding="utf8"))
TRAIT = KAT["trait"]
BATAS_SIGIL = 5000  # terlihat di layar Inventory game v2.1.1


def periksa_dikenal(s):
    """Tolak save yang strukturnya bukan struktur yang sudah dipelajari."""
    n = lambda t: sum(1 for k in s.index if k[0] == t)
    if (s.version, s.subversion, s.slot_version, s.footer) != (2, 2, 1, 1):
        raise SaveError("Unknown save version. Nothing was written.")
    if [n(t) for t in (2702, 2703, 2704, 2706, 2707)] != [5100] * 5 or \
       [n(t) for t in (1456, 1457, 1458, 1459, 1460)] != [1004] * 5 or n(1452) != 500 or n(1453) != 500:
        raise SaveError("The sigil/summon layout differs from the known version. Nothing was written.")
    i = s.one(1003, 0).values[0] % 10
    if s.compute_hash(i) != s.hashes[i]:
        raise SaveError("The save checksum does not match; the file may be damaged.")
    return i


def cari_sigil(utama, kedua):
    """Pilih jenis sigil V+ yang sah untuk pasangan trait: pool biasa dulu, lalu sintesis."""
    a, b = TRAIT[utama], TRAIT[kedua]
    calon = [x for x in KAT["sigil"] if x["utama"] == a and b in x["kedua"]
             and x["nama"].endswith("+") and not x["nama"].endswith(("I+", "IV+"))]
    calon.sort(key=lambda x: (x["tetap"], len(x["kedua"]) < 5))
    if calon:
        return calon[0], "biasa"
    if a in KAT["sintesis_input"] and b in KAT["sintesis_input"] and sorted((a, b)) not in map(sorted, KAT["sintesis_ragu"]):
        h = KAT["sintesis_output"].get(str(a))
        for x in KAT["sigil"]:
            if x["hash"] == h:
                return x, "sintesis"
    raise SaveError(f"{utama} + {kedua} is not a valid sigil combination.")


def cari_summon(nama, utama, lv, bonus, nilai):
    b = {x["hash"]: x for x in KAT["bonus"] if x["nama"] == bonus and nilai in x["nilai"]}
    for x in KAT["summon"]:
        if x["nama"] != nama or lv not in x["utama"].get(str(TRAIT[utama]), []):
            continue
        for h, d in b.items():
            lb = d["nilai"].index(nilai)
            if lb in x["bonus"].get(str(h), []):
                return dict(jenis=x["hash"], trait=TRAIT[utama], bonus=h, lv=lv, lvb=lb)
    raise SaveError(f"Summon {nama} / {utama} {lv} / {bonus} {nilai} is not a valid combination.")


BATU = json.load(open(os.path.join(AKAR, "data", "karakter", "batu.json"), encoding="utf8"))


def cari_batu(utama, kedua, ketiga):
    """Batu level 20/15/10 seperti yang dijatuhkan game: (hash jenis batu, [(trait, level) x 3])."""
    if utama not in BATU["utama"] or kedua not in BATU["kedua"] or ketiga not in BATU["ketiga"] or utama in (kedua, ketiga):
        raise SaveError(f"{utama} / {kedua} / {ketiga} is not a valid set of imbued traits.")
    return int(BATU["utama"][utama], 16), [(TRAIT[t], lv) for t, lv in zip((utama, kedua, ketiga), BATU["level"])]


def tambah(data, sigil=(), summon=(), batu=()):
    """sigil: (hash, trait1, trait2, level). batu: (unit weapon, jenis batu, [(trait, level) x 3]).
    Mengembalikan (data baru, daftar perubahan)."""
    s = Save(data)
    hi = periksa_dikenal(s)
    out, ubah = bytearray(data), []

    def tulis(idt, uid, vals):
        u = s.one(idt, uid, len(vals))
        kode = {"int": "i", "uint": "I"}[u.table]
        struct.pack_into(f"<{len(vals)}{kode}", out, u.offset, *vals)
        if tuple(vals) != u.values:
            ubah.append((idt, uid, u.values, tuple(vals)))

    if sigil:
        kosong = [u for u in range(30000, 35100) if s.one(2703, u).values[0] == EMPTY]
        sisa = BATAS_SIGIL - (5100 - len(kosong))  # record ada 5100, tetapi game membatasi 5000
        if sisa < len(sigil):
            raise SaveError(f"Sigil inventory is full: {len(sigil)} needed, {max(sisa, 0)} free.")
        seri = s.one(2701, 0).values[0]
        if seri < max(s.one(2702, u).values[0] for u in range(30000, 35100)):
            raise SaveError("The sigil serial counter is inconsistent.")
        for u, (h, a, b, lv) in zip(kosong, sigil):
            seri += 1
            tb = 120000000 + (u - 30000) * 100
            for t, i, v in ((2702, u, seri), (2703, u, h), (2704, u, lv), (2706, u, EMPTY), (2707, u, 0),
                            (1701, tb, a), (1702, tb, lv), (1701, tb + 1, b), (1702, tb + 1, lv)):
                tulis(t, i, [v])
        tulis(2701, 0, [seri])
    if summon:
        if s.one(1455, 0).values[0] != 1:
            raise SaveError("Summons are not unlocked in this save yet.")
        kosong = [u for u in range(1000) if s.one(1457, u).values[0] == EMPTY]
        if len(kosong) < len(summon):
            raise SaveError(f"Summon inventory is full: {len(summon)} needed, {len(kosong)} free.")
        seri = s.one(1454, 0).values[0]
        if seri < max(s.one(1456, u).values[0] for u in range(1000)):
            raise SaveError("The summon serial counter is inconsistent.")
        daftar = {}
        for (t, uid), v in s.index.items():
            if t == 1452:
                daftar.setdefault(v[0].values[0], []).append(uid)
        for u, x in zip(kosong, summon):
            if x["jenis"] not in daftar:
                raise SaveError("This summon type is not registered in the save.")
            seri += 1
            tulis(1456, u, [seri])
            tulis(1457, u, [x["jenis"]])
            tulis(1458, u, [x["trait"], x["bonus"]])
            tulis(1459, u, [x["lv"], x["lvb"]])
            tulis(1460, u, [0])
            for r in daftar[x["jenis"]]:
                tulis(1453, r, [1])
        tulis(1454, 0, [seri])
    if len({u for u, _, _ in batu}) != len(batu):
        raise SaveError("Each weapon can only get one set of imbued traits.")
    for u, jenis, isi in batu:
        if not 40000 <= u < 40256 or s.one(2803, u).values[0] == EMPTY:
            raise SaveError("That weapon slot is empty.")
        tulis(2816, u, [jenis])
        for l, (h, lv) in enumerate(isi):
            tulis(1701, 130000000 + (u - 40000) * 100 + l, [h])
            tulis(1702, 130000000 + (u - 40000) * 100 + l, [lv])
    if ubah:
        a, sub = HASH_SECTIONS[hi]
        o = s.slot_off
        struct.pack_into("<Q", out, o + s.hash_off + hi * 8, xxh64(out[o + a:o + s.hash_off - sub], HASH_SEED))

    # Baca ulang: hanya record yang direncanakan boleh berubah.
    n = Save(out)
    periksa_dikenal(n)
    rencana = {(t, i): v for t, i, _, v in ubah}
    nyata = {(u.id_type, u.unit_id): v.values for u, v in zip(s.units, n.units) if u.values != v.values}
    if rencana != nyata or len(out) != len(data):
        raise SaveError("Read-back did not match the plan; nothing was written.")
    return bytes(out), ubah


def simpan(data, nama):
    p = os.path.join(AKAR, "hasil", os.path.basename(nama))
    with open(p, "xb") as f:  # "x": gagal kalau file sudah ada
        f.write(data)
    return p
