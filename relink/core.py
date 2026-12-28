"""Logic behind the desktop app: catalogue, search, queue items, saving and installing."""
import difflib
import hashlib
import json
import os
import re
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live  # noqa: E402
import tulis  # noqa: E402
from format import EMPTY, Save, SaveError  # noqa: E402
import places  # noqa: E402
from tulis import AKAR, KAT, TRAIT  # noqa: E402

GAME = SAVES = None  # set by locate()
USER = os.path.join(AKAR, "data", "user.json")
BUILDS = os.path.join(AKAR, "paket")
MAX_QTY = 50
TNAME = {v: n for n, v in TRAIT.items()}
SNAME = {x["hash"]: x["nama"] for x in KAT["sigil"]}
MNAME = {x["hash"]: x["nama"] for x in KAT["summon"]}
BONUS = {x["hash"]: x for x in KAT["bonus"]}
with open(os.path.join(AKAR, "data", "karakter", "nama-senjata.json"), encoding="utf8") as _f:
    WEAPON = json.load(_f)  # save hash: [key, name, owner]; a weapon and its awakened form share one key
WNAME = {k: (n, o) for k, n, o in WEAPON.values()}
STONE = tulis.BATU


def score(q, text):
    """0 = no match. Every word must match; small typos are accepted."""
    text = text.lower()
    words, total = re.findall(r"[a-z0-9']+", text), 0
    for w in q.lower().split():
        if w in text:
            total += 3 if any(x.startswith(w) for x in words) else 2
            continue
        best = max((max(difflib.SequenceMatcher(None, w, x).ratio(),
                        difflib.SequenceMatcher(None, w, x[:len(w)]).ratio()) for x in words), default=0)
        if best < 0.66:
            return 0
        total += best
    return total or 1


def search(q, rows, key=str):
    if not q.strip():
        return list(rows)
    hit = [(score(q, key(r)), i, r) for i, r in enumerate(rows)]
    return [r for s, _, r in sorted(hit, key=lambda x: (-x[0], x[1])) if s]


def _pairs():
    out = {}
    for x in KAT["sigil"]:
        if x["nama"].endswith("+") and not x["nama"].endswith(("I+", "IV+")):
            out.setdefault(x["utama"], set()).update(x["kedua"])
    syn = set(KAT["sintesis_input"])
    known = set(SNAME)
    for a in syn:
        if KAT["sintesis_output"].get(str(a)) in known:
            out.setdefault(a, set()).update(b for b in syn if sorted((a, b)) not in map(sorted, KAT["sintesis_ragu"]))
    return {TNAME[a]: sorted(TNAME[b] for b in bs if b in TNAME) for a, bs in out.items() if a in TNAME and bs}


PAIRS = _pairs()


def summon_options():
    """{(name, main trait): {level: {(bonus, value)}}}"""
    out = {}
    for x in KAT["summon"]:
        bon = {(BONUS[int(h)]["nama"], BONUS[int(h)]["nilai"][i]) for h, ix in x["bonus"].items()
               if int(h) in BONUS for i in ix if i < len(BONUS[int(h)]["nilai"])}
        for t, lvs in x["utama"].items():
            if int(t) in TNAME and bon:
                for lv in lvs:
                    out.setdefault((x["nama"], TNAME[int(t)]), {}).setdefault(lv, set()).update(bon)
    return out


SUMMONS = summon_options()


# ---- queue items: plain dicts, so undo and build files stay simple
def sigil(a, b, lv=15, qty=1):
    tulis.cari_sigil(a, b)
    if not (1 <= lv <= 15 and 1 <= qty <= MAX_QTY):
        raise SaveError(f"Level must be 1-15 and quantity 1-{MAX_QTY}.")
    return dict(kind="sigil", a=a, b=b, lv=lv, qty=qty)


def summon(name, main, lv, bonus, value, qty=1):
    tulis.cari_summon(name, main, lv, bonus, value)
    if not 1 <= qty <= MAX_QTY:
        raise SaveError(f"Quantity must be 1-{MAX_QTY}.")
    return dict(kind="summon", name=name, main=main, lv=lv, bonus=bonus, value=value, qty=qty)


