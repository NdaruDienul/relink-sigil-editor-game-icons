"""Relink Sigil Editor, Qt interface."""
import copy
import json
import math
import os
import sys
import threading
import zlib

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt, QTimer, Signal  # noqa: E402
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QPolygonF, QRadialGradient, QShortcut  # noqa: E402
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QButtonGroup, QCheckBox, QComboBox, QCompleter, QFileDialog, QFrame,  # noqa: E402
                               QGridLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QMessageBox, QPushButton, QScrollArea, QSizePolicy, QSlider, QStackedWidget,
                               QStyle, QStyledItemDelegate, QVBoxLayout, QWidget)

import core  # noqa: E402
import keeper  # noqa: E402
import kinds  # noqa: E402
import live  # noqa: E402
import loop  # noqa: E402

INK, PANEL, RAISED, HOVER, LINE = "#0d131e", "#141c2a", "#1c2637", "#263349", "#2b3a52"
TEXT, DIM, GOLD, BAD = "#f3eee2", "#9aa7bb", "#ecbc54", "#f08a78"
COLOR = {"Attack": "#ee7d62", "Basic stats": "#63b9ea", "Defense & support": "#5ccb9f", "Character": "#b996f5",
         "Summon": "#ecbc54", "Build": "#ecbc54", "Weapon": "#f09bb8"}
QSS = f"""
* {{ font-family: 'Segoe UI'; font-size: 14px; color: {TEXT}; outline: 0; }}
#root {{ background: {INK}; }}
QToolTip {{ background: {RAISED}; border: 1px solid {LINE}; padding: 4px; }}
QLabel#h1 {{ font-family: 'Bahnschrift'; font-size: 28px; }}
QLabel#h2 {{ font-family: 'Bahnschrift'; font-size: 20px; }}
QLabel#h3 {{ font-weight: 600; }}
QLabel#dim {{ color: {DIM}; }}
QLabel#warn {{ color: {GOLD}; }}
#rail {{ background: {PANEL}; }}
#panel {{ background: {PANEL}; border-radius: 16px; }}
#tile {{ background: {RAISED}; border-radius: 12px; }}
#bar {{ background: {PANEL}; border-top: 1px solid {LINE}; }}
QPushButton {{ background: {RAISED}; border: 0; border-radius: 10px; padding: 10px 16px; }}
QPushButton:hover {{ background: {HOVER}; }}
QPushButton:disabled {{ color: #5f6c82; background: {PANEL}; }}
QPushButton#gold {{ background: {GOLD}; color: #1c1503; font-weight: 700; padding: 13px 22px; font-size: 15px; }}
QPushButton#gold:hover {{ background: #f7cd70; }}
QPushButton#gold:focus {{ border: 2px solid {TEXT}; }}
QPushButton#gold:disabled {{ background: {RAISED}; color: #6d7a90; }}
QPushButton#nav {{ background: transparent; text-align: left; padding: 12px 14px; font-size: 15px; color: {DIM}; }}
QPushButton#nav:hover {{ background: {RAISED}; color: {TEXT}; }}
QPushButton#nav:focus {{ color: {TEXT}; background: {RAISED}; }}
QPushButton#nav:checked {{ background: {HOVER}; color: {TEXT}; font-weight: 600; }}
QPushButton#chip {{ border-radius: 16px; min-height: 32px; max-height: 32px; padding: 0 15px; color: {DIM}; }}
QPushButton#chip:hover {{ color: {TEXT}; }}
QPushButton#chip:checked {{ background: {TEXT}; color: {INK}; font-weight: 600; }}
QPushButton#mini {{ padding: 0; border-radius: 8px; background: {HOVER}; font-size: 16px; }}
QPushButton#mini:hover {{ background: {LINE}; }}
QPushButton#link {{ background: transparent; color: {DIM}; padding: 6px 8px; }}
QPushButton#link:hover {{ color: {TEXT}; }}
QPushButton#link:disabled {{ color: #4a566a; }}
QLineEdit {{ background: {RAISED}; border: 1px solid transparent; border-radius: 10px; padding: 10px 14px;
  selection-background-color: {LINE}; }}
QLineEdit:focus {{ border-color: {GOLD}; }}
QComboBox {{ background: {RAISED}; border: 1px solid transparent; border-radius: 10px; padding: 9px 8px 9px 11px; }}
QComboBox:hover {{ background: {HOVER}; }}
QComboBox:focus {{ border-color: {GOLD}; }}
QComboBox::drop-down {{ border: 0; width: 20px; }}
QComboBox QAbstractItemView {{ background: {RAISED}; border: 1px solid {LINE}; selection-background-color: {HOVER}; padding: 4px; }}
QComboBox QLineEdit {{ background: transparent; border: 0; padding: 0; }}
QListWidget {{ background: transparent; border: 0; }}
QListWidget#rows {{ background: {RAISED}; border-radius: 12px; padding: 6px; }}
QListWidget#rows::item {{ padding: 8px 10px; border-radius: 7px; }}
QListWidget#rows::item:hover {{ background: {HOVER}; }}
QListWidget#rows::item:selected {{ background: {LINE}; color: {TEXT}; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: 0; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 0; }}
QScrollBar::handle {{ background: {LINE}; border-radius: 4px; min-height: 36px; min-width: 36px; }}
QScrollBar::handle:hover {{ background: #40536f; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: none; border: 0; width: 0; height: 0; }}
QSlider {{ min-height: 26px; }}
QSlider::groove:horizontal {{ height: 6px; background: {RAISED}; border-radius: 3px; }}
QSlider::sub-page:horizontal {{ background: {GOLD}; border-radius: 3px; }}
QSlider::handle:horizontal {{ background: {TEXT}; width: 18px; height: 18px; margin: -6px 0; border-radius: 9px; }}
QCheckBox {{ spacing: 12px; font-weight: 600; }}
QCheckBox::indicator {{ width: 22px; height: 22px; border-radius: 6px; border: 2px solid {DIM}; background: {RAISED}; }}
QCheckBox::indicator:checked {{ background: {GOLD}; border-color: {GOLD}; }}
QDialog, QMessageBox {{ background: {PANEL}; }}
"""


ICONS, _pix = os.path.join(core.AKAR, "data", "ikon"), {}


def icon(name):
    """Icon taken from the user's own game files: data/ikon/index.json maps a name to a png. None if there is none."""
    if not _pix:
        try:
            with open(os.path.join(ICONS, "index.json"), encoding="utf8") as f:
                _pix.update(json.load(f))
        except FileNotFoundError:
            _pix[""] = None
    v = _pix.get(name)
    if isinstance(v, str):
        v = QPixmap(os.path.join(ICONS, os.path.basename(v)))
        _pix[name] = v = None if v.isNull() else v
    return v


