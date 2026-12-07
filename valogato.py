# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 szabiz - see the LICENSE file.
"""
Válogató – képnézegető és szelektáló a DupPickTool-hoz (a kep_osszehasonlito.py mellé kell tenni).
Csak a Python alapkönyvtárát használja; a képeket a főprogram GDI+ olvasója kicsinyíti.
A főprogram a "Válogató" gombbal indítja:  valogato.Sorter(app, api)
  app – a főablak (App), api – a főprogram modulja (tr, gdi, collect, to_recycle_bin, ...).
A főprogramot nem importálja, így nem töltődik be kétszer.
Változások:
  • "EXIF forgatás" rádiógomb a "Sorrend" menü után (alapból kikapcsolva; újabb kattintás kikapcsolja);
  • a két rádiógomb helyett egyetlen "Négyzet nézet" jelölőnégyzet van, az "Álló képek kisebben" után;
  • a négyzet nézet mindig a kép KÖZEPÉT mutatja, a lehető legnagyobb négyzetes kivágásban
    (a kép rövidebb oldala adja a négyzet oldalát, a hosszabb oldalból középről vág);
  • a "Hézag" csúszka a képek alatt/fölött is egyformán dolgozik;
  • a "Képek / Kijelölve" számláló a jobb alsó sarokban, egymás mellett jelenik meg;
  • a két csúszka (Képméret, Hézag) egyforma, jobb szélen, a bal oldali két gombsorral egy-egy sorban áll;
  • a "Lista ürítése" mellett lenyíló menü adja a képek sorrendjét (név, méret, adatméret; oda-vissza);
  • a beállítások (képméret, hézag, kapcsolók, mappák, ablakméret) megmaradnak a következő indításig:
    %APPDATA%\\KepOsszehasonlito\\valogato_beallitasok.json (ugyanabban a mappában, ahol a főprogram is tárol).
"""
import json
import os
import queue
import re
import shutil
import sys
import threading
import time
import tkinter as tk
from bisect import bisect_left, bisect_right
from collections import OrderedDict
from tkinter import filedialog, messagebox, ttk
PAD = 8                       # alapértelmezett térköz a képek körül (a hézag ennek a kétszerese)
PAD_MAX = 16                  # a csúszka legfeljebb ennyit enged (kétszerese a mostaninak)
NAME_H = 16                   # a fájlnév sorának magassága
SLIDER_LEN = 180              # mindkét csúszka egyforma hosszú
SETTINGS_FILE = "valogato_beallitasok.json"
# képméret-fokozatok: szám = képpont; ("row", n) = n kép van egymás mellett (az ablak szélességéhez igazodik)
LEVELS = (96, 160, 240, ("row", 4), ("row", 2))
DEFAULT_LEVEL = 1
THREADS = max(2, min(os.cpu_count() or 2, 8))   # ennyi kép készül egyszerre
PREFETCH_MAX = 600            # a látható rész előtt/után ennyi képet tölt előre
CACHE_BYTES = 120_000_000     # a kicsinyített képek memóriakerete
FADE = 0.55                   # a kijelölt kép ennyire halványodik a fehér felé
FADE_TABLE = bytes(round(i * (1 - FADE) + 255 * FADE) for i in range(256))
TEXT = {   # kulcs: (angol, magyar); ami itt nincs, azt a főprogram szótárából veszi
    "sorter": ("Sorter", "Válogató"),
    "copy": ("Copy", "Másolás"),
    "cut": ("Cut", "Kivágás"),
    "import_folder": ("Load folder…", "Mappa betöltése…"),
    "import_marked": ("Import duplicates", "Duplák átvétele"),
    "size": ("Picture size:", "Képméret:"),
    "order": ("Order:", "Sorrend:"),
    "name_asc": ("Name (A → Z)", "Név (A → Z)"),
    "name_desc": ("Name (Z → A)", "Név (Z → A)"),
    "dims_asc": ("Dimensions: smaller first", "Méret: kisebb elöl"),
    "dims_desc": ("Dimensions: larger first", "Méret: nagyobb elöl"),
    "bytes_asc": ("File size: smaller first", "Adatméret: kisebb elöl"),
    "bytes_desc": ("File size: larger first", "Adatméret: nagyobb elöl"),
    "sorting": ("Reading picture dimensions…", "Képméretek beolvasása…"),
    "sorted": ("Sorted: {order}.", "Rendezve: {order}."),
    "exif": ("EXIF rotation", "EXIF forgatás"),
    "tight": ("Tight rows", "Szoros sorok"),
    "small": ("Smaller portraits", "Álló képek kisebben"),
    "square_view": ("Square view", "Négyzet nézet"),
    "gap": ("Gap:", "Hézag:"),
    "per_row": ("{n} per row", "{n} egymás mellett"),
    "count": ("Pictures: {n}    Selected: {s}", "Képek: {n}    Kijelölve: {s}"),
    "ready": ("Load a folder or import the duplicates from the main window.",
              "Tölts be egy mappát, vagy vedd át a főablakban talált duplákat."),
    "empty": ("No pictures yet.\n\nPress \"Load folder…\" (with or without subfolders) or "
              "\"Import duplicates\".\n\nClick = select / deselect (the picture fades).   "
              "Shift + click = range.   Ctrl + A = all.   Esc = none.   Double click = open.\n"
              "Del = Recycle Bin.   Shift + Del = permanently.   Ctrl + wheel = picture size.",
              "Még nincs kép.\n\nNyomd meg a \"Mappa betöltése…\" gombot (almappákkal vagy anélkül), "
              "vagy a \"Duplák átvétele\" gombot.\n\nKattintás = kijelölés / visszavonás "
              "(a kép elhalványodik).   Shift + kattintás = tartomány.   Ctrl + A = mind.   Esc = semmi.   "
              "Dupla kattintás = megnyitás.\nDel = Lomtár.   Shift + Del = végleg.   "
              "Ctrl + görgő = képméret."),
    "loading": ("Reading folder…", "Mappa beolvasása…"),
    "loaded": ("{n} picture(s) added.", "{n} kép hozzáadva."),
    "no_pics": ("No new pictures found.", "Nem találtam új képet."),
    "no_marked": ("There are no duplicates in the main window.\nRun the comparison there first.",
                  "A főablakban nincs dupla kép.\nElőbb futtasd le ott az összehasonlítást."),
    "none_sel_title": ("Nothing selected", "Nincs kijelölt kép"),
    "none_sel": ("Select pictures first: click on them (Ctrl / Shift + click for more).",
                 "Előbb jelölj ki képeket: kattints rájuk (többhöz Ctrl / Shift + kattintás)."),
    "dest_copy": ("Copy the selected pictures to…", "Hová másoljam a kijelölt képeket?"),
    "dest_cut": ("Move the selected pictures to…", "Hová helyezzem át a kijelölt képeket?"),
    "copied": ("{n} file(s) copied to {folder}.", "{n} fájl átmásolva ide: {folder}."),
    "moved": ("{n} file(s) moved to {folder}.", "{n} fájl áthelyezve ide: {folder}."),
    "perm_warning": ("⚠  WARNING!  The files will be deleted PERMANENTLY!",
                     "⚠  FIGYELEM!  A fájlok VÉGLEGESEN törlődnek!"),
}
ORDERS = ("name_asc", "name_desc", "dims_asc", "dims_desc", "bytes_asc", "bytes_desc")
def name_key(path):
    """Név szerint, mint az Intézőben: kep2 a kep10 előtt; azonos névnél a mappa dönt."""
    parts = re.split(r"(\d+)", os.path.basename(path).casefold())
    return ([(0, int(x), "") if x.isdecimal() else (1, 0, x) for x in parts if x], path.casefold())