def stone(weapon, a, b, c):
    """Imbued traits for one weapon; a new set replaces the old one."""
    tulis.cari_batu(a, b, c)
    if weapon not in WNAME:
        raise SaveError("Unknown weapon.")
    return dict(kind="stone", weapon=weapon, a=a, b=b, c=c, qty=1)


def label(q):
    if q["kind"] == "sigil":
        return f"{q['a']} + {q['b']}"
    if q["kind"] == "stone":
        n, o = WNAME[q["weapon"]]
        return f"{o}, {n}: {q['a']} / {q['b']} / {q['c']}"
    return f"{q['name']}: {q['main']}, {q['bonus']} +{q['value']}"


def describe(q):
    return f"{label(q)}, level " + ("/".join(map(str, STONE["level"])) if q["kind"] == "stone" else str(q["lv"]))


def expand(queue):
    return [q for q in queue for _ in range(q["qty"])]


def engine(q):
    if q["kind"] == "sigil":
        x, how = tulis.cari_sigil(q["a"], q["b"])
        return (x["hash"], TRAIT[q["a"]], TRAIT[q["b"]], q["lv"])
    return tulis.cari_summon(q["name"], q["main"], q["lv"], q["bonus"], q["value"])


def digest(b):
    return hashlib.sha256(b).hexdigest()


# ---- save files
class SaveFile:
    def __init__(self, path):
        self.path = path
        with open(path, "rb") as f:
            self.data = f.read()
        self.sha = digest(self.data)
        self.save = Save(self.data)
        tulis.periksa_dikenal(self.save)
        s = self.save
        used = sum(s.one(2703, u).values[0] != EMPTY for u in range(30000, 35100))
        self.sigil_free = max(0, tulis.BATAS_SIGIL - used)
        self.summon_free = sum(s.one(1457, u).values[0] == EMPTY for u in range(1000))
        g = lambda t, u: s.one(t, u).values[0]
        worn = {g(1402, u) for u in range(10000, 10041)}
        self.weapons = {}  # key: dict(unit, worn, traits)
        for u in range(40000, 40256):
            w = WEAPON.get("%08x" % g(2803, u))
            if not w or g(2803, u) == EMPTY or not g(2815, u) & 1:  # not owned: copies used by story guests
                continue
            on, q = g(2802, u) in worn, 130000000 + (u - 40000) * 100
            if w[0] in self.weapons and not on:
                continue
            self.weapons[w[0]] = dict(unit=u, worn=on, traits=[
                (TNAME.get(g(1701, q + i), "?"), g(1702, q + i)) for i in range(3) if g(1702, q + i) and g(1701, q + i) != EMPTY])

    def build(self, queue):
        q, st = expand(queue), []
        for x in (x for x in q if x["kind"] == "stone"):
            if x["weapon"] not in self.weapons:
                raise SaveError("You do not own {0}'s {1} in this save.".format(*WNAME[x["weapon"]][::-1]))
            st.append((self.weapons[x["weapon"]]["unit"], *tulis.cari_batu(x["a"], x["b"], x["c"])))
        return tulis.tambah(self.data, [engine(x) for x in q if x["kind"] == "sigil"],
                            [engine(x) for x in q if x["kind"] == "summon"], st)[0]


def locate():
    """Connect to the running game and find its saves. Returns the game's (pid, folder) or None."""
    global GAME, SAVES
    now = places.running()
    if now:
        GAME, SAVES = now[1], places.saves(now[1])
    return now


def slots():
    return [] if not SAVES else [p for i in (1, 2, 3) if os.path.isfile(p := os.path.join(SAVES, f"SaveData{i}.dat"))]


def write_new(data, src):
    base = os.path.splitext(os.path.basename(src))[0]
    return tulis.simpan(data, f"{base}_{time.strftime('%Y%m%d-%H%M%S')}.dat")