def seal(p, r, name, color, strong=True):
    """The game icon when there is one, otherwise an original seal drawn from the name."""
    px = icon(name)
    if px:
        p.save()
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        s = px.size().scaled(r.size().toSize(), Qt.KeepAspectRatio)
        p.drawPixmap(QRectF(r.center().x() - s.width() / 2, r.center().y() - s.height() / 2, s.width(), s.height()), px, QRectF(px.rect()))
        p.restore()
        return
    h = zlib.crc32(name.encode())
    c, rad = r.center(), r.width() / 2
    col = QColor(color)
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(c)
    g = QRadialGradient(QPointF(0, 0), rad)
    a, b = QColor(col), QColor(col)
    a.setAlpha(120 if strong else 60)
    b.setAlpha(18)
    g.setColorAt(0, a)
    g.setColorAt(1, b)
    p.setBrush(g)
    p.setPen(QPen(col, max(1.4, rad * .055)))
    p.drawEllipse(QPointF(0, 0), rad * .93, rad * .93)
    n, inner, turn = 4 + h % 5, .28 + (h >> 4) % 4 * .07, (h >> 7) % 2
    pts = [QPointF(math.sin(math.pi * (i + turn) / n) * rad * k, -math.cos(math.pi * (i + turn) / n) * rad * k)
           for i in range(2 * n) for k in [.74 if i % 2 == 0 else inner]]
    f = QColor(col)
    f.setAlpha(210)
    p.setBrush(f)
    p.setPen(Qt.NoPen)
    p.drawPolygon(QPolygonF(pts))
    p.setBrush(QColor(INK))
    m = (h >> 9) % 3
    q = rad * (.17 + (h >> 11) % 3 * .035)
    if m == 0:
        p.drawEllipse(QPointF(0, 0), q, q)
    elif m == 1:
        p.drawPolygon(QPolygonF([QPointF(0, -q * 1.3), QPointF(q, 0), QPointF(0, q * 1.3), QPointF(-q, 0)]))
    else:
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(INK), rad * .08))
        p.drawEllipse(QPointF(0, 0), q, q)
    p.restore()


def seal_pixmap(name, color, size):
    px = QPixmap(size * 2, size * 2)
    px.setDevicePixelRatio(2)
    px.fill(Qt.transparent)
    p = QPainter(px)
    seal(p, QRectF(1, 1, size - 2, size - 2), name, color)
    p.end()
    return px


def label(t="", name="", wrap=False):
    w = QLabel(t)
    w.setObjectName(name)
    w.setWordWrap(wrap)
    w.setTextFormat(Qt.PlainText)
    return w


def button(t, fn, name="", tip=""):
    b = QPushButton(t)
    b.setObjectName(name)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda *_: fn())
    if tip:
        b.setToolTip(tip)
        b.setAccessibleName(tip)
    return b


def lay(kind, parent=None, m=0, s=0):
    x = kind(parent) if parent is not None else kind()
    x.setContentsMargins(*((m,) * 4 if isinstance(m, int) else m))
    x.setSpacing(s)
    return x


def empty(layout):
    while layout.count():
        i = layout.takeAt(0)
        if i.widget():
            i.widget().hide()
            i.widget().deleteLater()
        elif i.layout():
            empty(i.layout())