def file_bytes(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return -1
GEOMETRY_RE = re.compile(r"^(\d+)x(\d+)(?:([+-]-?\d+)([+-]-?\d+))?$")
def settings_path(api):
    """A beállításfájl helye: %APPDATA%\\KepOsszehasonlito\\ – ugyanaz a mappa, mint a főprogramé."""
    return os.path.join(os.path.dirname(api.SETTINGS_FILE), SETTINGS_FILE)
def old_settings_paths():
    """A korábbi változat helyei (a program mappája, illetve a felhasználó mappája)."""
    program = sys.executable if getattr(sys, "frozen", False) else __file__
    return (os.path.join(os.path.dirname(os.path.abspath(program)), SETTINGS_FILE),
            os.path.join(os.path.expanduser("~"), SETTINGS_FILE))
def load_settings(api):
    """Az %APPDATA% alatti fájl; ha még nincs, egyszer átveszi a régi helyen lévő beállításokat."""
    for path in (settings_path(api),) + old_settings_paths():
        if os.path.isfile(path):
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                return data if isinstance(data, dict) else {}
            except (OSError, ValueError):
                return {}
    return {}
def clamp_int(value, low, high, default):
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default
def exif_orientation(path):
    """A JPG EXIF tájolása (1–8); ha nincs vagy nem olvasható, 1 (nem kell forgatni)."""
    try:
        with open(path, "rb") as f:
            if f.read(2) != b"\xff\xd8":
                return 1
            while True:
                head = f.read(4)
                if len(head) < 4 or head[0] != 0xFF or head[1] in (0xD9, 0xDA):
                    return 1
                size = int.from_bytes(head[2:], "big") - 2
                if size < 0:
                    return 1
                if head[1] != 0xE1:
                    f.seek(size, 1)
                    continue
                data = f.read(size)
                if data[:6] != b"Exif\0\0":
                    continue                          # pl. XMP blokk: keressük tovább
                tiff = data[6:]
                order = {b"II": "little", b"MM": "big"}.get(tiff[:2])
                if order is None:
                    return 1
                num = lambda pos, n: int.from_bytes(tiff[pos:pos + n], order)
                start = num(4, 4)
                for i in range(num(start, 2)):
                    entry = start + 2 + 12 * i
                    if num(entry, 2) == 0x0112:       # Orientation
                        value = num(entry + 8, 2)
                        return value if 1 <= value <= 8 else 1
                return 1
    except OSError:
        return 1
def orient_rgb(rgb, w, h, o):
    """Az RGB kép elforgatása / tükrözése az EXIF tájolás szerint. Visszaad: (RGB, sz, m)."""
    if o in (2, 3):                                   # 180°-os forgatás
        rev = rgb[::-1]
        out = bytearray(rev)
        out[0::3], out[2::3] = rev[2::3], rev[0::3]
        rgb = bytes(out)
    if o in (2, 4):                                   # függőleges tükrözés (2: a 180° után vízszintes lesz)
        stride = w * 3
        rgb = b"".join(rgb[y * stride:(y + 1) * stride] for y in range(h - 1, -1, -1))
    if o < 5:
        return rgb, w, h
    out, stride, new_stride = bytearray(len(rgb)), w * 3, h * 3
    for row in range(w):                              # 5–8: a szélesség és a magasság felcserélődik
        x = w - 1 - row if o in (7, 8) else row
        for c in range(3):
            column = rgb[x * 3 + c::stride]
            out[row * new_stride + c:(row + 1) * new_stride:3] = column[::-1] if o in (6, 7) else column
    return bytes(out), h, w
class Thumb:
    """Egy kicsinyített kép: a normál és (igény szerint) a halványított változata."""
    __slots__ = ("photo", "rgb", "w", "h", "faded")
    def __init__(self, photo=None, rgb=b"", w=0, h=0):
        self.photo, self.rgb, self.w, self.h, self.faded = photo, rgb, w, h, None
    def fade(self, master):
        if self.faded is None:
            data = b"P6 %d %d 255\n" % (self.w, self.h) + self.rgb.translate(FADE_TABLE)
            self.faded = tk.PhotoImage(master=master, data=data, format="PPM")
        return self.faded
def unique_target(folder, path):
    """Az új fájl útvonala; ha a név foglalt, ' (2)', ' (3)' … kerül mögé. Nem ír felül semmit."""
    name, ext = os.path.splitext(os.path.basename(path))
    target = os.path.join(folder, name + ext)
    n = 2
    while os.path.exists(target):
        target = os.path.join(folder, f"{name} ({n}){ext}")
        n += 1
    return target
class Sorter(tk.Toplevel):
    def __init__(self, app, api):
        super().__init__(app)
        self.app, self.api = app, api
        self._closed = False
        self._ready = False             # amíg az ablak fel nem épült, nem mentünk beállítást
        self._save_job = None
        self._normal_geo = ""
        saved = load_settings(api)
        self.items = []                 # a képek útvonalai, megjelenítési sorrendben
        self.known = set()              # ugyanezek normalizált kulccsal (kettős betöltés ellen)
        self.selected = set()
        self.anchor = None              # Shift-kijelölés kezdőpontja
        self.level = clamp_int(saved.get("level"), 0, len(LEVELS) - 1, DEFAULT_LEVEL)
        self.pad = clamp_int(saved.get("pad"), 0, PAD_MAX, PAD)   # a hézag fele (a hézag = 2 × pad)
        spec = LEVELS[self.level]
        self.size = spec if isinstance(spec, int) else LEVELS[DEFAULT_LEVEL]
        self.name_h = NAME_H
        self.box = (self.size, self.size)   # ekkora dobozba kicsinyítjük a képeket
        self.cell_w = 1
        self.row_top = [0]              # a sorok teteje (a sorok magassága változhat)
        self.dims = {}                  # útvonal -> (szélesség, magasság), ha már ismert
        self.orient = {}                # útvonal -> EXIF tájolás (1–8)
        self.dims_version = self.items_version = 0
        self._layout_key = None
        self.order = saved.get("order") if saved.get("order") in ORDERS else ORDERS[0]
        self._sort_pending = False      # méret szerinti rendezés vár a méretek beolvasására
        self.tight = bool(saved.get("tight", False))
        self.small = bool(saved.get("small", False))
        self.square = bool(saved.get("square", False))   # négyzet nézet (a kép közepe, legnagyobb négyzet)
        self._thumb_square = self.square                # milyen nézethez készült a gyorsítótár
        self.exif = bool(saved.get("exif", False))       # forgatás az EXIF szerint
        self._thumb_exif = self.exif
        self._dim_alive = False
        self._relayout_job = None
        self.cols, self.rows, self.offset = 1, 0, 0
        self.cache = OrderedDict()      # útvonal -> Thumb
        self.busy = False
        self.last_dest = saved.get("last_dest", "") if os.path.isdir(saved.get("last_dest", "")) else ""
        self.last_folder = saved.get("last_folder", "") if os.path.isdir(saved.get("last_folder", "")) else ""
        self.status_key = ("ready", {})
        self.translated = []
        self._redraw_job = None
        self._lock = threading.Lock()
        self._wanted, self._inflight = [], set()
        self._wake = threading.Event()
        self._results = queue.Queue()   # (útvonal, méret, eredmény) a kicsinyítő szálból
        self._events = queue.Queue()    # a mappa-beolvasó szál üzenetei
        self.minsize(900, 400)
        self.geometry(self._saved_geometry(saved) or "1100x720")
        self.bin_icon = api.bin_image(self)
        self.v_noask = tk.BooleanVar(value=False)    # induláskor mindig kérdez (biztonsági okból nem mentjük)
        self.v_rec = tk.BooleanVar(value=bool(saved.get("recursive", True)))
        self.v_pics = tk.BooleanVar(value=bool(saved.get("pics_only", False)))   # csak a képek, fájlnév nélkül
        self.v_tight = tk.BooleanVar(value=self.tight)   # szoros sorok: a sor a legmagasabb képéhez igazodik
        self.v_small = tk.BooleanVar(value=self.small)   # az álló képek kisebbek, kevesebb a fehér köz
        self.v_square = tk.BooleanVar(value=self.square)  # négyzet nézet
        self.v_exif = tk.BooleanVar(value=self.exif)
        try:
            api.gdi()                   # a GDI+ induljon el a fő szálon, mielőtt a kicsinyítő szál használja
        except OSError:
            pass
        self._build()
        self.apply_language()
        self.protocol("WM_DELETE_WINDOW", self.close)
        for key, command in (("<Delete>", lambda e: self.delete(False)),
                             ("<Shift-Delete>", lambda e: self.delete(True)),
                             ("<Control-Shift-Delete>", lambda e: self.delete(True)),
                             ("<Control-a>", lambda e: self.select_all()),
                             ("<Control-A>", lambda e: self.select_all()),
                             ("<Control-c>", lambda e: self.transfer(False)),
                             ("<Control-x>", lambda e: self.transfer(True)),
                             ("<Escape>", lambda e: self.select_none()),
                             ("<Prior>", lambda e: self.scroll_pages(-1)),
                             ("<Next>", lambda e: self.scroll_pages(1)),
                             ("<Home>", lambda e: self.scroll_to(0.0)),
                             ("<End>", lambda e: self.scroll_to(1.0)),
                             ("<MouseWheel>", self.on_wheel),
                             ("<Button-4>", self.on_wheel),
                             ("<Button-5>", self.on_wheel)):
            self.bind(key, command)
        for _ in range(THREADS):
            threading.Thread(target=self._worker, daemon=True).start()
        self.after(40, self._poll)
        if api.WINDOWS and saved.get("zoomed", True):
            self.state("zoomed")
        self.bind("<Configure>", self.on_configure)
        self.canvas.focus_set()
        self._ready = True
    # ───────────── beállítások mentése / betöltése ─────────────
    def _saved_geometry(self, saved):
        """A mentett ablakméret/-hely, ha értelmes és belefér a képernyőre; különben None."""
        m = GEOMETRY_RE.match(str(saved.get("geometry", "")))
        if not m:
            return None
        w, h = int(m.group(1)), int(m.group(2))
        if w < 900 or h < 400:
            return None
        if m.group(3) is None:
            return f"{w}x{h}"
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        # a Tk negatív helyet "+-207" alakban ad; a "-207" a jobb / alsó széltől mért távolság
        x, y = (int(text[1:]) if text[0] == "+" else screen - length - int(text[1:])
                for text, screen, length in ((m.group(3), sw, w), (m.group(4), sh, h)))
        if x > sw - 100 or y > sh - 100 or x < -10 or y < -10:
            return f"{w}x{h}"                 # a hely kilógna a képernyőről: csak a méret marad
        return f"{w}x{h}+{x}+{y}"
    def settings(self):
        try:
            zoomed = self.state() == "zoomed"
        except tk.TclError:
            zoomed = False
        return {"level": self.level, "pad": self.pad, "tight": self.tight, "small": self.small, "square": self.square,
                "exif": self.exif,
                "order": self.order,
                "pics_only": self.v_pics.get(), "recursive": self.v_rec.get(),
                "last_folder": self.last_folder, "last_dest": self.last_dest,
                "zoomed": zoomed, "geometry": self._normal_geo}
    def save_settings(self):
        if not self._ready:
            return
        path = settings_path(self.api)
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.settings(), f, ensure_ascii=False, indent=2)
            os.replace(tmp, path)
        except OSError:
            pass                              # a mentés hibája ne zavarja a munkát
    def schedule_save(self):
        """Késleltetett mentés: csúszka húzása közben nem ír minden lépésnél."""
        if self._save_job is None and self._ready and not self._closed:
            self._save_job = self.after(500, self._do_save)
    def _do_save(self):
        self._save_job = None
        if not self._closed:
            self.save_settings()
    def on_configure(self, event):
        if event.widget is self and not self._closed:
            try:
                if self.state() == "normal":
                    self._normal_geo = self.geometry()
            except tk.TclError:
                return
            self.schedule_save()
    # ───────────── felépítés ─────────────
    def t(self, key, **values):
        pair = TEXT.get(key)
        if pair is None:
            return self.api.tr(key, **values)
        text = pair[1 if self.api.LANG == "hu" else 0]
        return text.format(**values) if values else text
    def _widget(self, cls, parent, key, **options):
        widget = cls(parent, **options)
        self.translated.append((widget, key))
        return widget
    def _build(self):
        W = self._widget
        # közös rács: balra a két gombsor, jobb szélen a két csúszka, soronként egy vonalban
        header = self.header = ttk.Frame(self, padding=8)
        header.pack(fill="x")
        header.columnconfigure(1, weight=1)     # ez a köz tolja a csúszkákat a jobb szélre
        source = ttk.Frame(header)
        source.grid(row=0, column=0, sticky="w", pady=(0, 4))
        W(ttk.Button, source, "import_folder", command=self.import_folder).pack(side="left")
        W(ttk.Checkbutton, source, "recursive", variable=self.v_rec,
          command=self.options_changed).pack(side="left", padx=8)
        W(ttk.Button, source, "import_marked", command=self.import_marked).pack(side="left")
        W(ttk.Button, source, "clear", command=self.clear).pack(side="left", padx=8)
        W(ttk.Label, source, "order").pack(side="left", padx=(8, 4))
        self.order_box = ttk.Combobox(source, state="readonly", width=24)
        self.order_box.pack(side="left")
        self.order_box.bind("<<ComboboxSelected>>", self.on_order)
        for key in ("<MouseWheel>", "<Button-4>", "<Button-5>"):    # a görgő ne váltson véletlenül sorrendet
            self.order_box.bind(key, self.on_wheel)
        W(ttk.Radiobutton, source, "exif", variable=self.v_exif, value=True,
          command=self.toggle_exif).pack(side="left", padx=(10, 0))
        actions = ttk.Frame(header)
        actions.grid(row=1, column=0, sticky="w")
        # a két csúszka egyforma, egymás alatt, párhuzamosan (a jobb szélen)
        W(ttk.Label, header, "size", anchor="w").grid(row=0, column=2, sticky="w", padx=(12, 0), pady=(0, 4))
        self.scale = ttk.Scale(header, from_=0, to=len(LEVELS) - 1, length=SLIDER_LEN, value=self.level,
                               command=self.on_scale)
        self.scale.grid(row=0, column=3, padx=6, pady=(0, 4))
        self.size_label = ttk.Label(header, width=15, anchor="w")
        self.size_label.grid(row=0, column=4, sticky="w", pady=(0, 4))
        W(ttk.Label, header, "gap", anchor="w").grid(row=1, column=2, sticky="w", padx=(12, 0))
        self.gap_scale = ttk.Scale(header, from_=0, to=PAD_MAX, length=SLIDER_LEN, value=self.pad,
                                   command=self.on_gap)
        self.gap_scale.grid(row=1, column=3, padx=6)
        self.gap_label = ttk.Label(header, width=15, anchor="w")
        self.gap_label.grid(row=1, column=4, sticky="w")
        W(ttk.Button, actions, "copy", command=lambda: self.transfer(False)).pack(side="left")
        W(ttk.Button, actions, "cut", command=lambda: self.transfer(True)).pack(side="left", padx=4)
        W(ttk.Button, actions, "delete", command=lambda: self.delete(False),
          image=self.bin_icon, compound="left").pack(side="left")
        W(ttk.Checkbutton, actions, "no_ask", variable=self.v_noask,
          command=lambda: self.canvas.focus_set()).pack(side="left", padx=(10, 0))
        W(ttk.Checkbutton, actions, "pics_only", variable=self.v_pics,
          command=self.options_toggled).pack(side="left", padx=(10, 0))
        self.cb_tight = W(ttk.Checkbutton, actions, "tight", variable=self.v_tight,
                          command=self.options_toggled)
        self.cb_tight.pack(side="left", padx=(10, 0))
        self.cb_small = W(ttk.Checkbutton, actions, "small", variable=self.v_small,
                          command=self.options_toggled)
        self.cb_small.pack(side="left", padx=(10, 0))
        # "Négyzet nézet": közvetlenül az "Álló képek kisebben" után
        W(ttk.Checkbutton, actions, "square_view", variable=self.v_square,
          command=self.options_toggled).pack(side="left", padx=(10, 0))
        self.update_view_controls()
        # állapotsor: balra az üzenet, jobbra (egymás mellett) a Képek / Kijelölve számláló
        bar = ttk.Frame(self)
        bar.pack(side="bottom", fill="x")
        self.status = ttk.Label(bar, padding=(8, 3))
        self.status.pack(side="left")
        self.count_label = ttk.Label(bar, padding=(8, 3))
        self.count_label.pack(side="right")
        area = ttk.Frame(self, padding=(8, 0, 8, 0))
        area.pack(fill="both", expand=True)
        self.vbar = ttk.Scrollbar(area, command=self._scroll_cmd)
        self.vbar.pack(side="right", fill="y")
        self.canvas = tk.Canvas(area, background="white", highlightthickness=1,
                                highlightbackground="#a0a0a0", yscrollincrement=40,
                                yscrollcommand=self.vbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self.schedule_redraw())
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Double-Button-1>", self.on_double)
    def apply_language(self):
        self.title(self.t("sorter"))
        for widget, key in self.translated:
            widget.config(text=self.t(key))
        self.set_status(*self.status_key[:1], **self.status_key[1])
        self.size_label.config(text=self.size_text(self.level))
        self.gap_label.config(text=f"{2 * self.pad} px")
        self.update_counts()
        self.order_box.config(values=[self.t(key) for key in ORDERS])
        self.order_box.current(ORDERS.index(self.order))
        self.fit_minsize()
        self.schedule_redraw()
    def fit_minsize(self):
        """Az ablak ne lehessen keskenyebb a fejlécnél, így a feliratok nem csúsznak egymásba."""
        room = self.winfo_screenwidth() - 20
        for scale in (self.scale, self.gap_scale):
            scale.config(length=SLIDER_LEN)
        self.update_idletasks()
        excess = self.header.winfo_reqwidth() - room
        if excess > 0:                          # keskeny képernyőn a két csúszka rövidül
            for scale in (self.scale, self.gap_scale):
                scale.config(length=max(60, SLIDER_LEN - excess))
            self.update_idletasks()
        self.minsize(max(900, min(self.header.winfo_reqwidth(), room)), 400)
    def set_status(self, key, **values):
        self.status_key = (key, values)
        if key == "sorted":                     # a sorrend neve a választott nyelven
            values = {"order": self.t(self.order)}
        self.status.config(text=self.t(key, **values))
    def update_counts(self):
        self.count_label.config(text=self.t("count", n=len(self.items), s=len(self.selected)))
    # ───────────── sorrend ─────────────
    def on_order(self, _event=None):
        self.order = ORDERS[self.order_box.current()]
        self.order_box.selection_clear()
        self.canvas.focus_set()
        self.sort_items()
        self.canvas.yview_moveto(0)
        self.schedule_redraw()
        self.save_settings()
    def sort_items(self):
        """A képek sorba rendezése; a kijelölés megmarad. Méretnél előbb be kell olvasni a méreteket."""
        field, direction = self.order.split("_")
        self._sort_pending = field == "dims" and any(p not in self.dims for p in self.items)
        if self._sort_pending:
            self.set_status("sorting")
            self.start_dim_scan()
            return
        anchor = self.items[self.anchor] if self.anchor is not None and self.anchor < len(self.items) else None
        if field == "name":
            self.items.sort(key=name_key, reverse=direction == "desc")
        else:
            self.items.sort(key=name_key)       # egyforma méretnél név szerint
            if field == "dims":
                key = lambda p: self.dims[p][0] * self.dims[p][1]
            else:
                key = file_bytes
            self.items.sort(key=key, reverse=direction == "desc")
        self.anchor = self.items.index(anchor) if anchor else None
        self.items_version += 1
        self.set_status("sorted")
    def _need_dims(self):
        return (self.tight and not self.square) or self._sort_pending
    # ───────────── elrendezés és rajzolás ─────────────
    def level_size(self, level):
        spec = LEVELS[level]
        if isinstance(spec, int):
            return spec
        width = self.canvas.winfo_width()
        return max(48, width // spec[1] - 2 * self.pad) if width > 50 else LEVELS[DEFAULT_LEVEL]
    def size_text(self, level):
        spec = LEVELS[level]
        return f"{spec} px" if isinstance(spec, int) else self.t("per_row", n=spec[1])
    def thumb_h(self, path):
        """A kicsinyített kép magassága; amíg a mérete nem ismert, a doboz teljes magassága."""
        d = self.dims.get(path)
        bw, bh = self.box
        if d and self.exif and self.orient.get(path, 1) >= 5:
            d = d[::-1]                         # elforgatva a szélesség és a magasság felcserélődik
        if self.square or not d or d[0] < 1 or d[1] < 1:
            return bh
        return max(1, round(d[1] * min(1.0, bw / d[0], bh / d[1])))
    def _layout(self):
        width = max(self.canvas.winfo_width(), 1)
        size = self.level_size(self.level)
        box = (size, size if self.square or not self.small else round(size * 0.75))
        view = (self.square, self.exif)
        if box != self.box or view != (self._thumb_square, self._thumb_exif):   # új méret / nézet / forgatás
            self.box, self.size = box, size
            self._thumb_square, self._thumb_exif = view
            self.cache.clear()
            with self._lock:
                self._wanted = []
        name_h = 0 if self.v_pics.get() else NAME_H
        key = (width, box, self.pad, name_h, self.tight, self.square, self.exif, len(self.items), self.items_version, self.dims_version)
        if key == self._layout_key:
            return
        self._layout_key = key
        self.name_h = name_h
        self.cell_w = size + 2 * self.pad
        self.cols = max(1, width // self.cell_w)
        self.rows = -(-len(self.items) // self.cols)
        self.offset = max(0, (width - self.cols * self.cell_w) // 2)
        extra = 2 * self.pad + name_h
        tops = [0]
        for row in range(self.rows):
            if self.tight and not self.square:   # a sor a legmagasabb (már ismert méretű) képéhez igazodik
                h = max(self.thumb_h(p) for p in self.items[row * self.cols:(row + 1) * self.cols])
            else:
                h = box[1]
            tops.append(tops[-1] + h + extra)
        self.row_top = tops
        self.canvas.config(scrollregion=(0, 0, width, max(tops[-1], 1)))
    def schedule_relayout(self):
        if self._relayout_job is None and not self._closed:
            self._relayout_job = self.after_idle(self._do_relayout)
    def _do_relayout(self):
        self._relayout_job = None
        if not self._closed:
            self.relayout()
    def schedule_redraw(self):
        if self._redraw_job is None and not self._closed:
            self._redraw_job = self.after_idle(self._do_redraw)
    def _do_redraw(self):
        self._redraw_job = None
        if not self._closed:
            self.redraw()
    def redraw(self):
        c = self.canvas
        c.delete("all")
        self._layout()
        if not self.items:
            width = max(c.winfo_width(), 200)
            c.create_text(width // 2, 90, text=self.t("empty"), fill="#777777", justify="center",
                          width=max(width - 80, 120), font=("Segoe UI", 11))
            return
        top, height = c.canvasy(0), c.winfo_height()
        first = min(max(0, bisect_right(self.row_top, top) - 1), self.rows - 1)
        last = min(self.rows, bisect_left(self.row_top, top + height))
        visible = []
        for row in range(first, last):
            y = self.row_top[row]
            for col in range(self.cols):
                i = row * self.cols + col
                if i >= len(self.items):
                    break
                path = self.items[i]
                self._draw(path, self.offset + col * self.cell_w, y, self.row_top[row + 1] - y)
                visible.append(path)
        span = max(1, last - first)
        limit = self._cache_limit()
        room = max(0, min(PREFETCH_MAX, limit - len(visible) - 10))
        extra = (self._row_paths(range(last, min(self.rows, last + 4 * span + 4)))      # előre: 4 képernyőnyi
                 + self._row_paths(range(first - 1, max(0, first - span) - 1, -1)))[:room]   # majd egy vissza
        self._request(visible + extra)
        self._trim(set(visible) | set(extra), limit)
    def _draw(self, path, x, y, h):
        c, s = self.canvas, self.size
        selected = path in self.selected
        if selected:
            c.create_rectangle(x, y, x + self.cell_w, y + h, fill="#dcebfb", outline="")
        thumb = self.cache.get(path)
        # a kép + a fájlnév egy tömb, amelyet a sor függőlegesen középre igazít:
        # így a fölötte és alatta maradó hely egyforma, és a név közvetlenül a kép alatt áll
        th = thumb.h if thumb is not None and thumb.photo is not None else self.thumb_h(path)
        th = max(1, min(th, h - 2 * self.pad - self.name_h))
        block_top = y + self.pad + max(0, (h - 2 * self.pad - th - self.name_h) // 2)
        cx, cy = x + self.cell_w // 2, block_top + th // 2
        if thumb is None:                                   # még töltődik
            c.create_rectangle(cx - s // 2, cy - th // 2, cx + s // 2, cy + th // 2,
                               fill="#eeeeee", outline="")
        elif thumb.photo is None:                           # nem olvasható kép
            c.create_text(cx, cy, text="?", fill="#999999", font=("Segoe UI", max(12, min(s, th) // 4)))
        else:
            self.cache.move_to_end(path)
            try:
                c.create_image(cx, cy, image=thumb.fade(self) if selected else thumb.photo)
            except tk.TclError:
                pass
        if selected:                                        # a keret a kép fölött, hézag nélkül is látszik
            c.create_rectangle(x + 1, y + 1, x + self.cell_w - 1, y + h - 1, outline="#0067c0", width=2)
        if self.name_h:
            name = os.path.basename(path)
            limit = max(8, s // 6)
            if len(name) > limit:
                name = name[:limit - 4] + "…" + name[-3:]
            c.create_text(cx, block_top + th + self.name_h // 2 + 1, text=name, fill="#222222",
                          font=("Segoe UI", 8))
    def _row_paths(self, rows):
        out = []
        for row in rows:
            out.extend(self.items[row * self.cols:(row + 1) * self.cols])
        return out
    def _cache_limit(self):
        return max(40, CACHE_BYTES // (self.box[0] * self.box[1] * 7 + 1))
    def _trim(self, keep, limit):
        for path in list(self.cache):
            if len(self.cache) <= limit:
                break
            if path not in keep:
                del self.cache[path]
    # ───────────── kicsinyítés háttérszálon ─────────────
    def _request(self, visible):
        with self._lock:
            self._wanted = [p for p in visible if p not in self.cache and p not in self._inflight]
            if self._wanted:
                self._wake.set()
    @staticmethod
    def crop_square(rgb, w, h, s):
        """A (w × h) RGB képből a KÖZÉPSŐ (s × s) négyzet (a páratlan maradék egyformán oszlik el)."""
        s = max(1, min(s, w, h))
        x0, y0, stride = (w - s) // 2, (h - s) // 2, w * 3
        if w == s:
            return rgb[y0 * stride:(y0 + s) * stride], s, s
        rows = (rgb[(y0 + r) * stride + x0 * 3:(y0 + r) * stride + (x0 + s) * 3] for r in range(s))
        return b"".join(rows), s, s
    def _make_square(self, path, side, state):
        """Négyzet nézet: a kép rövidebb oldala = side, a hosszabb oldalból a közepét hagyja meg.
        Így a négyzetbe a kép közepének a lehető legnagyobb része kerül.
        Visszaad: (sz, m, új_sz, új_m, RGB)."""
        api = self.api
        ow, oh = api.gdi().size(path)
        if ow < 1 or oh < 1:
            raise ValueError("üres kép")
        k = side / min(ow, oh)                      # a rövidebb oldal pontosan "side" lesz
        tw, th = max(side, round(ow * k)), max(side, round(oh * k))
        if api.WINDOWS and state.get("wic") is not False \
                and os.path.splitext(path)[1].lower() in api.JPEG_EXT:
            try:
                if state.get("wic") is None:
                    state["wic"] = api.Wic()
                _, _, rgb = state["wic"].scaled(path, tw, th)
                rgb, w, h = self.crop_square(rgb, tw, th, side)
                return ow, oh, w, h, rgb
            except Exception:
                if state.get("wic") is None:
                    state["wic"] = False
        _, _, w, h, rgb = api.gdi().scaled(path, tw, th, keep_aspect=True)
        rgb, w, h = self.crop_square(rgb, w, h, side)
        return ow, oh, w, h, rgb
    def _make_thumb(self, path, box, state, square=False):
        """JPG-nél a Windows WIC kodekje (kicsinyítve dekódol: sokszor gyorsabb), egyébként GDI+.
        Bármilyen hibánál a szokásos GDI+ út marad. Visszaad: (sz, m, új_sz, új_m, RGB)."""
        api, (bw, bh) = self.api, box
        if square:
            return self._make_square(path, bw, state)
        if api.WINDOWS and state.get("wic") is not False \
                and os.path.splitext(path)[1].lower() in api.JPEG_EXT:
            try:
                if state.get("wic") is None:
                    state["wic"] = api.Wic()
                ow, oh = api.gdi().size(path)
                k = min(1.0, bw / ow, bh / oh)
                tw, th = max(1, round(ow * k)), max(1, round(oh * k))
                ow, oh, rgb = state["wic"].scaled(path, tw, th)
                return ow, oh, tw, th, rgb
            except Exception:
                if state.get("wic") is None:
                    state["wic"] = False           # a WIC nem indul: ezen a szálon marad a GDI+
        return api.gdi().scaled(path, bw, bh, keep_aspect=True)
    def _worker(self):
        state = {}                                  # szálonként saját WIC
        while True:
            self._wake.wait()
            if self._closed:
                return
            with self._lock:
                if not self._wanted:
                    self._wake.clear()
                    continue
                path = self._wanted.pop(0)
                self._inflight.add(path)
                box, square, exif = self.box, self.square, self.exif
            try:
                o = exif_orientation(path)
                turn = o if exif else 1
                # 90°-os forgatásnál felcserélt dobozba kicsinyítünk, hogy forgatás után beleférjen
                result = self._make_thumb(path, box[::-1] if turn >= 5 else box, state, square)
                ow, oh, w, h, rgb = result
                if turn > 1:
                    rgb, w, h = orient_rgb(rgb, w, h, turn)
                result = ow, oh, w, h, rgb, o
            except Exception:                       # sérült vagy nem olvasható kép: "?" jelzés lesz
                result = None
            self._results.put((path, (box, square, exif), result))
    # a képek méretének előzetes beolvasása a "Szoros sorok" módhoz (csak a fejlécet olvassa)
    def start_dim_scan(self):
        if self._dim_alive or not self._need_dims() or self._closed or not self.items:
            return
        row = max(0, bisect_right(self.row_top, self.canvas.canvasy(0)) - 1)
        start = min(row * self.cols, len(self.items))
        todo = [p for p in self.items[start:] + self.items[:start] if p not in self.dims]   # a látható résztől
        if not todo:
            return
        self._dim_alive = True
        def work():
            batch = []
            try:
                gdi = self.api.gdi()
                for path in todo:
                    if self._closed or not self._need_dims():
                        break
                    try:
                        batch.append((path, tuple(gdi.size(path)), exif_orientation(path)))
                    except Exception:
                        batch.append((path, (0, 0), 1))
                    if len(batch) >= 60:
                        self._events.put(("dims", batch))
                        batch = []
            finally:
                if batch:
                    self._events.put(("dims", batch))
                self._events.put(("dims_end", None))
        threading.Thread(target=work, daemon=True).start()
    def _poll(self):
        if self._closed:
            return
        changed = dims_changed = False
        deadline = time.perf_counter() + 0.025      # egy menetben legfeljebb ennyit dolgozik
        try:
            while time.perf_counter() < deadline:
                path, box, result = self._results.get_nowait()
                with self._lock:
                    self._inflight.discard(path)
                changed = True
                if box != (self.box, self.square, self.exif):  # közben megváltozott a méret: az eredmény elavult
                    continue
                thumb = Thumb()
                if result:
                    ow, oh, w, h, rgb, o = result
                    self.orient[path] = o
                    if path not in self.dims:
                        self.dims[path] = (ow, oh)
                        dims_changed = dims_changed or (self.tight and not self.square)
                    try:
                        thumb = Thumb(tk.PhotoImage(master=self, data=b"P6 %d %d 255\n" % (w, h) + rgb,
                                                    format="PPM"), rgb, w, h)
                    except tk.TclError:
                        pass
                self.cache[path] = thumb
        except queue.Empty:
            pass
        try:
            while True:
                dims_changed = self._event(*self._events.get_nowait()) or dims_changed
        except queue.Empty:
            pass
        if dims_changed:
            self.dims_version += 1
            self.schedule_relayout()
        elif changed:
            self.schedule_redraw()
        self.after(10 if not self._results.empty() else 40, self._poll)
    def _event(self, kind, data):
        """A háttérszálak üzenetei. Igaz, ha új méretadat érkezett (a sorok magassága változhat)."""
        if kind == "dims":
            new = False
            for path, d, o in data:
                self.orient[path] = o
                if path not in self.dims:
                    self.dims[path] = d
                    new = True
            return new and self.tight and not self.square
        if kind == "dims_end":
            self._dim_alive = False
            self.start_dim_scan()                   # közben hozzáadott képek vagy újra bekapcsolt mód
            if self._sort_pending and not self._dim_alive:
                self.sort_items()
                self.canvas.yview_moveto(0)
                return True                         # új sorrend: újrarajzolás
            return False
        self._import_done(kind, data)
        return False
    # ───────────── méret, görgetés ─────────────
    def on_scale(self, value):
        level = max(0, min(len(LEVELS) - 1, int(round(float(value)))))
        self.size_label.config(text=self.size_text(level))
        if float(value) != level:                # a csúszka csak a fokozatokon áll meg
            self.scale.set(level)
        if level != self.level:
            self.level = level
            self.relayout()
            self.schedule_save()
    def relayout(self):
        """Új méret, mód vagy sormagasság: ugyanaz a kép marad fent, ugyanott."""
        y = self.canvas.canvasy(0)
        row = max(0, bisect_right(self.row_top, y) - 1)
        inside, first = y - self.row_top[row], row * self.cols
        self._layout()
        if self.rows:
            row = min(first // self.cols, self.rows - 1)
            height = self.row_top[row + 1] - self.row_top[row]
            self.canvas.yview_moveto((self.row_top[row] + min(inside, height - 1)) / self.row_top[-1])
        self.redraw()
    def on_gap(self, value):
        pad = max(0, min(PAD_MAX, int(round(float(value)))))
        self.gap_label.config(text=f"{2 * pad} px")
        if float(value) != pad:                  # a csúszka csak egész értékeken áll meg
            self.gap_scale.set(pad)
        if pad != self.pad:
            self.pad = pad
            self.relayout()
            self.schedule_save()
    def options_changed(self):
        """Olyan kapcsoló, amely csak mentést igényel (pl. almappák)."""
        self.save_settings()
        self.canvas.focus_set()
    def update_view_controls(self):
        """Négyzet nézetben a "Szoros sorok" és az "Álló képek kisebben" nem értelmezhető."""
        state = "disabled" if self.square else "normal"
        self.cb_tight.config(state=state)
        self.cb_small.config(state=state)
    def toggle_exif(self):
        """A rádiógomb magától nem kapcsolható ki, ezért minden kattintás átváltja."""
        self.exif = not self.exif
        self.v_exif.set(self.exif)
        self.relayout()
        self.save_settings()
        self.canvas.focus_set()
    def options_toggled(self):
        self.tight, self.small = self.v_tight.get(), self.v_small.get()
        self.square = self.v_square.get()
        self.update_view_controls()
        self.relayout()
        self.start_dim_scan()
        self.save_settings()
        self.canvas.focus_set()
    def _scroll_cmd(self, *args):
        self.canvas.yview(*args)
        self.schedule_redraw()
    def on_wheel(self, event):
        up = getattr(event, "num", 0) == 4 or getattr(event, "delta", 0) > 0
        if event.state & 0x4:                   # Ctrl + görgő: képméret
            level = max(0, min(len(LEVELS) - 1, self.level + (1 if up else -1)))
            self.scale.set(level)
            self.on_scale(level)
        else:
            self.canvas.yview_scroll(-3 if up else 3, "units")
            self.schedule_redraw()
        return "break"
    def scroll_pages(self, step):
        self.canvas.yview_scroll(step, "pages")
        self.schedule_redraw()
    def scroll_to(self, fraction):
        self.canvas.yview_moveto(fraction)
        self.schedule_redraw()
    # ───────────── kijelölés ─────────────
    def index_at(self, event):
        x = self.canvas.canvasx(event.x) - self.offset
        y = self.canvas.canvasy(event.y)
        if x < 0 or y < 0 or not self.items:
            return None
        col, row = int(x // self.cell_w), bisect_right(self.row_top, y) - 1
        if col >= self.cols or row >= self.rows:
            return None
        i = row * self.cols + col
        return i if i < len(self.items) else None
    def on_click(self, event):
        """Kattintás: a kép kijelölése / visszavonása (elhalványodik). Shift + kattintás: tartomány."""
        self.canvas.focus_set()
        i = self.index_at(event)
        if i is None:
            return
        path = self.items[i]
        if event.state & 0x1 and self.anchor is not None and self.anchor < len(self.items):
            lo, hi = sorted((self.anchor, i))
            self.selected |= set(self.items[lo:hi + 1])
        else:
            self.selected ^= {path}
            self.anchor = i
        self.update_counts()
        self.schedule_redraw()
    def on_double(self, event):
        i = self.index_at(event)
        if i is not None:
            try:
                self.api.open_path(self.items[i])
            except OSError as e:
                messagebox.showerror(self.api.tr("error"), str(e), parent=self)
    def select_all(self):
        self.selected = set(self.items)
        self.update_counts()
        self.schedule_redraw()
    def select_none(self):
        self.selected.clear()
        self.update_counts()
        self.schedule_redraw()
    def selected_paths(self):
        return [p for p in self.items if p in self.selected]
    # ───────────── betöltés ─────────────
    def add_paths(self, paths):
        new = 0
        webp = [p for p in paths if os.path.splitext(p)[1].lower() == ".webp"]
        if webp and not self.api.webp_ready(webp[0]):       # WebP-kodek nélkül kihagyjuk, és szólunk
            skip = set(webp)
            paths = [p for p in paths if p not in skip]
            self.after(100, lambda n=len(webp): self.api.offer_webp_codec(self, n))
        for path in paths:
            path = os.path.abspath(path)
            key = os.path.normcase(path)
            if key not in self.known:
                self.known.add(key)
                self.items.append(path)
                new += 1
        self.items_version += 1
        self.sort_items()
        self.update_counts()
        self.schedule_redraw()
        self.start_dim_scan()
        return new
    def import_folder(self):
        """Bármilyen mappa; csak a képek kerülnek be, más fájl nem."""
        if self.busy:
            return
        folder = filedialog.askdirectory(parent=self, initialdir=self.last_folder or None, mustexist=True)
        if not folder:
            return
        self.last_folder = folder
        self.save_settings()
        self.busy = True
        self.config(cursor="watch")
        self.set_status("loading")
        recursive, images = self.v_rec.get(), self.api.IMAGE_EXT
        def work():
            try:
                files = self.api.collect([folder], recursive, threading.Event())
                paths = [p for p, _ in files if os.path.splitext(p)[1].lower() in images]
                self._events.put(("ok", paths))
            except Exception as e:
                self._events.put(("error", str(e)))
        threading.Thread(target=work, daemon=True).start()
    def _import_done(self, kind, data):
        self.busy = False
        self.config(cursor="")
        if kind == "error":
            self.set_status("ready")
            messagebox.showerror(self.api.tr("error"), data, parent=self)
            return
        n = self.add_paths(data)
        self.set_status("loaded" if n else "no_pics", n=n)
    def import_marked(self):
        """A főablakban talált duplák átvétele (jelöléstől függetlenül)."""
        if self.busy:
            return
        images = self.api.IMAGE_EXT
        # minden talált dupla átvétele, függetlenül attól, hogy meg van-e jelölve
        found = {p for _, group in self.app.results for p, _ in group}
        paths = [p for p in sorted(found)
                 if os.path.splitext(p)[1].lower() in images and os.path.isfile(p)]
        if not paths:
            messagebox.showinfo(self.t("import_marked"), self.t("no_marked"), parent=self)
            return
        n = self.add_paths(paths)
        self.set_status("loaded" if n else "no_pics", n=n)
    def clear(self):
        """Csak a Válogató listáját üríti, a gépről semmi nem törlődik."""
        if self.busy:
            return
        self.items, self.selected, self.anchor = [], set(), None
        self._sort_pending = False
        self.known.clear()
        self.dims.clear()
        self.orient.clear()
        self.items_version += 1
        self.cache.clear()
        with self._lock:
            self._wanted = []
        self.canvas.yview_moveto(0)
        self.set_status("cleared")
        self.update_counts()
        self.schedule_redraw()
    # ───────────── másolás, kivágás, törlés ─────────────
    def remove_items(self, gone):
        self.items = [p for p in self.items if p not in gone]
        self.known -= {os.path.normcase(p) for p in gone}
        self.selected -= gone
        for p in gone:
            self.cache.pop(p, None)
        self.anchor = None
        self.items_version += 1
        self.update_counts()
        self.schedule_redraw()
        # a főablak listájából is kikerülnek, ha ott szerepeltek
        if gone & set(self.app.paths.values()) and not self.app.busy:
            self.app.forget(gone)
    def _nothing_selected(self):
        messagebox.showinfo(self.t("none_sel_title"), self.t("none_sel"), parent=self)
    def transfer(self, move):
        """Másolás / Kivágás: a kijelölt képek a választott mappába kerülnek (másolat / áthelyezés)."""
        if self.busy:
            return
        paths = self.selected_paths()
        if not paths:
            self._nothing_selected()
            return
        folder = filedialog.askdirectory(parent=self, title=self.t("dest_cut" if move else "dest_copy"),
                                         initialdir=self.last_dest or None, mustexist=True)
        if not folder:
            return
        self.last_dest = folder
        self.save_settings()
        self.busy = True
        self.config(cursor="watch")
        self.update_idletasks()
        done, gone, failed = 0, set(), []
        here = os.path.normcase(os.path.abspath(folder))
        try:
            for path in paths:
                try:
                    if move and os.path.normcase(os.path.dirname(path)) == here:
                        continue                       # már ebben a mappában van
                    target = unique_target(folder, path)
                    (shutil.move if move else shutil.copy2)(path, target)
                    done += 1
                    if move:
                        gone.add(path)
                except OSError as e:
                    failed.append(f"{path}: {e}")
        finally:
            self.busy = False
            self.config(cursor="")
        if gone:
            self.remove_items(gone)
        self.set_status("moved" if move else "copied", n=done, folder=folder)
        if failed:
            messagebox.showerror(self.api.tr("error"), "\n".join(failed[:15]), parent=self)
    def delete(self, permanent=False):
        """Del: Lomtár; Shift + Del: végleges. A "Ne kérdezzen" csak a Lomtárnál hagyja ki a kérdést,
        a végleges törlésnél a figyelmeztetés mindig megjelenik."""
        if self.busy:
            return
        paths = self.selected_paths()
        if not paths:
            self._nothing_selected()
            return
        if not permanent and not self.api.WINDOWS:
            messagebox.showinfo(self.api.tr("unavailable"), self.api.tr("bin_windows"), parent=self)
            return
        if permanent or not self.v_noask.get():
            text = self.api.tr("ask_permanent" if permanent else "ask_bin_all", n=len(paths))
            text += "\n\n" + "\n".join(os.path.basename(p) for p in paths[:10])
            if len(paths) > 10:
                text += "\n" + self.api.tr("more", n=len(paths) - 10)
            self.busy = True                  # a lenyomva tartott Del ne nyisson több ablakot
            try:
                confirmed = self.app.dialog(self.api.tr("confirm"), text, confirm=True, parent=self,
                                            default_ok=not permanent,
                                            warning=self.t("perm_warning") if permanent else None)
            finally:
                self.busy = False
                self.focus_force()
                self.canvas.focus_set()
            if not confirmed:
                return
        gone, failed = set(), []
        self.config(cursor="watch")
        self.update_idletasks()
        for path in paths:
            try:
                (os.remove if permanent else self.api.to_recycle_bin)(path)
                gone.add(path)
            except OSError as e:
                failed.append(f"{path}: {e}")
        self.config(cursor="")
        self.remove_items(gone)
        self.set_status("removed" if permanent else "binned", n=len(gone))
        if failed:
            messagebox.showerror(self.api.tr("error"), "\n".join(failed[:15]), parent=self)
    # ───────────── bezárás ─────────────
    def close(self):
        if self._save_job is not None:
            self.after_cancel(self._save_job)
            self._save_job = None
        self.save_settings()                  # a beállítások megmaradnak a következő indításig
        self._closed = True
        self._wake.set()                      # a kicsinyítő szál kilép
        if self.app.sorter is self:
            self.app.sorter = None
        self.destroy()