def install(new, sf):
    """Back up every save, then put `new` where the loaded save is. Never overwrites a save that changed meanwhile."""
    with open(sf.path, "rb") as f:
        if digest(f.read()) != sf.sha:
            raise SaveError("The save changed since it was opened. Reload it and try again.")
    folder = os.path.dirname(sf.path)
    b = os.path.join(AKAR, "cadangan", time.strftime("%Y%m%d-%H%M%S") + "-app")
    shutil.copytree(folder, b)
    with open(os.path.join(b, os.path.basename(sf.path)), "rb") as f:
        if digest(f.read()) != sf.sha:
            raise SaveError("The backup does not match the save. Nothing was installed.")
    tmp = sf.path + ".new"
    try:
        with open(tmp, "wb") as f:
            f.write(new)
            f.flush()
            os.fsync(f.fileno())
        with open(tmp, "rb") as f:
            if digest(f.read()) != digest(new):
                raise SaveError("The written file did not match. Nothing was installed.")
        os.replace(tmp, sf.path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return b


# ---- live editing
def live_items(game, sf, kind):
    """Editable items: (index, record, text). Equipped ones are left out."""
    if kind == "sigil":
        t = lambda h, lv: f"{TNAME.get(h, '?')} {lv}" if h != EMPTY else "-"
        return [(i, r, f"{SNAME.get(r[4], 'Unknown sigil')}  ({t(r[0], r[1])} / {t(r[2], r[3])})")
                for i, r in enumerate(game.sigils()) if r[4] != EMPTY and r[5] == EMPTY]
    worn = {v for (t, _), us in sf.save.index.items() if t == 1451 for u in us for v in u.values}
    out = []
    for i, r in enumerate(game.summons()):
        if r[0] != EMPTY and r[1] not in worn:
            b = BONUS.get(r[3])
            bt = f"{b['nama']} +{b['nilai'][r[5]]}" if b and 0 <= r[5] < len(b["nilai"]) else "?"
            out.append((i, r, f"{MNAME.get(r[0], 'Unknown summon')}  ({TNAME.get(r[2], '?')} {r[4]}, {bt})"))
    return out


def live_record(q, old, sf):
    e = engine(q)
    if q["kind"] == "sigil":
        h, a, b, lv = e
        return (a, lv, b, lv, h, old[5], lv, old[7], old[8])
    s = sf.save
    reg = [k[1] for k, v in s.index.items() if k[0] == 1452 and v[0].values[0] == e["jenis"]]
    if not reg or any(s.one(1453, r).values[0] != 1 for r in reg):
        raise SaveError(f"{q['name']} was never obtained in this save, so it cannot be made live. Use Add mode for it.")
    return (e["jenis"], old[1], e["trait"], e["bonus"], e["lv"], e["lvb"], old[6], *old[7:])


# ---- favourites and builds
def load_user():
    try:
        with open(USER, encoding="utf8") as f:
            d = json.load(f)
    except FileNotFoundError:
        d = {}
    return {"fav": d.get("fav", []), "addr": d.get("addr", {})}


def save_user(d):
    with open(USER + ".tmp", "w", encoding="utf8") as f:
        json.dump(d, f, indent=1)
    os.replace(USER + ".tmp", USER)


def builds():
    out = {}
    for n in sorted(os.listdir(BUILDS)):
        if n.endswith(".json"):
            with open(os.path.join(BUILDS, n), encoding="utf8") as f:
                d = json.load(f)
            lv = d.get("level", 15)
            out[d["nama"]] = [sigil(a, b, lv) for a, b in d["sigil"]] + [summon(*x) for x in d.get("summon", [])] + \
                [stone(*x) for x in d.get("stone", [])]
    return out


def save_build(name, queue):
    q = expand(queue)
    sg = [x for x in q if x["kind"] == "sigil"]
    if len(sg) > 12 or len({x["lv"] for x in sg}) > 1:
        raise SaveError("A build holds at most 12 sigils, all of the same level.")
    fn = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not fn:
        raise SaveError("Give the build a name.")
    d = dict(nama=name, level=sg[0]["lv"] if sg else 15, sigil=[[x["a"], x["b"]] for x in sg],
             summon=[[x["name"], x["main"], x["lv"], x["bonus"], x["value"]] for x in q if x["kind"] == "summon"],
             stone=[[x["weapon"], x["a"], x["b"], x["c"]] for x in q if x["kind"] == "stone"])
    try:
        with open(os.path.join(BUILDS, fn + ".json"), "x", encoding="utf8") as f:
            json.dump(d, f, indent=1)
    except FileExistsError:
        raise SaveError("A build with that name already exists.") from None