class Cards(QStyledItemDelegate):
    """Paints a card: seal, name, small line, favourite star."""

    def paint(self, p, o, i):
        d = i.data(Qt.UserRole)
        r = QRectF(o.rect).adjusted(5, 5, -5, -5)
        on, hot = o.state & QStyle.State_Selected, o.state & QStyle.State_MouseOver
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor(HOVER if on or hot else RAISED))
        p.setPen(QPen(QColor(d["color"]), 2) if on else Qt.NoPen)
        p.drawRoundedRect(r, 13, 13)
        seal(p, QRectF(r.x() + 12, r.y() + r.height() / 2 - 23, 46, 46), d["seal"], d["color"], bool(on or hot))
        x, w = r.x() + 70, r.width() - 70 - (34 if d["fav"] is not None else 12)
        f = QFont("Segoe UI")
        f.setPixelSize(14)
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        p.setPen(QColor(TEXT))
        p.drawText(QRectF(x, r.y() + 8, w, r.height() - 32), Qt.AlignVCenter | Qt.TextWordWrap, d["title"])
        f.setPixelSize(12)
        f.setWeight(QFont.Normal)
        p.setFont(f)
        p.setPen(QColor(DIM))
        p.drawText(QRectF(x, r.bottom() - 25, w, 17), Qt.AlignVCenter, p.fontMetrics().elidedText(d["sub"], Qt.ElideRight, int(w)))
        if d["fav"] is not None:
            f.setPixelSize(17)
            p.setFont(f)
            p.setPen(QColor(GOLD if d["fav"] else "#5b6a83"))
            p.drawText(QRectF(r.right() - 32, r.y() + 6, 24, 24), Qt.AlignCenter, "\u2605" if d["fav"] else "\u2606")
        p.restore()

    def sizeHint(self, o, i):
        w = o.widget.viewport().width()
        return QSize((w - 4) // max(1, w // 212), 84)


class Grid(QListWidget):
    starred = Signal(object)

    def __init__(self):
        super().__init__()
        self.setViewMode(QListWidget.IconMode)
        self.setResizeMode(QListWidget.Adjust)
        self.setMovement(QListWidget.Static)
        self.setUniformItemSizes(True)
        self.setMouseTracking(True)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.setItemDelegate(Cards(self))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.scheduleDelayedItemsLayout()

    def mousePressEvent(self, e):
        i = self.itemAt(e.position().toPoint())
        if i:
            r, d = self.visualItemRect(i), i.data(Qt.UserRole)
            if d["fav"] is not None and QRect(r.right() - 42, r.y() + 6, 40, 34).contains(e.position().toPoint()):
                return self.starred.emit(d["key"])
            if e.button() == Qt.LeftButton:
                self.setCurrentItem(i)
                i.setSelected(True)  # also when it already was the current card

    def mouseMoveEvent(self, e):
        if not e.buttons():  # dragging must not jump to another card
            super().mouseMoveEvent(e)

    def fill(self, rows, keep=None):
        self.blockSignals(True)
        self.clear()
        for d in rows:
            i = QListWidgetItem()
            i.setData(Qt.UserRole, d)
            i.setData(Qt.AccessibleTextRole, f"{d['title']}, {d['sub']}")
            i.setToolTip(d["title"])
            self.addItem(i)
            if d["key"] == keep:
                self.setCurrentItem(i)
        self.blockSignals(False)

    def key(self):
        i = self.currentItem()
        return i.data(Qt.UserRole)["key"] if i and i.isSelected() else None

    def choose(self, key):
        for n in range(self.count()):
            if self.item(n).data(Qt.UserRole)["key"] == key:
                return self.setCurrentRow(n)
        raise KeyError(key)


class Combo(QComboBox):
    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(DIM), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        x, y = self.width() - 15, self.height() / 2 - 2
        p.drawPolyline(QPolygonF([QPointF(x - 4, y), QPointF(x, y + 4), QPointF(x + 4, y)]))


class Check(QCheckBox):
    def paintEvent(self, e):
        super().paintEvent(e)
        if self.isChecked():
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor("#1c1503"), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            y = self.height() / 2
            p.drawPolyline(QPolygonF([QPointF(7, y), QPointF(11.5, y + 4.5), QPointF(19, y - 5)]))


class Stepper(QWidget):
    changed = Signal(int)

    def __init__(self, v=1, lo=1):
        super().__init__()
        self.v, self.lo = v, lo
        l = lay(QHBoxLayout, self, 0, 4)
        a, b = button("\u2212", lambda: self.set(self.v - 1), "mini", "Less"), button("+", lambda: self.set(self.v + 1), "mini", "More")
        self.t = label(str(v), "h3")
        self.t.setAlignment(Qt.AlignCenter)
        self.t.setFixedWidth(28)
        for w in (a, self.t, b):
            if w is not self.t:
                w.setFixedSize(28, 28)
            l.addWidget(w)

    def set(self, v, tell=True):
        v = max(self.lo, min(core.MAX_QTY, v))
        if v != self.v:
            self.v = v
            self.t.setText(str(v))
            if tell:
                self.changed.emit(v)


class Window(QWidget):
    job = Signal(object, object)
    looped = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("root")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle("Relink Sigil Editor")
        self.setWindowIcon(QIcon(seal_pixmap("Relink Sigil Editor", GOLD, 64)))
        self.resize(1320, 820)
        self.setMinimumSize(1120, 680)
        self.user = core.load_user()
        self.items, self.past = [], []
        self.sf = self.game = self.linked = None
        self.busy, self.last = False, None
        self.view, self.who, self.cat = "sigil", "All characters", "All"
        self.job.connect(self._finish)
        self.loop, self.looping = loop.EasyLoop(), False
        self.looped.connect(self.loop_state)
        root = lay(QHBoxLayout, self)
        root.addWidget(self._rail())
        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)
        self.browse = self._browse()
        self.stack.addWidget(self.browse)
        QShortcut("Ctrl+Z", self, self.undo)
        QShortcut("Ctrl+F", self, lambda: self.find.setFocus())
        self.go("sigil")
        self.grid.setFocus()
        self.draw_items()
        self.light()
        t = QTimer(self)
        t.timeout.connect(self.light)
        t.start(3000)
        if not self.sf and not self.busy:
            self.say("Start Granblue Fantasy: Relink. The app connects by itself.")

    # ---- left rail
    def _rail(self):
        w = QFrame()
        w.setObjectName("rail")
        w.setFixedWidth(232)
        l = lay(QVBoxLayout, w, (16, 22, 16, 18), 5)
        h = lay(QHBoxLayout, s=11)
        i = QLabel()
        i.setPixmap(seal_pixmap("Relink Sigil Editor", GOLD, 40))
        h.addWidget(i)
        h.addWidget(label("Sigil Editor", "h2"), 1)
        l.addLayout(h)
        l.addSpacing(20)
        self.nav = {}
        g = QButtonGroup(self)
        for k, n, s, c in (("sigil", "Sigils", "ATK", "Attack"), ("char", "Character sigils", "Tweyen", "Character"),
                           ("summon", "Summons", "Lilith", "Summon"), ("stone", "Imbued traits", "Gae Bulg", "Weapon"),
                           ("build", "Builds", "Builds", "Basic stats")):
            b = self.nav[k] = button("  " + n, lambda k=k: self.go(k), "nav")
            b.setIcon(QIcon(seal_pixmap(s, COLOR[c], 24)))
            b.setIconSize(QSize(24, 24))
            b.setCheckable(True)
            g.addButton(b)
            l.addWidget(b)
        l.addSpacing(16)
        l.addWidget(label("Zeta, solo only", "dim"))
        self.easy = button("  Easy Loop: Off", self.toggle_loop, "nav", "Zeta loops however fast you press attack. Solo play only: turn it off before joining others.")
        self.easy.setIcon(QIcon(seal_pixmap("Zeta", COLOR["Attack"], 24)))
        self.easy.setIconSize(QSize(24, 24))
        self.easy.setCheckable(True)
        l.addWidget(self.easy)
        self.easyt = label("", "dim", True)
        l.addWidget(self.easyt)
        l.addStretch(1)
        self.lamp = label("", "dim")
        l.addWidget(self.lamp)
        l.addSpacing(6)
        l.addWidget(label("Save to change", "dim"))
        self.slot = Combo()
        self.slot.activated.connect(self.pick_slot)
        self.slot.addItem("Other file...", None)
        self.slot.setCurrentIndex(-1)
        l.addWidget(self.slot)
        self.room = label("Your save shows up here once the game is open.", "dim", True)
        l.addWidget(self.room)
        return w

    def light(self):
        """Follow the running game: connect when it opens, keep the open save when it closes."""
        pid = live.find_pid()
        if pid and pid != self.linked and not self.busy:
            now = core.locate()
            if now:
                self.linked = now[0]
                if core.slots() and not self.sf:
                    self.open(core.slots()[0])
                elif not core.slots():
                    self.say("Connected, but this game has no save yet. Save once in the game or choose Other file...")
        elif not pid:
            self.linked = None
        self.lamp.setText("\u25cf  Connected to the game" if pid else "\u25cb  Start the game to connect")
        self.lamp.setToolTip(f"{core.GAME}\nSaves: {core.SAVES or 'none found'}" if pid and core.GAME else "")
        self.lamp.setStyleSheet(f"color: {'#5ccb9f' if pid else DIM}")
        self.loop_tick()

    # ---- Zeta's Easy Loop
    def toggle_loop(self):
        if self.loop.on:
            self.guard(self.loop.stop)
            return self.loop_state("off")
        self.loop.on = True
        self.loop_state("search")
        self.loop_tick()

    def loop_tick(self):
        if not self.loop.on or self.looping:
            return
        self.looping = True

        def job():
            try:
                r = self.loop.tick()
            except Exception as e:  # shown next to the button
                r = "! " + str(e)
            self.looping = False
            self.looped.emit(r)
        threading.Thread(target=job, daemon=True).start()

    def loop_state(self, r):
        on = self.loop.on
        self.easy.setChecked(on)
        self.easy.setText("  Easy Loop: " + ("On" if on else "Off"))
        self.easyt.setText("" if not on else {"on": "Active in the game now. Just spam left click.", "closed": "Ready. Starts by itself when you play Zeta.",
                           "waiting": "Ready. Starts by itself when you play Zeta.", "search": "Checking the game..."}.get(r, r.lstrip("! ")))

    def closeEvent(self, e):
        self.guard(self.loop.stop)
        super().closeEvent(e)

    # ---- browse screen
    def _browse(self):
        w = QWidget()
        v = lay(QVBoxLayout, w)
        body = lay(QHBoxLayout, m=(26, 22, 22, 16), s=20)
        v.addLayout(body, 1)
        l = lay(QVBoxLayout, s=12)
        body.addLayout(l, 1)
        top = lay(QHBoxLayout, s=16)
        self.title = label("", "h1")
        top.addWidget(self.title, 1)
        self.find = QLineEdit()
        self.find.setFixedWidth(290)
        self.find.setClearButtonEnabled(True)
        self.find.textChanged.connect(self.fill)
        top.addWidget(self.find)
        l.addLayout(top)
        self.chips = QWidget()
        self.chipl = lay(QHBoxLayout, self.chips, 0, 8)
        l.addWidget(self.chips)
        self.whos = Combo()
        self.whos.setMaxVisibleItems(16)
        self.whos.setFixedWidth(290)
        self.whos.addItem("All characters")
        for c in sorted(kinds.ROSTER):
            self.whos.addItem(QIcon(seal_pixmap(c, COLOR["Character"], 22)), c)
        self.whos.setCurrentText(self.who)
        self.whos.textActivated.connect(self.set_who)
        l.addWidget(self.whos)
        self.grid = Grid()
        self.grid.itemSelectionChanged.connect(self.craft)  # not currentItemChanged: that one fires before the card is selected
        self.grid.starred.connect(self.star)
        l.addWidget(self.grid, 1)
        self.none = label("Nothing matches. Try fewer letters.", "dim")
        self.none.setAlignment(Qt.AlignCenter)
        l.addWidget(self.none, 1)
        self.panel = QFrame()
        self.panel.setObjectName("panel")
        self.panel.setFixedWidth(364)
        self.pl = lay(QVBoxLayout, self.panel, 20, 10)
        body.addWidget(self.panel)
        v.addWidget(self._bar())
        return w

    def go(self, view):
        self.view = view
        self.nav[view].setChecked(True)
        if self.stack.currentWidget() is not self.browse:
            self.home()
        self.title.setText({"sigil": "Sigils", "char": "Character sigils", "summon": "Summons", "stone": "Imbued traits",
                             "build": "Builds"}[view])
        self.find.setPlaceholderText({"sigil": "Search trait", "char": "Search character or sigil",
                                      "summon": "Search summon or trait", "stone": "Search weapon or character",
                                      "build": "Search build"}[view])
        self.find.blockSignals(True)
        self.find.clear()
        self.find.blockSignals(False)
        empty(self.chipl)
        opts = {"sigil": ["All", "Favourites", "Attack", "Basic stats", "Defense & support"], "summon": ["All", "Favourites"]}.get(view, [])
        self.cat = "All"
        self.group = QButtonGroup(self)
        for o in opts:
            b = button(o.replace("&", "&&"), lambda o=o: self.set_cat(o), "chip")
            b.setCheckable(True)
            b.setChecked(o == "All")
            self.group.addButton(b)
            self.chipl.addWidget(b)
        self.chipl.addStretch(1)
        self.chips.setVisible(bool(opts))
        self.whos.setVisible(view in ("char", "stone"))
        self.fill()

    def set_cat(self, c):
        self.cat = c
        self.fill()

    def set_who(self, c):
        self.who = c
        self.find.blockSignals(True)
        self.find.clear()
        self.find.blockSignals(False)
        self.fill()

    def faved(self, k):
        return k in self.user["fav"]

    def rows(self):
        q, out = self.find.text(), []
        if self.view in ("sigil", "char"):
            ts = [t for t in sorted(core.PAIRS) if (t in kinds.CHARACTER) == (self.view == "char")]
            if self.view == "char" and not q.strip():
                ts = kinds.ROSTER[self.who] if self.who in kinds.ROSTER else [t for c in sorted(kinds.ROSTER) for t in kinds.ROSTER[c]]
            for t in core.search(q, ts, lambda t: f"{t} {kinds.CHARACTER.get(t, '')}"):
                g = kinds.group(t)
                if self.view == "sigil" and self.cat not in ("All", "Favourites", g):
                    continue
                out.append(dict(key=["trait", t], title=t, sub=kinds.CHARACTER.get(t, g), color=COLOR[g], seal=t))
        elif self.view == "summon":
            names = {}
            for n, t in core.SUMMONS:
                names.setdefault(n, []).append(t)
            for n in core.search(q, sorted(names), lambda n: n + " " + " ".join(names[n])):
                k = len(names[n])
                out.append(dict(key=["summoner", n], title=n, sub=names[n][0] if k == 1 else f"{k} main traits",
                                color=COLOR["Summon"], seal=n))
        elif self.view == "stone":
            have = self.sf.weapons if self.sf else {}
            ks = sorted(have, key=lambda k: (not have[k]["worn"], core.WNAME[k][1], core.WNAME[k][0]))
            for k in core.search(q, ks, lambda k: " ".join(core.WNAME[k])):
                n, o = core.WNAME[k]
                if q.strip() or self.who not in kinds.ROSTER or o in self.who.split(" / "):
                    out.append(dict(key=["weapon", k], title=n if len(n) < 32 else n.split(",")[0], sub=o + (", equipped" if have[k]["worn"] else ""), color=COLOR["Weapon"], seal=n))
        else:
            for n, b in core.search(q, list(self.packs().items()), lambda r: r[0]):
                k = {w: sum(x["kind"] == w for x in b) for w in ("sigil", "summon", "stone")}
                sub = f"{k['sigil']} sigils, {k['summon']} summons" + (", imbued traits" if k["stone"] else "")
                out.append(dict(key=["build", n], title=n, sub=sub, color=COLOR["Build"], seal=n))
        for d in out:
            d["fav"] = self.faved(d["key"]) if self.view not in ("build", "stone") else None
        if self.cat == "Favourites":
            out = [d for d in out if d["fav"]]
        return out if q.strip() or self.view == "stone" or self.view == "char" and self.who not in kinds.ROSTER else sorted(out, key=lambda d: not d["fav"])

    def packs(self):
        return self.guard(core.builds) or {}

    def fill(self, *_):
        r = self.rows()
        self.grid.fill(r, self.grid.key())
        self.grid.setVisible(bool(r))
        self.none.setVisible(not r)
        self.none.setText("Open a save first." if self.view == "stone" and not self.sf else "No favourites yet. Click a star to add one." if self.cat == "Favourites" and not self.find.text()
                          else "Nothing matches. Try fewer letters.")
        self.craft()

    def star(self, key):
        (self.user["fav"].remove if self.faved(key) else self.user["fav"].append)(key)
        self.guard(lambda: core.save_user(self.user))
        self.fill()

    # ---- right panel: make one item
    def craft(self):
        k = self.grid.key()
        if k is not None and k == getattr(self, "shown", None):
            return
        self.shown = k
        empty(self.pl)
        self.pick = self.level = self.bonus = self.value = self.amount = self.addb = None
        if not k:
            self.pl.addStretch(1)
            i = QLabel()
            i.setPixmap(seal_pixmap("empty", LINE, 110))
            i.setAlignment(Qt.AlignCenter)
            self.pl.addWidget(i)
            t = label("Pick a card to start", "h2")
            t.setAlignment(Qt.AlignCenter)
            self.pl.addWidget(t)
            self.pl.addStretch(1)
            return
        kind, name = k
        d = self.grid.currentItem().data(Qt.UserRole)
        h = lay(QHBoxLayout, s=14)
        i = QLabel()
        i.setPixmap(seal_pixmap(d["seal"], d["color"], 68))
        h.addWidget(i)
        t = lay(QVBoxLayout, s=2)
        t.addWidget(label(d["title"], "h2", True))
        s = label(d["sub"])
        s.setStyleSheet(f"color: {d['color']}")
        t.addWidget(s)
        h.addLayout(t, 1)
        self.pl.addLayout(h)
        self.pl.addSpacing(4)
        if kind == "build":
            lst = QListWidget()
            lst.setObjectName("rows")
            lst.addItems([core.label(x) for x in self.packs()[name]])
            lst.setSelectionMode(QAbstractItemView.NoSelection)
            lst.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            self.pl.addWidget(lst, 1)
            self.addb = button("Add whole build", lambda: self.push(self.packs()[name]), "gold")
            self.pl.addWidget(self.addb)
            return
        if kind == "weapon":
            return self.craft_stone(name)
        opts = core.PAIRS[name] if kind == "trait" else sorted(t for n, t in core.SUMMONS if n == name)
        self.pl.addWidget(label("Second trait" if kind == "trait" else "Main trait", "h3"))
        f = QLineEdit()
        f.setPlaceholderText("Search")
        f.setVisible(len(opts) > 8)
        self.pl.addWidget(f)
        self.pick = QListWidget()
        self.pick.setObjectName("rows")
        self.pick.setIconSize(QSize(22, 22))

        def show(*_):
            old = self.pick.currentItem().text() if self.pick.currentItem() else None
            self.pick.blockSignals(True)
            self.pick.clear()
            for o in core.search(f.text(), opts):
                self.pick.addItem(QListWidgetItem(QIcon(seal_pixmap(o, COLOR[kinds.group(o)], 22)), o))
                if o == old or len(opts) == 1:
                    self.pick.setCurrentRow(self.pick.count() - 1)
            self.pick.blockSignals(False)
            self.changed()
        f.textChanged.connect(show)
        self.pick.currentItemChanged.connect(lambda *_: self.changed(True))
        self.pickfind = f
        self.pl.addWidget(self.pick, 1)
        if kind == "trait":
            r = lay(QHBoxLayout, s=14)
            r.addWidget(label("Level", "h3"))
            self.level = QSlider(Qt.Horizontal)
            self.level.setRange(1, 15)
            self.level.setValue(15)
            self.level.setAccessibleName("Level")
            n = label("15", "h2")
            n.setFixedWidth(28)
            self.level.valueChanged.connect(lambda x: (n.setText(str(x)), self.changed()))
            r.addWidget(self.level, 1)
            r.addWidget(n)
            self.pl.addLayout(r)
        else:
            g = lay(QGridLayout, s=8)
            self.level, self.bonus, self.value = Combo(), Combo(), Combo()
            for c, (n, w) in enumerate((("Level", self.level), ("Bonus", self.bonus), ("Amount", self.value))):
                g.addWidget(label(n, "h3"), 0, c)
                g.addWidget(w, 1, c)
                w.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            for c, n in enumerate((4, 8, 5)):
                g.setColumnStretch(c, n)
            self.level.activated.connect(lambda *_: self.levels())
            self.bonus.activated.connect(lambda *_: self.values())
            self.pl.addLayout(g)
        r = lay(QHBoxLayout, s=12)
        self.amount = Stepper()
        r.addWidget(self.amount)
        self.addb = button("Add to list", self.add, "gold")
        r.addWidget(self.addb, 1)
        self.pl.addLayout(r)
        show()
        if len(opts) == 1:
            self.changed(True)

    def craft_stone(self, key):
        now = self.sf.weapons[key]["traits"]
        self.pl.addWidget(label("On this weapon now", "h3"))
        self.pl.addWidget(label("\n".join(f"{t}  {lv}" for t, lv in now) or "Nothing yet", "dim", True))
        self.pl.addSpacing(8)
        self.trio = []
        st = core.STONE
        for head, opts, i in (("Main trait", list(st["utama"]), 0), ("Second trait", st["kedua"], 1), ("Third trait", st["ketiga"], 2)):
            r = lay(QHBoxLayout)
            r.addWidget(label(head, "h3"), 1)
            r.addWidget(label(f"Level {st['level'][i]}", "dim"))
            self.pl.addLayout(r)
            c = Combo()
            c.setMaxVisibleItems(14)
            c.addItems(opts)
            if i:  # long lists: type to search
                c.setEditable(True)
                c.setInsertPolicy(QComboBox.NoInsert)
                c.completer().setFilterMode(Qt.MatchContains)
                c.completer().setCompletionMode(QCompleter.PopupCompletion)
                c.lineEdit().setPlaceholderText("Choose or type")
            c.setCurrentText(now[i][0]) if i < len(now) and now[i][0] in opts else c.setCurrentIndex(-1)
            c.setAccessibleName(head)
            c.currentTextChanged.connect(lambda *_: self.trio_changed())
            self.trio.append(c)
            self.pl.addWidget(c)
            self.pl.addSpacing(4)
        self.pl.addStretch(1)
        self.pl.addWidget(label("These replace the traits on the weapon now.", "dim", True))
        self.addb = button("Add to list", self.add_stone, "gold")
        self.pl.addWidget(self.addb)
        self.trio_changed()

    def trio_changed(self):
        t = [c.currentText() for c in self.trio]
        full = all(x and c.findText(x, Qt.MatchExactly) >= 0 for x, c in zip(t, self.trio))
        twice = full and t[0] in t[1:]
        self.addb.setEnabled(full and not twice)
        self.addb.setText("Main trait is used twice" if twice else "Add to list" if full else "Choose all three traits")

    def add_stone(self):
        self.guard(lambda: self.push([core.stone(self.shown[1], *[c.currentText() for c in self.trio])]))

    def second(self):
        i = self.pick.currentItem() if self.pick else None
        return i.text() if i else None

    def changed(self, new=False):
        t = self.second()
        if new and t and self.shown[0] == "summoner":
            self.level.clear()
            self.level.addItems([str(x) for x in sorted(core.SUMMONS[self.shown[1], t], reverse=True)])
            self.levels()
        if self.addb:
            self.addb.setEnabled(bool(t))
            self.addb.setText("Add to list" if t else "Pick a trait above")

    def _opts(self):
        return core.SUMMONS[self.shown[1], self.second()][int(self.level.currentText())]

    def levels(self):
        old = self.bonus.currentText()
        v = sorted({b for b, _ in self._opts()})
        self.bonus.clear()
        self.bonus.addItems(v)
        self.bonus.setCurrentText(old if old in v else "Attack Power Up" if "Attack Power Up" in v else v[0])
        self.values()

    def values(self):
        self.value.clear()
        self.value.addItems([f"+{x}" for x in sorted((x for b, x in self._opts() if b == self.bonus.currentText()), reverse=True)])

    def add(self):
        kind, name = self.shown
        n = self.amount.v
        self.guard(lambda: self.push([
            core.sigil(name, self.second(), self.level.value(), n) if kind == "trait" else
            core.summon(name, self.second(), int(self.level.currentText()), self.bonus.currentText(),
                        int(self.value.currentText()[1:]), n)]))

    # ---- bottom bar: the list
    def _bar(self):
        w = QFrame()
        w.setObjectName("bar")
        w.setFixedHeight(132)
        h = lay(QHBoxLayout, w, (26, 14, 22, 14), 18)
        l = lay(QVBoxLayout, s=8)
        h.addLayout(l, 1)
        t = lay(QHBoxLayout, s=4)
        self.count = label("", "h3")
        t.addWidget(self.count)
        t.addSpacing(10)
        self.links = [button("Undo", self.undo, "link"), button("Clear", lambda: self.change([]), "link"),
                      button("Save as build", self.save_build, "link")]
        for b in self.links:
            t.addWidget(b)
        t.addStretch(1)
        self.msg = label("", "dim")
        t.addWidget(self.msg)
        l.addLayout(t)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        c = QWidget()
        self.il = lay(QHBoxLayout, c, 0, 10)
        self.scroll.setWidget(c)
        l.addWidget(self.scroll, 1)
        self.get = button("", self.how, "gold")
        self.get.setFixedSize(190, 58)
        h.addWidget(self.get, 0, Qt.AlignVCenter)
        return w

    def draw_items(self):
        empty(self.il)
        for i, x in enumerate(self.items):
            f = QFrame()
            f.setObjectName("tile")
            f.setFixedHeight(54)
            l = lay(QHBoxLayout, f, (10, 0, 8, 0), 9)
            p = QLabel()
            gun = x["kind"] == "stone"
            a = x["a"] if x["kind"] == "sigil" else core.WNAME[x["weapon"]][0] if gun else x["name"]
            p.setPixmap(seal_pixmap(a, COLOR[kinds.group(a)] if x["kind"] == "sigil" else COLOR["Weapon" if gun else "Summon"], 34))
            l.addWidget(p)
            t = lay(QVBoxLayout, s=0)
            t.addStretch(1)
            if gun:
                t.addWidget(label("{1}: {0}".format(*core.WNAME[x["weapon"]]), "h3"))
                t.addWidget(label(f"{x['a']} / {x['b']} / {x['c']}", "dim"))
            else:
                t.addWidget(label(f"{x['a']} + {x['b']}" if x["kind"] == "sigil" else f"{x['name']}: {x['main']}", "h3"))
                t.addWidget(label(f"Level {x['lv']}" + ("" if x["kind"] == "sigil" else f", {x['bonus']} +{x['value']}"), "dim"))
            t.addStretch(1)
            l.addLayout(t)
            s = Stepper(x["qty"], 0)
            s.setVisible(not gun)
            s.changed.connect(lambda n, i=i: self.change([{**y, "qty": n} if j == i else y for j, y in enumerate(self.items) if j != i or n]))
            l.addWidget(s)
            l.addWidget(button("\u2715", lambda i=i: self.change([y for j, y in enumerate(self.items) if j != i]), "link", "Remove"))
            self.il.addWidget(f)
        if not self.items:
            self.il.addWidget(label("Items you add show up here.", "dim"))
        self.il.addStretch(1)
        self.refresh()

    def refresh(self):
        n = sum(x["qty"] for x in self.items)
        self.count.setText(f"Your list ({n})" if n else "Your list")
        self.get.setText(f"Get {n} item{'s' * (n != 1)}" if n else "List is empty")
        self.get.setEnabled(bool(n and self.sf and not self.busy))
        for b, on in zip(self.links, (self.past, self.items, self.items)):
            b.setEnabled(bool(on))
        if self.sf:
            self.room.setText(f"Room for {self.sf.sigil_free} sigils and {self.sf.summon_free} summons")

    def change(self, items):
        self.past.append(self.items)
        self.items = items
        QTimer.singleShot(0, self.draw_items)

    def push(self, new):
        items = copy.deepcopy(self.items)
        for n in new:
            if n["kind"] == "stone":  # one set per weapon: the newest wins
                items = [x for x in items if x.get("weapon") != n["weapon"]] + [dict(n)]
                continue
            for x in items:
                if {**x, "qty": 0} == {**n, "qty": 0} and x["qty"] + n["qty"] <= core.MAX_QTY:
                    x["qty"] += n["qty"]
                    break
            else:
                items.append(dict(n))
        self.change(items)
        self.say("Added")
        QTimer.singleShot(60, lambda: self.scroll.horizontalScrollBar().setValue(10 ** 6))

    def undo(self):
        if self.past and self.stack.currentWidget() is self.browse:
            self.items = self.past.pop()
            QTimer.singleShot(0, self.draw_items)

    def save_build(self):
        n, ok = QInputDialog.getText(self, "Save as build", "Name for this build:")
        if ok and n.strip():
            def work():
                core.save_build(n.strip(), self.items)
                self.go("build")
                self.say("Build saved")
            self.guard(work)

    # ---- shared
    def say(self, t):
        self.msg.setText(t)
        self.saytime = getattr(self, "saytime", 0) + 1
        k = self.saytime
        if not self.busy:
            QTimer.singleShot(5000, lambda: self.msg.setText("") if k == self.saytime else None)

    def error(self, e):
        m = QMessageBox(self)
        m.setWindowTitle("Something needs attention")
        m.setTextFormat(Qt.PlainText)
        m.setText(str(e))
        m.exec()

    def guard(self, fn):
        try:
            return fn()
        except (core.SaveError, live.LiveError, OSError) as e:
            self.error(e)

    def run(self, t, work, done, page=False):
        if self.busy:
            return
        self.busy = True
        self.refresh()
        if page:
            p, _ = self.page(t, "Please keep the game open." if live.find_pid() else "", None)
            self.show_page(p)
        else:
            self.say(t)

        def job():
            try:
                r = (done, work())
            except Exception as e:  # shown to the user, never swallowed
                r = (lambda e: (self.home(), self.error(e)), e)
            self.job.emit(*r)
        threading.Thread(target=job, daemon=True).start()

    def _finish(self, fn, r):
        self.busy = False
        self.say("")
        fn(r)
        self.refresh()

    def slot_name(self, p):
        n = os.path.basename(p)
        return f"Slot {n[8]}" if os.path.dirname(p) == core.SAVES and n[8:9].isdigit() and len(n) == 13 else n

    def pick_slot(self, *_):
        i = self.slot.currentIndex()
        p = self.slot.itemData(i)
        if self.busy:
            return self.slot.setCurrentText(self.slot_name(self.path))
        if p is None:
            p = QFileDialog.getOpenFileName(self, "Choose a save", core.SAVES or "", "Relink save (SaveData*.dat)")[0]
            if not p:
                return self.slot.setCurrentText(self.slot_name(self.path) if self.sf else "")
        self.home()
        self.open(os.path.normpath(p))

    def open(self, path):
        self.path, self.sf = path, None
        self.slot.clear()
        for p in dict.fromkeys(core.slots() + [path]):
            self.slot.addItem(self.slot_name(p), p)
        self.slot.addItem("Other file...", None)
        self.slot.setCurrentText(self.slot_name(path))

        def done(sf):
            self.sf, self.game = sf, None
            if self.view == "stone":
                self.shown = None
                self.fill()
        self.run("Opening your save...", lambda: core.SaveFile(path), done)

    # ---- full screens
    def page(self, title, sub, back="home", warn=False):
        w = QWidget()
        o = lay(QVBoxLayout, w, (40, 34, 40, 28), 6)
        o.addWidget(label(title, "h1", True))
        if sub:
            o.addWidget(label(sub, "warn" if warn else "dim", True))
        o.addSpacing(14)
        c = lay(QVBoxLayout, s=12)
        o.addLayout(c, 1)
        w.foot = lay(QHBoxLayout, s=12)
        if back:
            w.foot.addWidget(button("Back", getattr(self, back)))
        w.foot.addStretch(1)
        o.addSpacing(10)
        o.addLayout(w.foot)
        return w, c

    def show_page(self, p):
        old = self.stack.currentWidget()
        self.stack.addWidget(p)
        self.stack.setCurrentWidget(p)
        if old is not self.browse:
            self.stack.removeWidget(old)
            old.deleteLater()

    def home(self):
        old = self.stack.currentWidget()
        self.stack.setCurrentWidget(self.browse)
        if old is not self.browse:
            self.stack.removeWidget(old)
            old.deleteLater()

    def steps(self, l, steps):
        for i, s in enumerate(steps, 1):
            r = lay(QHBoxLayout, s=12)
            n = label(str(i), "h3")
            n.setAlignment(Qt.AlignCenter)
            n.setFixedSize(28, 28)
            n.setStyleSheet(f"background: {LINE}; border-radius: 14px;")
            r.addWidget(n)
            r.addWidget(label(s, "", True), 1)
            l.addLayout(r)

    def how(self):
        n = {k: sum(x["qty"] for x in self.items if x["kind"] == k) for k in ("sigil", "summon")}
        full = n["sigil"] > self.sf.sigil_free or n["summon"] > self.sf.summon_free
        stone = any(x["kind"] == "stone" for x in self.items)
        p, c = self.page("How do you want to get them?", "")
        r = lay(QHBoxLayout, s=20)
        c.addLayout(r)
        c.addStretch(1)
        self.ways = []
        for t, sub, st, b, fn, block in (
                ("Swap", "Stay in the game. Old items you choose turn into the new ones.",
                 ["Keep the game open, any window mode", "Choose old items to give up", "Save in the game"],
                 "Swap old items", self.start_swap, "Imbued traits only work with Add." if stone else
                 "" if live.find_pid() else "Start the game and load your save first."),
                ("Add", "Keep everything you own and get extra items.",
                 ["Go back to the title screen", "Press Add here", "Load your save again"],
                 "Add as new items", self.start_add, "Not enough room in your inventory." if full else "")):
            f = QFrame()
            f.setObjectName("panel")
            l = lay(QVBoxLayout, f, 28, 12)
            i = QLabel()
            i.setPixmap(seal_pixmap(t, COLOR["Character"] if t == "Swap" else COLOR["Defense & support"], 64))
            l.addWidget(i)
            l.addWidget(label(t, "h1"))
            l.addWidget(label(sub, "dim", True))
            l.addSpacing(8)
            self.steps(l, st)
            l.addSpacing(12)
            x = button(b, fn, "gold")
            x.setEnabled(not block)
            l.addWidget(x)
            l.addWidget(label(block, "warn", True))
            r.addWidget(f, 1)
            self.ways.append(x)
        self.show_page(p)

    def rows_list(self, rows):
        s = QScrollArea()
        s.setWidgetResizable(True)
        w = QWidget()
        l = lay(QVBoxLayout, w, (0, 0, 8, 0), 8)
        for a, b in rows:
            f = QFrame()
            f.setObjectName("tile")
            h = lay(QHBoxLayout, f, (16, 12, 16, 12), 16)
            if a:
                x = label(a, "dim", True)
                h.addWidget(x, 5)
                h.addWidget(label("\u2192", "warn"))
            h.addWidget(label(b, "h3", True), 5)
            l.addWidget(f)
        l.addStretch(1)
        s.setWidget(w)
        return s

    # ---- add as new
    def start_add(self):
        sf, items = self.sf, copy.deepcopy(self.items)
        self.run("Preparing the new save...", lambda: sf.build(items), lambda new: self.confirm_add(sf, items, new), True)

    def confirm_add(self, sf, items, new):
        n = sum(x["qty"] for x in items)
        s = "s" * (n != 1)
        p, c = self.page(f"Add {n} new item{s} to {self.slot_name(sf.path)}?", "Everything you own stays" + (", but imbued traits on the weapons below are replaced"
                         if any(x["kind"] == "stone" for x in items) else "") + ". Your saves are backed up first.", "how")
        c.addWidget(self.rows_list([("", f"{x['qty']} \u00d7  {core.describe(x)}") for x in items]), 1)
        own = os.path.dirname(sf.path) == core.SAVES
        self.ready = Check("I am at the title screen, or the game is closed")
        c.addWidget(self.ready)
        self.ok = button(f"Add {n} item{s}", lambda: self.put(sf, new, n), "gold")
        self.ok.setEnabled(False)
        self.ready.toggled.connect(lambda v: self.ok.setEnabled(v and own))
        p.foot.addWidget(button("Save as a separate file", lambda: self.as_file(sf, new)))
        p.foot.addWidget(self.ok)
        self.show_page(p)

    def put(self, sf, new, n):
        b = self.guard(lambda: core.install(new, sf))
        if b:
            self.change([])
            self.done(f"{n} new item{'s' * (n != 1)} added", [f"In the game, load {self.slot_name(sf.path)}", "Open your inventory or gear"],
                      f"Backup: {b}")
            self.open(sf.path)

    def as_file(self, sf, new):
        f = self.guard(lambda: core.write_new(new, sf.path))
        if f:
            self.done("Saved as a separate file", ["Your real save was not changed", f"New file: {f}"], "")

    # ---- swap in the running game
    def connect_game(self):
        """Always re-reads the save: equipped summons are only known from the file."""
        sf = core.SaveFile(self.path)
        if self.game and self.game.alive():
            return sf, self.game
        pid = str(live.find_pid())
        g = live.Game(sf.save, self.user["addr"].get(pid))
        self.user["addr"] = {pid: [g.a_sigil, g.a_summon]}
        core.save_user(self.user)
        return sf, g

    def start_swap(self):
        items = core.expand(copy.deepcopy(self.items))

        def work():
            sf, g = self.connect_game()
            return sf, g, {k: core.live_items(g, sf, k) for k in ("sigil", "summon") if any(x["kind"] == k for x in items)}

        def done(r):
            self.sf, self.game, have = r
            self.targets(items, have, {})
        self.run("Reading your items from the game. The first time can take a minute.", work, done, True)

    def targets(self, items, have, chosen):
        kind = next((k for k in have if k not in chosen), None)
        if not kind:
            return self.confirm_swap(items, chosen)
        need = sum(x["kind"] == kind for x in items)
        p, c = self.page(f"Choose {need} {kind}{'s' * (need != 1)} to give up",
                         "Equipped items are hidden." + ("" if kind == "sigil" else " Save in the game first if you just changed summons."), "how")
        rows = sorted(have[kind], key=lambda r: (r[1][6 if kind == "sigil" else 4], r[2]))
        keep = {}
        top = lay(QHBoxLayout, s=12)
        q = QLineEdit()
        q.setPlaceholderText("Search your items")
        top.addWidget(q, 1)
        lst = QListWidget()
        lst.setObjectName("rows")
        lst.setUniformItemSizes(True)
        lst.setSelectionMode(QAbstractItemView.NoSelection)
        cnt = label("", "h3")
        nxt = button("Next", lambda: self.targets(items, have, {**chosen, kind: list(keep.values())}), "gold")

        def count():
            cnt.setText(f"{len(keep)} of {need} chosen")
            nxt.setEnabled(len(keep) == need)

        def paint(i):
            r = i.data(Qt.UserRole)
            on = r[0] in keep
            i.setText(("\u2611   " if on else "\u2610   ") + r[2])
            i.setForeground(QColor(GOLD if on else TEXT))

        def tick(i):
            r = i.data(Qt.UserRole)
            if r[0] in keep:
                del keep[r[0]]
            elif len(keep) < need:
                keep[r[0]] = r
            else:
                cnt.setText(f"Already {need} chosen. Untick one first.")
                return
            paint(i)
            count()

        def fill(first=False):
            hit = core.search(q.text(), rows, lambda r: r[2])
            if first:
                hit.sort(key=lambda r: r[0] not in keep)
            lst.clear()
            for r in hit:
                i = QListWidgetItem()
                i.setData(Qt.UserRole, r)
                paint(i)
                lst.addItem(i)
            count()

        def lowest():
            for r in rows:
                if len(keep) < need:
                    keep.setdefault(r[0], r)
            fill(True)
        lst.itemClicked.connect(tick)
        q.textChanged.connect(lambda *_: fill())
        top.addWidget(button("Pick the lowest levels for me", lowest))
        c.addLayout(top)
        c.addWidget(lst, 1)
        p.foot.addWidget(cnt)
        p.foot.addWidget(nxt)
        fill()
        self.picker = dict(list=lst, tick=tick, lowest=lowest, keep=keep, find=q, next=nxt)
        self.show_page(p)

    def confirm_swap(self, items, chosen):
        def make():
            left, out = {k: list(v) for k, v in chosen.items()}, []
            for x in items:
                i, old, name = left[x["kind"]].pop(0)
                out.append((x["kind"], i, old, core.live_record(x, old, self.sf), name, core.describe(x)))
            return out
        plan = self.guard(make)
        if not plan:
            return
        n = len(plan)
        p, c = self.page(f"Swap {n} item{'s' * (n != 1)}?", "The items on the left will be gone.", "how", True)
        c.addWidget(self.rows_list([(x[4], x[5]) for x in plan]), 1)
        self.ok = button(f"Swap {n} item{'s' * (n != 1)}", lambda: self.apply(plan), "gold")
        p.foot.addWidget(self.ok)
        self.show_page(p)

    def _write(self, steps):
        done = []
        try:
            for s in steps:
                self.game.write(*s)
                done.append(s)
            return done, None
        except Exception as e:  # report exactly how far it got
            return done, e

    def apply(self, plan):
        def done(r):
            ok, e = r
            if not ok:
                self.home()
                return self.error(e)
            self.last = ok
            self.change([])
            t = f"{len(ok)} item{'s' * (len(ok) != 1)} swapped"
            self.done(t if not e else f"{t} of {len(plan)}, then it stopped",
                      ["Go back to the game and reopen your item list", "Save in the game to keep the change"],
                      f"Reason: {e}" if e else "Not what you wanted? Undo it here before you leave this screen.", True)
        self.run("Swapping...", lambda: self._write([x[:4] for x in plan]), done, True)

    def undo_live(self):
        steps = [(k, i, new, old) for k, i, old, new in reversed(self.last)]

        def done(r):
            ok, e = r
            self.last = self.last[:len(steps) - len(ok)]
            t = "Swap undone" if not e else f"{len(ok)} of {len(steps)} items restored, then it stopped"
            self.done(t, ["Your old items are back", "If you already saved in the game, save again"] if not e else
                      ["Try the undo again"], f"Reason: {e}" if e else "", bool(e))
        self.run("Restoring your items...", lambda: self._write(steps), done, True)

    def done(self, title, steps, note, undo=False):
        p, c = self.page(title, "", None)
        f = QFrame()
        f.setObjectName("panel")
        l = lay(QVBoxLayout, f, 28, 14)
        l.addWidget(label("What to do now", "h2"))
        self.steps(l, steps)
        c.addWidget(f)
        if note:
            c.addWidget(label(note, "dim", True))
        c.addStretch(1)
        if undo:
            p.foot.insertWidget(0, button("Undo this swap", self.undo_live))
        p.foot.addWidget(button("Make more items", self.home, "gold"))
        self.show_page(p)


def main():
    if sys.argv[1:2] == ["--keeper"]:
        return keeper.main(*sys.argv[2:5])
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(QSS)
    w = Window()
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
