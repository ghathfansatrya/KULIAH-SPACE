"""Kuliah Space - aplikasi desktop (Tkinter) pencari kelas kosong.
Antarmuka: sidebar navigasi, kartu statistik, tabel data, grid ruang, dan jadwal mingguan."""
import datetime
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter import font as tkfont

# Muat models.py yang berada tepat di samping main.py.
# Ini mencegah Python mengambil modul "models" lain dari folder/proyek berbeda.
import importlib.util
import sys
from pathlib import Path

_MODEL_PATH = Path(__file__).resolve().with_name("models.py")
if not _MODEL_PATH.is_file():
    raise FileNotFoundError(
        f"File models.py tidak ditemukan di {_MODEL_PATH.parent}. "
        "Ekstrak seluruh folder KULIAH_SPACE, jangan hanya menyalin main.py."
    )
_SPEC = importlib.util.spec_from_file_location("_kuliah_space_models", _MODEL_PATH)
if _SPEC is None or _SPEC.loader is None:
    raise ImportError(f"Tidak dapat memuat modul model dari {_MODEL_PATH}")
_models = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _models
_SPEC.loader.exec_module(_models)

SistemKelas = _models.SistemKelas
HARI = _models.HARI
MATKUL = _models.MATKUL
KELAS = _models.KELAS
RUANG = _models.RUANG
JAM_BUKA = _models.JAM_BUKA
JAM_TUTUP = _models.JAM_TUTUP
SKS_MENIT = _models.SKS_MENIT
jam_str = _models.jam_str
jam_ke_menit = _models.jam_ke_menit

# ---------------------------------------------------------------------------
# Tema: graphite netral, satu aksen biru kobalt. Merah, hijau, dan kuning
# hanya dipakai untuk makna status (terpakai, kosong, dibooking).
# ---------------------------------------------------------------------------
FONT = "Segoe UI"
FONT_SEMI = "Segoe UI Semibold"   # dipakai bila terpasang (Windows); jika tidak, Segoe UI tebal
MONO = "Consolas"
_semi_ok = [False]

C = {"bg": "#141415", "card": "#19191b", "raised": "#232325", "ln": "#2a2a2c", "ln2": "#2f2f32",
     "tx": "#ededed", "tx2": "#a1a1a6", "mt": "#85858b",
     "ac": "#2f6fe4", "act": "#7fb0ff", "ac2": "#1a2336",
     "ok": "#4cc38a", "okb": "#1b2a23", "bad": "#ee5d62", "badb": "#2c1c1e",
     "wn": "#d9a441", "wnb": "#2b2417"}
SB = {"bg": "#0f0f10", "hover": "#19191b", "aktif": "#232325", "ln": "#232325",
      "tx": "#a1a1a6", "tx1": "#ededed", "mt": "#85858b"}
# gaya tombol: (latar, teks, latar saat hover, garis tepi)
GAYA = {"utama": ("#2f6fe4", "#ffffff", "#3b7bf0", "#2f6fe4"),
        "lembut": ("#232325", "#ededed", "#2c2c2f", "#2f2f32"),
        "aksen": ("#232325", "#7fb0ff", "#2c2c2f", "#2f2f32"),
        "bahaya": ("#232325", "#ff7b80", "#2c2c2f", "#2f2f32"),
        "mati": ("#1c1c1e", "#85858b", "#1c1c1e", "#232325"),
        "sidebar": ("#19191b", "#a1a1a6", "#232325", "#262628"),
        "tab": ("#19191b", "#a1a1a6", "#232325", "#2a2a2c"),
        "tab_aktif": ("#232325", "#ededed", "#232325", "#2f6fe4")}
BADGE = {"ok": (C["okb"], C["ok"]), "bad": (C["badb"], C["bad"]), "wn": (C["wnb"], C["wn"]),
         "ac": (C["ac2"], C["act"])}
STATUS_JENIS = {"Kosong": "ok", "Terpakai": "bad", "Dibooking": "wn"}
# Satu warna lembut per mata kuliah (latar, teks) agar jadwal mudah dibaca.
WARNA_MK = [("#1b2638", "#8ab4f8"), ("#17292b", "#6fd0c0"), ("#2a2418", "#e0b36a"),
            ("#2c1c21", "#e58a9a"), ("#1c2a1e", "#8fd18a"), ("#241f33", "#b5a4e8")]
HARI7 = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
_font_ref = {}


def ft(ukuran=10, tebal=False):
    """Spesifikasi font: regular, atau semibold bila tersedia."""
    if not tebal:
        return (FONT, ukuran)
    return (FONT_SEMI, ukuran) if _semi_ok[0] else (FONT, ukuran, "bold")


def font_obj(ukuran=10, tebal=False, coret=False):
    kunci = (ukuran, tebal, coret)
    if kunci not in _font_ref:
        if tebal and _semi_ok[0]:
            _font_ref[kunci] = tkfont.Font(family=FONT_SEMI, size=ukuran, overstrike=coret)
        else:
            _font_ref[kunci] = tkfont.Font(family=FONT, size=ukuran, overstrike=coret,
                                           weight="bold" if tebal else "normal")
    return _font_ref[kunci]


def font_judul(coret=False, ukuran=10):
    """Font judul; coret=True untuk kelas batal."""
    return font_obj(ukuran, True, coret)


def bulat(canvas, x1, y1, x2, y2, r, **kw):
    """Menggambar persegi panjang dengan sudut membulat."""
    r = max(1, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    t = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
         x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(t, smooth=True, **kw)


def gambar_ikon(c, nama, x, y, warna):
    """Ikon garis 16x16 (satu set, satu ketebalan) yang digambar langsung di Canvas."""
    k = dict(fill=warna, width=1.5, capstyle="round", joinstyle="round")
    o = dict(outline=warna, width=1.5)
    if nama == "cari":
        c.create_oval(x + 2, y + 2, x + 11, y + 11, **o)
        c.create_line(x + 10, y + 10, x + 14, y + 14, **k)
    elif nama == "jadwal":
        c.create_rectangle(x + 2, y + 3, x + 14, y + 14, **o)
        c.create_line(x + 2, y + 7, x + 14, y + 7, **k)
        c.create_line(x + 5, y + 1, x + 5, y + 4, **k)
        c.create_line(x + 11, y + 1, x + 11, y + 4, **k)
    elif nama == "booking":
        c.create_rectangle(x + 3, y + 3, x + 13, y + 14, **o)
        c.create_rectangle(x + 6, y + 1, x + 10, y + 4, **o)
        c.create_line(x + 6, y + 8, x + 10, y + 8, **k)
        c.create_line(x + 6, y + 11, x + 10, y + 11, **k)
    elif nama == "notif":
        c.create_arc(x + 4, y + 2, x + 12, y + 10, start=0, extent=180, style="arc", **o)
        c.create_line(x + 4, y + 6, x + 4, y + 12, **k)
        c.create_line(x + 12, y + 6, x + 12, y + 12, **k)
        c.create_line(x + 2, y + 12, x + 14, y + 12, **k)
        c.create_arc(x + 6, y + 11, x + 10, y + 15, start=180, extent=180, style="arc", **o)
    elif nama == "kelas":
        c.create_rectangle(x + 2, y + 2, x + 14, y + 10, **o)
        c.create_line(x + 8, y + 10, x + 8, y + 14, **k)
        c.create_line(x + 5, y + 14, x + 11, y + 14, **k)
    elif nama == "ruang":
        c.create_rectangle(x + 3, y + 2, x + 13, y + 14, **o)
        c.create_oval(x + 9, y + 7, x + 11, y + 9, **o)
    elif nama == "matkul":
        c.create_rectangle(x + 3, y + 2, x + 13, y + 14, **o)
        c.create_line(x + 6, y + 2, x + 6, y + 14, **k)
        c.create_line(x + 8, y + 6, x + 11, y + 6, **k)
    elif nama == "cek":
        c.create_line(x + 3, y + 8, x + 6.5, y + 11.5, x + 13, y + 4.5, **k)
    elif nama == "kelola":
        for dx, dy in ((2, 2), (9, 2), (2, 9), (9, 9)):
            c.create_rectangle(x + dx, y + dy, x + dx + 5, y + dy + 5, **o)
    elif nama == "riwayat":
        c.create_oval(x + 2, y + 2, x + 14, y + 14, **o)
        c.create_line(x + 8, y + 5, x + 8, y + 8, x + 10.5, y + 10, **k)
    elif nama == "keluar":
        c.create_line(x + 6, y + 2, x + 3, y + 2, x + 3, y + 14, x + 6, y + 14, **k)
        c.create_line(x + 7, y + 8, x + 14, y + 8, **k)
        c.create_line(x + 11, y + 5, x + 14, y + 8, x + 11, y + 11, **k)


class Tombol(tk.Canvas):
    """Tombol: sudut membulat, hover berupa perubahan warna, melebar bila di-pack fill=x."""

    def __init__(self, induk, teks, perintah=None, gaya="utama", tinggi=36, ikon=None):
        self._f = font_obj(10, True)
        self.ikon = ikon
        lebar = self._f.measure(teks) + 32 + (24 if ikon else 0)
        super().__init__(induk, width=lebar, height=tinggi, bg=induk.cget("bg"), highlightthickness=0,
                         cursor="hand2" if perintah else "arrow")
        self.teks, self.perintah = teks, perintah
        self.normal, self.fg, self.hover, self.tepi = GAYA[gaya]
        self.skrg = self.normal
        self.bind("<Configure>", lambda e: self._gambar())
        if perintah:
            self.bind("<Enter>", lambda e: self._warna(self.hover))
            self.bind("<Leave>", lambda e: self._warna(self.normal))
            self.bind("<Button-1>", lambda e: self.perintah())

    def ubah_gaya(self, gaya):
        self.normal, self.fg, self.hover, self.tepi = GAYA[gaya]
        self._warna(self.normal)

    def _warna(self, w):
        self.skrg = w
        self._gambar()

    def _gambar(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 1:
            w, h = int(self["width"]), int(self["height"])
        bulat(self, 1, 1, w - 1, h - 1, 8, fill=self.skrg, outline=self.tepi)
        if self.ikon:
            total = 16 + 8 + self._f.measure(self.teks)
            x0 = (w - total) / 2
            gambar_ikon(self, self.ikon, x0, (h - 16) / 2, self.fg)
            self.create_text(x0 + 24, h / 2, text=self.teks, fill=self.fg, font=self._f, anchor="w")
        else:
            self.create_text(w / 2, h / 2, text=self.teks, fill=self.fg, font=self._f)


class NavItem(tk.Canvas):
    """Baris navigasi sidebar: ikon garis + label, tinggi 36, aktif = permukaan lebih terang."""

    def __init__(self, induk, ikon, teks, perintah):
        super().__init__(induk, height=36, bg=SB["bg"], highlightthickness=0, cursor="hand2")
        self.ikon, self.teks, self.perintah = ikon, teks, perintah
        self.aktif = self.sorot = False
        self.bind("<Configure>", lambda e: self._gambar())
        self.bind("<Enter>", lambda e: self._set(sorot=True))
        self.bind("<Leave>", lambda e: self._set(sorot=False))
        self.bind("<Button-1>", lambda e: self.perintah())

    def _set(self, aktif=None, sorot=None):
        if aktif is not None:
            self.aktif = aktif
        if sorot is not None:
            self.sorot = sorot
        self._gambar()

    def set_aktif(self, nilai):
        self._set(aktif=nilai)

    def _gambar(self):
        self.delete("all")
        w, h = self.winfo_width(), 36
        if w <= 1:
            return
        if self.aktif:
            bulat(self, 0, 0, w - 1, h - 1, 8, fill=SB["aktif"], outline="#2a2a2c")
        elif self.sorot:
            bulat(self, 0, 0, w - 1, h - 1, 8, fill=SB["hover"], outline=SB["hover"])
        warna = SB["tx1"] if self.aktif else SB["tx"]
        gambar_ikon(self, self.ikon, 12, 10, C["act"] if self.aktif else warna)
        self.create_text(40, h / 2, text=self.teks, anchor="w", fill=warna, font=ft(10))


class Pil(tk.Canvas):
    """Status berupa titik berwarna + teks (tanda khas Kuliah Space)."""

    def __init__(self, induk, teks, jenis):
        f = font_obj(9)
        fg = BADGE[jenis][1]
        w, h = f.measure(teks) + 20, 24
        super().__init__(induk, width=w, height=h, bg=induk.cget("bg"), highlightthickness=0)
        self.create_oval(1, 9, 7, 15, fill=fg, outline=fg)
        self.create_text(14, h / 2, text=teks, fill=C["tx2"], font=f, anchor="w")


def titik(induk, warna, bg=None):
    """Titik status kecil 8x8."""
    d = tk.Canvas(induk, width=8, height=8, bg=bg or induk.cget("bg"), highlightthickness=0)
    d.create_oval(0, 0, 7, 7, fill=warna, outline=warna)
    return d


def teks_responsif(label, kurang=0, minimum=120):
    """Membuat teks label membungkus mengikuti lebar label itu sendiri."""
    def sesuaikan(e):
        w = max(minimum, e.width - kurang)
        if int(float(label.cget("wraplength") or 0)) != w:
            label.config(wraplength=w)
    label.bind("<Configure>", sesuaikan)


def kartu(induk, padx=0, pady=0):
    return tk.Frame(induk, bg=C["card"], highlightbackground=C["ln"], highlightthickness=1,
                    padx=padx, pady=pady)


def label_kecil(induk, teks, bg=None):
    return tk.Label(induk, text=teks, bg=bg or C["card"], fg=C["tx2"], font=ft(9), anchor="w")


def jarak(c, n, sisi=12):
    return (0, sisi if c < n - 1 else 0)


def baris_kolom(induk, n, pady=(16, 0)):
    """Baris kartu berkolom sama lebar; n bisa jumlah kolom atau daftar bobot lebar."""
    bobot = list(n) if isinstance(n, (list, tuple)) else [1] * n
    f = tk.Frame(induk, bg=C["bg"])
    f.pack(fill="x", pady=pady)
    for i, b in enumerate(bobot):
        f.columnconfigure(i, weight=b, uniform="kol" if len(set(bobot)) == 1 else "")
    return f


def grid_responsif(induk, daftar_widget, min_lebar=200, maks=6, gap=12):
    """Menyusun widget dalam grid; jumlah kolom mengikuti lebar jendela."""
    status = {"n": 0}

    def susun(_e=None):
        lebar = induk.winfo_width()
        n = max(1, min(maks, lebar // min_lebar)) if lebar > 1 else min(3, maks)
        if n == status["n"]:
            return
        status["n"] = n
        for c in range(maks):
            induk.columnconfigure(c, weight=1 if c < n else 0, uniform="g" if c < n else "")
        for i, w in enumerate(daftar_widget):
            kol = i % n
            w.grid(row=i // n, column=kol, sticky="nsew",
                   padx=(0 if kol == 0 else gap // 2, 0 if kol == n - 1 else gap // 2),
                   pady=(0, gap))
    induk.bind("<Configure>", susun)
    susun()


def pasang_gaya(root):
    """Tema widget ttk: input datar berlatar permukaan, fokus berwarna aksen."""
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure("TCombobox", font=ft(10), padding=8, fieldbackground=C["raised"],
                background=C["raised"], foreground=C["tx"], arrowcolor=C["tx2"],
                bordercolor=C["ln2"], lightcolor=C["raised"], darkcolor=C["raised"],
                selectbackground=C["raised"], selectforeground=C["tx"])
    s.map("TCombobox", fieldbackground=[("readonly", C["raised"])],
          foreground=[("readonly", C["tx"])],
          selectbackground=[("readonly", C["raised"])], selectforeground=[("readonly", C["tx"])],
          bordercolor=[("focus", C["ac"])], lightcolor=[("focus", C["ac"])],
          darkcolor=[("focus", C["ac"])])
    s.configure("TEntry", font=ft(10), padding=8, fieldbackground=C["raised"],
                foreground=C["tx"], insertcolor=C["tx"], bordercolor=C["ln2"],
                lightcolor=C["raised"], darkcolor=C["raised"])
    s.map("TEntry", bordercolor=[("focus", C["ac"])], lightcolor=[("focus", C["ac"])],
          darkcolor=[("focus", C["ac"])])
    s.layout("Vertical.TScrollbar", [("Vertical.Scrollbar.trough", {
        "sticky": "ns", "children": [("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
    s.configure("Vertical.TScrollbar", background="#3a3a3d", troughcolor=C["bg"], bordercolor=C["bg"],
                lightcolor="#3a3a3d", darkcolor="#3a3a3d", borderwidth=0, width=10, relief="flat")
    s.map("Vertical.TScrollbar", background=[("active", "#4d4d51")])
    root.option_add("*TCombobox*Listbox.font", ft(10))
    root.option_add("*TCombobox*Listbox.background", C["raised"])
    root.option_add("*TCombobox*Listbox.foreground", C["tx"])
    root.option_add("*TCombobox*Listbox.selectBackground", C["ac"])
    root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")


class ScrollFrame(tk.Frame):
    """Area isi yang bisa di-scroll; lebar mengikuti jendela dan dibatasi 1440 px, rata tengah."""
    MAKS = 1440

    def __init__(self, induk):
        super().__init__(induk, bg=C["bg"])
        self.canvas = tk.Canvas(self, bg=C["bg"], highlightthickness=0)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.isi = tk.Frame(self.canvas, bg=C["bg"], padx=32, pady=24)
        self.win = self.canvas.create_window((0, 0), window=self.isi, anchor="n")
        self.isi.bind("<Configure>", lambda e: self._area())
        self.canvas.bind("<Configure>", self._lebar)
        self.canvas.bind("<Enter>", self._aktifkan_roda)
        self.canvas.bind("<Leave>", self._matikan_roda)

    def _area(self):
        self.canvas.configure(scrollregion=(0, 0, self.canvas.winfo_width(), self.isi.winfo_reqheight()))

    def _lebar(self, e):
        self.canvas.itemconfigure(self.win, width=min(e.width, self.MAKS))
        self.canvas.coords(self.win, e.width / 2, 0)
        self._area()

    def _aktifkan_roda(self, _):
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.bind_all(ev, self._roda)

    def _matikan_roda(self, _):
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.unbind_all(ev)

    def _roda(self, e):
        try:
            if self.isi.winfo_height() <= self.canvas.winfo_height():
                return
            if e.num == 4:
                arah = -1
            elif e.num == 5:
                arah = 1
            else:
                arah = -1 if e.delta > 0 else 1
            self.canvas.yview_scroll(arah, "units")
        except tk.TclError:
            pass


class Daftar(tk.Frame):
    """Tabel data: header kolom opsional, baris sejajar dengan pemisah hairline.

    Kolom: isi (melebar) | status | aksi. aksi boleh satu tuple (teks, perintah, gaya)
    atau daftar tuple untuk beberapa tombol dalam satu baris."""

    def __init__(self, induk, kepala=None, status_lebar=0, aksi_lebar=0):
        super().__init__(induk, bg=C["card"], highlightbackground=C["ln"], highlightthickness=1)
        self.n = 0
        self.kepala, self.status_lebar, self.aksi_lebar = kepala, status_lebar, aksi_lebar
        if kepala:
            h = tk.Frame(self, bg=C["raised"], padx=16, pady=8)
            h.pack(fill="x")
            self._kolom(h)
            for i, teks in enumerate(kepala):
                if teks:
                    tk.Label(h, text=teks, bg=C["raised"], fg=C["tx2"], font=ft(9, True),
                             anchor="w").grid(row=0, column=i, sticky="e" if i == 2 else "w",
                                              padx=(12, 0) if i else 0)

    def _kolom(self, f):
        f.columnconfigure(0, weight=1)
        f.columnconfigure(1, minsize=self.status_lebar)
        f.columnconfigure(2, minsize=self.aksi_lebar)

    def kosong(self, teks):
        tk.Label(self, text=teks, bg=C["card"], fg=C["mt"], font=ft(10), anchor="w",
                 justify="left", padx=16).pack(fill="x", pady=20)

    def item(self, judul, sub="", badge=None, aksi=None, coret=False):
        if self.n or self.kepala:
            tk.Frame(self, height=1, bg=C["ln"]).pack(fill="x")
        self.n += 1
        baris = tk.Frame(self, bg=C["card"], padx=16, pady=12)
        baris.pack(fill="x")
        self._kolom(baris)
        kiri = tk.Frame(baris, bg=C["card"])
        kiri.grid(row=0, column=0, sticky="ew")
        tk.Label(kiri, text=judul, font=font_judul(coret, 10), bg=C["card"], anchor="w",
                 fg=C["mt"] if coret else C["tx"]).pack(anchor="w")
        if sub:
            lbl = tk.Label(kiri, text=sub, bg=C["card"], fg=C["tx2"], font=ft(9), anchor="w",
                           justify="left")
            lbl.pack(fill="x", pady=(4, 0))
            teks_responsif(lbl, 4)
        if badge:
            Pil(baris, badge[0], badge[1]).grid(row=0, column=1, sticky="w", padx=(12, 0))
        if aksi:
            daftar_aksi = aksi if isinstance(aksi, list) else [aksi]
            kanan = tk.Frame(baris, bg=C["card"])
            kanan.grid(row=0, column=2, sticky="e")
            for i, (teks, perintah, gaya) in enumerate(daftar_aksi):
                Tombol(kanan, teks, perintah, gaya, tinggi=32).pack(side="left", padx=(8 if i else 0, 0))


def kartu_statistik(induk, judul, nilai, warna=None, ukuran=22, ket=""):
    """Kartu angka: label (dengan titik status bila ada warna), angka besar, keterangan."""
    k = kartu(induk, padx=20, pady=16)
    atas = tk.Frame(k, bg=C["card"])
    atas.pack(anchor="w")
    if warna:
        titik(atas, warna, C["card"]).pack(side="left", padx=(0, 8))
    tk.Label(atas, text=judul, bg=C["card"], fg=C["tx2"], font=ft(9)).pack(side="left")
    tk.Label(k, text=nilai, bg=C["card"], fg=C["tx"], font=ft(ukuran, True),
             anchor="w").pack(anchor="w", pady=(8, 0))
    if ket:
        tk.Label(k, text=ket, bg=C["card"], fg=C["mt"], font=ft(9)).pack(anchor="w", pady=(4, 0))
    return k


def jadwal_mingguan(induk, daftar_sesi, fn_teks):
    """Tabel jadwal Senin-Jumat; skala 5 menit agar durasi 1 SKS (50 menit) presisi."""
    k = kartu(induk, padx=16, pady=16)
    k.pack(fill="x")
    g = tk.Frame(k, bg=C["card"])
    g.pack(fill="x")
    g.columnconfigure(0, minsize=56)
    hari_ini = datetime.date.today().weekday()
    for i, nama in enumerate(HARI):
        g.columnconfigure(i + 1, weight=1, uniform="hari")
        tk.Label(g, text=nama, bg=C["card"], fg=C["act"] if i == hari_ini else C["tx2"],
                 font=ft(10, True), pady=8).grid(row=0, column=i + 1, sticky="ew", padx=2, pady=(0, 8))
    # Satu baris mewakili 5 menit. Dengan begitu 1 SKS = 50 menit
    # tepat 10 baris, tanpa pembulatan durasi kelas ke kelipatan 10 menit.
    unit = 5
    jumlah_baris = (JAM_TUTUP - JAM_BUKA) // unit
    for indeks in range(jumlah_baris):
        menit = JAM_BUKA + indeks * unit
        r = indeks + 1
        g.rowconfigure(r, minsize=10)
        label_waktu = jam_str(menit) if menit % 30 == 0 else ""
        tk.Label(g, text=label_waktu, bg=C["card"], fg=C["mt"], font=(MONO, 8), pady=0, bd=0,
                 anchor="ne").grid(row=r, column=0, sticky="ne", padx=(0, 8))
        warna_sel = "#161617" if (menit // 60) % 2 else C["bg"]
        for c in range(5):
            tk.Frame(g, bg=warna_sel).grid(row=r, column=c + 1, sticky="nsew", padx=2, pady=0)
    for s in daftar_sesi:
        bg, fg = (C["badb"], C["bad"]) if s.batal else WARNA_MK[MATKUL.index(s.matkul)]
        blok = tk.Frame(g, bg=bg)
        baris_mulai = max(0, (s.mulai - JAM_BUKA) // unit) + 1
        # Tinggi blok mengikuti selisih waktu sebenarnya dalam kelipatan 5 menit.
        rentang = max(1, (s.selesai - s.mulai + unit - 1) // unit)
        blok.grid(row=baris_mulai, column=s.hari + 1, rowspan=rentang,
                  sticky="nsew", padx=2, pady=1)
        tk.Frame(blok, width=3, bg=fg).pack(side="left", fill="y")
        dalam = tk.Frame(blok, bg=bg)
        dalam.pack(side="left", fill="both", expand=True, padx=8, pady=4)
        judul, sub = fn_teks(s)
        l1 = tk.Label(dalam, text=judul, bg=bg, fg=fg, font=font_judul(s.batal, 9), anchor="w",
                      justify="left")
        l1.pack(anchor="w", fill="x")
        teks_responsif(l1, 0, 60)
        l2 = tk.Label(dalam, text=sub + ("\nBatal" if s.batal else ""), bg=bg, fg=fg, font=ft(8),
                      anchor="w", justify="left")
        l2.pack(anchor="w", fill="x")
        # Tampilkan rentang jam langsung pada setiap blok jadwal.
        waktu_sesi = (f"{s.mulai // 60:02d}.{s.mulai % 60:02d}-"
                      f"{s.selesai // 60:02d}.{s.selesai % 60:02d}")
        l3 = tk.Label(dalam, text=waktu_sesi, bg=bg, fg=fg, font=ft(8),
                      anchor="w", justify="left")
        l3.pack(anchor="w", fill="x", pady=(3, 0))
        teks_responsif(l2, 0, 60)


def logo(induk, bg, ukuran_teks=14):
    """Logo: denah 2x2 dengan satu ruang menyala + nama produk."""
    f = tk.Frame(induk, bg=bg)
    d = tk.Canvas(f, width=24, height=24, bg=bg, highlightthickness=0)
    for i, (x, y) in enumerate(((1, 1), (14, 1), (1, 14), (14, 14))):
        if i == 3:
            d.create_rectangle(x, y, x + 9, y + 9, fill=C["ac"], outline=C["ac"])
        else:
            d.create_rectangle(x, y, x + 9, y + 9, outline=C["mt"], width=1.5)
    d.pack(side="left")
    tk.Label(f, text="Kuliah Space", bg=bg, fg=SB["tx1"], font=ft(ukuran_teks, True)).pack(side="left", padx=(12, 0))
    return f


def denah(induk, bg):
    """Denah ruang kuliah (nama ruang dari data) sebagai ornamen panel merek."""
    lebar, tinggi, gap, kolom = 88, 48, 8, 4
    baris = (len(RUANG) + kolom - 1) // kolom
    c = tk.Canvas(induk, width=kolom * lebar + (kolom - 1) * gap, height=baris * tinggi + (baris - 1) * gap,
                  bg=bg, highlightthickness=0)
    for i, r in enumerate(RUANG):
        x, y = (i % kolom) * (lebar + gap), (i // kolom) * (tinggi + gap)
        bulat(c, x, y, x + lebar, y + tinggi, 8, fill=C["card"], outline=C["ln"])
        c.create_text(x + 12, y + tinggi - 14, text=r, anchor="w", fill=C["mt"], font=(MONO, 9))
    return c


def panel_merek(induk, judul, poin=(), catatan=""):
    """Panel kiri halaman Login dan Daftar."""
    kiri = tk.Frame(induk, bg=SB["bg"], width=440)
    kiri.pack(side="left", fill="y")
    kiri.pack_propagate(False)
    tk.Frame(induk, bg=SB["ln"], width=1).pack(side="left", fill="y")
    dlm = tk.Frame(kiri, bg=SB["bg"], padx=32, pady=32)
    dlm.pack(fill="both", expand=True)
    logo(dlm, SB["bg"], 14).pack(anchor="w")
    tk.Frame(dlm, bg=SB["bg"]).pack(fill="both", expand=True)
    tk.Label(dlm, text=judul, font=ft(20, True), bg=SB["bg"], fg=SB["tx1"], wraplength=376,
             justify="left", anchor="w").pack(anchor="w")
    for teks in poin:
        b = tk.Frame(dlm, bg=SB["bg"])
        b.pack(anchor="w", pady=(12, 0))
        ik = tk.Canvas(b, width=16, height=16, bg=SB["bg"], highlightthickness=0)
        gambar_ikon(ik, "cek", 0, 0, C["act"])
        ik.pack(side="left")
        tk.Label(b, text=teks, fg=SB["tx"], bg=SB["bg"], font=ft(10)).pack(side="left", padx=(12, 0))
    if catatan:
        tk.Label(dlm, text=catatan, bg=SB["bg"], fg=SB["mt"], font=ft(9), wraplength=376,
                 justify="left", anchor="w").pack(anchor="w", pady=(24, 0))
    tk.Frame(dlm, bg=SB["bg"]).pack(fill="both", expand=True)
    denah(dlm, SB["bg"]).pack(anchor="w")
    return kiri


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        _semi_ok[0] = FONT_SEMI in tkfont.families(self)
        self.title("Kuliah Space")
        self.geometry("1280x760")
        self.minsize(1000, 640)
        self.configure(bg=C["bg"])
        pasang_gaya(self)
        self.sistem = SistemKelas()
        self.frame = None
        self.tampil(LoginFrame)

    def tampil(self, kelas_frame, *args):
        if self.frame is not None:
            self.frame.destroy()
        self.frame = kelas_frame(self, *args)
        self.frame.pack(fill="both", expand=True)


class LoginFrame(tk.Frame):
    """Layar login dua panel: merek di kiri, formulir di kanan."""

    def __init__(self, app, role="mhs", email="", pesan_ok=""):
        super().__init__(app, bg=C["bg"])
        self.app, self.sistem = app, app.sistem
        self.role = role
        self.v_user, self.v_pw = tk.StringVar(value=email), tk.StringVar()
        self.pesan = ""
        self.pesan_ok = pesan_ok
        self.render()

    def render(self):
        for w in self.winfo_children():
            w.destroy()
        self.bangun()
        self.pesan = ""
        self.pesan_ok = ""

    def bangun(self):
        panel_merek(self, "Temukan ruang kuliah kosong dengan cepat",
                    ("Cari ruang kosong sesuai hari dan jam", "Lihat kelas yang dibatalkan dosen",
                     "Booking ruang dalam sekali klik", "Jadwal mingguan Senin - Jumat"))

        kanan = tk.Frame(self, bg=C["bg"])
        kanan.pack(side="left", fill="both", expand=True)
        k = kartu(kanan, padx=32, pady=32)
        k.place(relx=0.5, rely=0.5, anchor="center", width=400)
        admin = self.role == "admin"
        tk.Label(k, text="Masuk Admin" if admin else "Masuk", font=ft(20, True), bg=C["card"],
                 fg=C["tx"]).pack(anchor="w")
        tk.Label(k, text="Khusus administrator sistem" if admin else "Pilih jenis akun untuk masuk ke sistem",
                 font=ft(10), bg=C["card"], fg=C["tx2"]).pack(anchor="w", pady=(4, 20))
        if not admin:
            seg = tk.Frame(k, bg=C["card"])
            seg.pack(fill="x")
            seg.columnconfigure((0, 1), weight=1, uniform="s")
            for i, (kode, teks) in enumerate((("mhs", "Mahasiswa"), ("dosen", "Dosen"))):
                Tombol(seg, teks, lambda kd=kode: self.ganti_role(kd),
                       "tab_aktif" if self.role == kode else "tab").grid(row=0, column=i, sticky="ew",
                                                                         padx=jarak(i, 2, 8))
        label_role = {"mhs": "Email mahasiswa", "dosen": "Email dosen", "admin": "Email admin"}[self.role]
        label_kecil(k, label_role).pack(fill="x", pady=(0 if admin else 20, 4))
        e1 = ttk.Entry(k, textvariable=self.v_user)
        e1.pack(fill="x")
        format_email = {
            "mhs": "Masukkan NIM saja atau NIM@mhs.unesa.ac.id",
            "dosen": "Masukkan nama/email dosen",
            "admin": "Masukkan admin atau admin@kuliahspace.local",
        }[self.role]
        tk.Label(k, text=format_email, bg=C["card"], fg=C["mt"], font=ft(9),
                 wraplength=336, justify="left").pack(anchor="w", pady=(4, 0))
        label_kecil(k, "Password").pack(fill="x", pady=(16, 4))
        e2 = ttk.Entry(k, textvariable=self.v_pw, show="*")
        e2.pack(fill="x")
        e2.bind("<Return>", lambda e: self.masuk())
        if self.role == "mhs":
            tk.Label(k, text="Kelas akun ditetapkan otomatis setelah login", bg=C["card"], fg=C["mt"],
                     font=ft(9)).pack(anchor="w", pady=(4, 0))
        if self.pesan:
            tk.Label(k, text=self.pesan, bg=C["badb"], fg=C["bad"], font=ft(10), padx=12, pady=8,
                     anchor="w", justify="left", wraplength=336).pack(fill="x", pady=(16, 0))
        if self.pesan_ok:
            tk.Label(k, text=self.pesan_ok, bg=C["okb"], fg=C["ok"], font=ft(10), padx=12, pady=8,
                     anchor="w", justify="left", wraplength=336).pack(fill="x", pady=(16, 0))
        Tombol(k, "Masuk", self.masuk, "utama", tinggi=44).pack(fill="x", pady=(20, 0))
        if admin:
            Tombol(k, "Kembali ke login mahasiswa / dosen", lambda: self.ganti_role("mhs"),
                   "lembut", tinggi=36).pack(fill="x", pady=(8, 0))
        else:
            tk.Frame(k, height=1, bg=C["ln"]).pack(fill="x", pady=(24, 16))
            tk.Label(k, text="Belum punya akun? Akses khusus akun institusi UNESA.", bg=C["card"],
                     fg=C["mt"], font=ft(9)).pack(anchor="w")
            Tombol(k, "Daftar akun mahasiswa / dosen", self.buka_daftar, "lembut",
                   tinggi=36).pack(fill="x", pady=(8, 0))
            lnk = tk.Label(k, text="Masuk sebagai admin", bg=C["card"], fg=C["act"],
                           font=ft(9), cursor="hand2")
            lnk.pack(pady=(16, 0))
            lnk.bind("<Button-1>", lambda _e: self.ganti_role("admin"))
        e1.focus_set()

    def ganti_role(self, role):
        self.role = role
        self.v_user.set("")
        self.v_pw.set("")
        self.render()

    def buka_daftar(self):
        self.app.tampil(DaftarAkunFrame)

    def masuk(self):
        email = self.v_user.get().strip().lower()
        domain = {
            "mhs": "@mhs.unesa.ac.id",
            "dosen": "@dosen.unesa.ac.id",
            "admin": "@kuliahspace.local",
        }[self.role]
        # Pengguna dapat mengetik local-part (NIM / nama dosen / admin)
        # maupun alamat email lengkap.
        if "@" not in email:
            email = email + domain
        if email.count("@") != 1 or not email.endswith(domain):
            label = {
                "mhs": "NIM@mhs.unesa.ac.id",
                "dosen": "nama@dosen.unesa.ac.id",
                "admin": "admin@kuliahspace.local",
            }[self.role]
            self.pesan = f"Gunakan akun terdaftar: {label}."
            self.render()
            return
        akun = self.sistem.login(email, self.v_pw.get(), self.role)
        if akun is None:
            self.pesan = "Email atau password tidak sesuai dengan akun yang dipilih."
            self.render()
        elif akun.role == "mhs":
            self.app.tampil(MahasiswaFrame, akun)
        elif akun.role == "dosen":
            self.app.tampil(DosenFrame, akun)
        else:
            self.app.tampil(AdminFrame, akun)


class DaftarAkunFrame(tk.Frame):
    """Form pendaftaran akun baru untuk mahasiswa dan dosen saja."""

    def __init__(self, app):
        super().__init__(app, bg=C["bg"])
        self.app, self.sistem = app, app.sistem
        self.role = tk.StringVar(value="Mahasiswa")
        self.nama = tk.StringVar()
        self.identitas = tk.StringVar()
        self.kelas = tk.StringVar(value=KELAS[0])
        self.password = tk.StringVar()
        self.konfirmasi = tk.StringVar()
        self.bangun()

    def bangun(self):
        panel_merek(self, "Buat akun untuk mengakses jadwal, booking ruang, dan informasi perkuliahan",
                    catatan="Akun Admin menggunakan email khusus dan tidak tersedia melalui pendaftaran umum")

        kanan = tk.Frame(self, bg=C["bg"])
        kanan.pack(side="left", fill="both", expand=True)
        k = kartu(kanan, padx=32, pady=24)
        k.place(relx=0.5, rely=0.5, anchor="center", width=480)
        tk.Label(k, text="Daftar akun", bg=C["card"], fg=C["tx"], font=ft(20, True)).pack(anchor="w")
        tk.Label(k, text="Pilih jenis akun mahasiswa atau dosen", bg=C["card"],
                 fg=C["tx2"], font=ft(10)).pack(anchor="w", pady=(4, 16))

        seg = tk.Frame(k, bg=C["card"])
        seg.pack(fill="x")
        seg.columnconfigure((0, 1), weight=1, uniform="s")
        self.tab = {}
        for i, nama in enumerate(("Mahasiswa", "Dosen")):
            self.tab[nama] = Tombol(seg, nama, lambda n=nama: self.pilih_role(n),
                                    "tab_aktif" if self.role.get() == nama else "tab")
            self.tab[nama].grid(row=0, column=i, sticky="ew", padx=jarak(i, 2, 8))

        label_font = ft(9)
        tk.Label(k, text="Nama lengkap", bg=C["card"], fg=C["tx2"],
                 font=label_font).pack(anchor="w", pady=(12, 4))
        ttk.Entry(k, textvariable=self.nama).pack(fill="x")

        self.label_identitas = tk.Label(k, text="NIM", bg=C["card"], fg=C["tx2"], font=label_font)
        self.label_identitas.pack(anchor="w", pady=(12, 4))
        ttk.Entry(k, textvariable=self.identitas).pack(fill="x")
        self.bantuan_identitas = tk.Label(k, text="Email akun dibuat otomatis menjadi NIM@mhs.unesa.ac.id.",
                                          bg=C["card"], fg=C["mt"], font=ft(9),
                                          wraplength=416, justify="left")
        self.bantuan_identitas.pack(anchor="w", pady=(4, 0))

        self.baris_kelas = tk.Frame(k, bg=C["card"])
        self.baris_kelas.pack(fill="x", pady=(12, 0))
        tk.Label(self.baris_kelas, text="Kelas", bg=C["card"], fg=C["tx2"],
                 font=label_font).pack(anchor="w", pady=(0, 4))
        ttk.Combobox(self.baris_kelas, textvariable=self.kelas, values=KELAS,
                     state="readonly").pack(fill="x")

        self.baris_pw = tk.Frame(k, bg=C["card"])
        self.baris_pw.pack(fill="x", pady=(12, 0))
        self.baris_pw.columnconfigure((0, 1), weight=1, uniform="pw")
        self.label_password = tk.Label(self.baris_pw, text="Password (min. 8 karakter)", bg=C["card"],
                                       fg=C["tx2"], font=label_font)
        self.label_password.grid(row=0, column=0, sticky="w", pady=(0, 4))
        ttk.Entry(self.baris_pw, textvariable=self.password, show="*").grid(
            row=1, column=0, sticky="ew", padx=(0, 8))
        tk.Label(self.baris_pw, text="Ulangi password", bg=C["card"], fg=C["tx2"],
                 font=label_font).grid(row=0, column=1, sticky="w", pady=(0, 4), padx=(8, 0))
        ent_konfirmasi = ttk.Entry(self.baris_pw, textvariable=self.konfirmasi, show="*")
        ent_konfirmasi.grid(row=1, column=1, sticky="ew", padx=(8, 0))
        ent_konfirmasi.bind("<Return>", lambda _e: self.daftar())

        Tombol(k, "Buat akun", self.daftar, "utama", tinggi=44).pack(fill="x", pady=(20, 8))
        Tombol(k, "Kembali ke login", lambda: self.app.tampil(LoginFrame),
               "lembut", tinggi=36).pack(fill="x")
        self.perbarui_form()

    def pilih_role(self, nama):
        self.role.set(nama)
        for n, t in self.tab.items():
            t.ubah_gaya("tab_aktif" if n == nama else "tab")
        self.perbarui_form()

    def perbarui_form(self):
        mahasiswa = self.role.get() == "Mahasiswa"
        self.label_identitas.config(text="NIM" if mahasiswa else "Nama / email dosen")
        self.bantuan_identitas.config(
            text=("Email akun dibuat otomatis menjadi NIM@mhs.unesa.ac.id."
                  if mahasiswa else "Isi nama atau email dosen. Domain @dosen.unesa.ac.id ditambahkan otomatis.")
        )
        if mahasiswa:
            self.baris_kelas.pack(fill="x", pady=(12, 0), before=self.baris_pw)
        else:
            self.baris_kelas.pack_forget()

    def daftar(self):
        if self.password.get() != self.konfirmasi.get():
            messagebox.showwarning("Password tidak cocok", "Pastikan kedua password sama.", parent=self)
            return
        kode_role = "mhs" if self.role.get() == "Mahasiswa" else "dosen"
        ok, pesan, email = self.sistem.daftar_akun(
            kode_role, self.nama.get(), self.identitas.get(), self.password.get(),
            self.kelas.get() if kode_role == "mhs" else None
        )
        if not ok:
            messagebox.showwarning("Pendaftaran belum berhasil", pesan, parent=self)
            return
        self.app.tampil(LoginFrame, kode_role, email,
                        f"Pendaftaran berhasil. Silakan masuk dengan email: {email}")


class Shell(tk.Frame):
    """Kerangka halaman setelah login: sidebar kiri, bilah judul, dan area isi."""
    MENU = []      # (kode, ikon, teks)
    JUDUL = {}     # kode -> (judul, keterangan)

    def __init__(self, app, akun, sub_user):
        super().__init__(app, bg=C["bg"])
        self.app, self.sistem, self.akun = app, app.sistem, akun
        hari_ini = datetime.date.today().weekday()
        self.v_hari = tk.StringVar(value=HARI[hari_ini if hari_ini < 5 else 0])
        self.v_mulai = tk.StringVar(value=jam_str(JAM_BUKA))
        self.v_durasi = tk.StringVar(value="2 SKS")
        self.v_note = tk.StringVar()
        self.pesan = None
        self.kode = self.MENU[0][0]
        self.item_nav = {}
        self.bangun_sidebar(sub_user)
        kanan = tk.Frame(self, bg=C["bg"])
        kanan.pack(side="left", fill="both", expand=True)
        self.bangun_topbar(kanan)
        self.sf = ScrollFrame(kanan)
        self.sf.pack(fill="both", expand=True)
        self.tandai()
        self.render()

    # --- sidebar ---
    def bangun_sidebar(self, sub_user):
        sb = tk.Frame(self, bg=SB["bg"], width=248)
        sb.pack(side="left", fill="y")
        sb.pack_propagate(False)
        tk.Frame(self, bg=SB["ln"], width=1).pack(side="left", fill="y")
        logo(sb, SB["bg"], 13).pack(anchor="w", padx=20, pady=(24, 0))
        tk.Label(sb, text="Pencari kelas kosong", font=ft(9), bg=SB["bg"], fg=SB["mt"]).pack(
            anchor="w", padx=56, pady=(2, 0))
        tk.Label(sb, text="Menu", font=ft(9, True), bg=SB["bg"], fg=SB["mt"]).pack(
            anchor="w", padx=24, pady=(24, 8))
        for kode, ikon, teks in self.MENU:
            self.buat_nav(sb, kode, ikon, teks)
        tk.Frame(sb, bg=SB["bg"]).pack(fill="both", expand=True)

        user = tk.Frame(sb, bg=SB["hover"], padx=12, pady=12, highlightbackground=SB["ln"],
                        highlightthickness=1)
        user.pack(fill="x", padx=12, pady=(0, 16))
        baris = tk.Frame(user, bg=SB["hover"])
        baris.pack(fill="x")
        av = tk.Canvas(baris, width=36, height=36, bg=SB["hover"], highlightthickness=0)
        av.create_oval(1, 1, 35, 35, fill=C["raised"], outline=C["ln2"])
        av.create_text(18, 18, text=self.akun.nama[:1].upper(), fill=SB["tx1"], font=ft(12, True))
        av.pack(side="left")
        teks = tk.Frame(baris, bg=SB["hover"])
        teks.pack(side="left", padx=(12, 0), fill="x", expand=True)
        tk.Label(teks, text=self.akun.nama, bg=SB["hover"], fg=SB["tx1"], font=ft(10, True),
                 anchor="w", justify="left", wraplength=144).pack(anchor="w")
        tk.Label(teks, text=sub_user, bg=SB["hover"], fg=SB["tx"], font=ft(9), anchor="w",
                 justify="left", wraplength=144).pack(anchor="w")
        Tombol(user, "Keluar", lambda: self.app.tampil(LoginFrame), "sidebar", tinggi=32,
               ikon="keluar").pack(fill="x", pady=(12, 0))

    def buat_nav(self, induk, kode, ikon, teks):
        item = NavItem(induk, ikon, teks, lambda k=kode: self.buka(k))
        item.pack(fill="x", padx=12, pady=2)
        self.item_nav[kode] = item

    def tandai(self):
        for kode, item in self.item_nav.items():
            item.set_aktif(kode == self.kode)

    def buka(self, kode):
        self.kode = kode
        self.pesan = None
        self.tandai()
        self.render()
        self.sf.canvas.yview_moveto(0)

    # --- bilah judul & isi ---
    def bangun_topbar(self, induk):
        bar = tk.Frame(induk, bg=C["bg"], padx=32, pady=20)
        bar.pack(fill="x")
        kiri = tk.Frame(bar, bg=C["bg"])
        kiri.pack(side="left")
        self.lbl_judul = tk.Label(kiri, text="", font=ft(20, True), bg=C["bg"], fg=C["tx"])
        self.lbl_judul.pack(anchor="w")
        self.lbl_sub = tk.Label(kiri, text="", font=ft(10), bg=C["bg"], fg=C["tx2"])
        self.lbl_sub.pack(anchor="w", pady=(4, 0))
        d = datetime.date.today()
        tk.Label(bar, text=f"{HARI7[d.weekday()]}, {d.day} {BULAN[d.month - 1]} {d.year}", bg=C["bg"],
                 fg=C["tx2"], font=ft(10)).pack(side="right")
        tk.Frame(induk, height=1, bg=C["ln"]).pack(fill="x")

    def render(self):
        judul, sub = self.JUDUL[self.kode]
        self.lbl_judul.config(text=judul)
        self.lbl_sub.config(text=sub)
        isi = self.sf.isi
        for w in isi.winfo_children():
            w.destroy()
        if self.pesan:
            teks, jenis = self.pesan
            bg, fg = BADGE[jenis]
            ban = tk.Frame(isi, bg=bg, padx=16, pady=12)
            ban.pack(fill="x", pady=(0, 16))
            titik(ban, fg, bg).pack(side="left", padx=(0, 12))
            lbl = tk.Label(ban, text=teks, bg=bg, fg=fg, font=ft(10), anchor="w", justify="left")
            lbl.pack(side="left", fill="x", expand=True)
            teks_responsif(lbl, 0)
        getattr(self, "p_" + self.kode)(isi)
        self.pesan = None

    def tampilkan_pencarian_ruang(self, isi):
        """Panel pencarian status ruang dan booking dengan durasi dalam SKS."""
        jam_opsi = [jam_str(m) for m in range(JAM_BUKA, JAM_TUTUP - SKS_MENIT + 1, 10)]
        mulai = jam_ke_menit(self.v_mulai.get())
        opsi_sks = [f"{n} SKS" for n in (1, 2, 3) if mulai + n * SKS_MENIT <= JAM_TUTUP]
        if self.v_durasi.get() not in opsi_sks:
            self.v_durasi.set(opsi_sks[-1])
        sks = int(self.v_durasi.get().split()[0])
        durasi_menit = sks * SKS_MENIT
        selesai = mulai + durasi_menit
        hari = HARI.index(self.v_hari.get())

        k = kartu(isi, padx=20, pady=16)
        k.pack(fill="x")
        k.columnconfigure(3, weight=1)
        for i, (teks, var, nilai, w) in enumerate([
                ("Hari", self.v_hari, HARI, 12),
                ("Jam mulai", self.v_mulai, jam_opsi, 10),
                ("Durasi (SKS)", self.v_durasi, opsi_sks, 10)]):
            label_kecil(k, teks).grid(row=0, column=i, sticky="w", padx=(0, 12))
            cb = ttk.Combobox(k, textvariable=var, values=nilai, state="readonly", width=w)
            cb.grid(row=1, column=i, sticky="w", padx=(0, 12), pady=(4, 0))
            cb.bind("<<ComboboxSelected>>", lambda _e: self.after(1, self.render))
        label_kecil(k, "Keperluan booking (opsional)").grid(row=0, column=3, sticky="w")
        ttk.Entry(k, textvariable=self.v_note).grid(row=1, column=3, sticky="ew", pady=(4, 0))

        hasil = self.sistem.cari_ruang(hari, mulai, selesai)
        hitung = {"Kosong": 0, "Terpakai": 0, "Dibooking": 0}
        for _, status, _ in hasil:
            hitung[status] += 1
        st = baris_kolom(isi, [2, 1, 1, 1], pady=(16, 0))
        kartu_statistik(st, "Waktu dipilih", f"{HARI[hari]}, {jam_str(mulai)} - {jam_str(selesai)}",
                        None, 16, f"{sks} SKS (1 SKS = 50 menit)").grid(
            row=0, column=0, sticky="nsew", padx=jarak(0, 4))
        for i, (nama, warna) in enumerate([("Kosong", C["ok"]), ("Terpakai", C["bad"]),
                                            ("Dibooking", C["wn"])], 1):
            kartu_statistik(st, f"Ruang {nama.lower()}", str(hitung[nama]), warna).grid(
                row=0, column=i, sticky="nsew", padx=jarak(i, 4))

        tk.Label(isi, text="Daftar status ruang", font=ft(12, True), bg=C["bg"],
                 fg=C["tx"]).pack(anchor="w", pady=(32, 0))
        tk.Label(isi, text="Pilih Booking pada ruang yang berstatus Kosong",
                 font=ft(9), bg=C["bg"], fg=C["tx2"]).pack(anchor="w", pady=(4, 12))
        grid = tk.Frame(isi, bg=C["bg"])
        grid.pack(fill="x")
        daftar_kartu = []
        for ruang, status, ket in hasil:
            jenis = STATUS_JENIS[status]
            kt = kartu(grid, padx=16, pady=16)
            atas = tk.Frame(kt, bg=C["card"])
            atas.pack(fill="x")
            tk.Label(atas, text=ruang, font=(MONO, 13, "bold"), bg=C["card"],
                     fg=C["tx"]).pack(side="left")
            Pil(atas, status, jenis).pack(side="right")
            info = ket if ket else ("Siap dipakai" if status == "Kosong" else "")
            lbl = tk.Label(kt, text=info, bg=C["card"], fg=C["tx2"], font=ft(9), anchor="nw",
                           justify="left", height=3)
            lbl.pack(fill="x", pady=(8, 16))
            teks_responsif(lbl, 0)
            if status == "Kosong":
                Tombol(kt, "Booking", lambda r=ruang: self.booking_ruang(r), "aksen").pack(fill="x")
            else:
                Tombol(kt, "Tidak tersedia", None, "mati").pack(fill="x")
            daftar_kartu.append(kt)
        grid_responsif(grid, daftar_kartu, 200, 6, 12)

    def booking_ruang(self, ruang):
        hari = HARI.index(self.v_hari.get())
        mulai = jam_ke_menit(self.v_mulai.get())
        sks = int(self.v_durasi.get().split()[0])
        ok, pesan = self.sistem.tambah_booking(
            self.akun, hari, mulai, sks * SKS_MENIT, ruang, self.v_note.get().strip()
        )
        if ok:
            self.v_note.set("")
        self.pesan = (pesan, "ok" if ok else "wn")
        self.render()

    def tampilkan_booking_saya(self, isi):
        daftar = self.sistem.booking_milik(self.akun)
        st = baris_kolom(isi, 3, pady=(0, 16))
        for i, (teks, warna, jumlah) in enumerate([
                ("Menunggu", C["wn"], sum(1 for b in daftar if b.status == "menunggu")),
                ("Disetujui", C["ok"], sum(1 for b in daftar if b.status == "disetujui")),
                ("Ditolak / dibatalkan", C["bad"],
                 sum(1 for b in daftar if b.status in ("ditolak", "dibatalkan")))]):
            kartu_statistik(st, teks, str(jumlah), warna).grid(row=0, column=i, sticky="nsew",
                                                               padx=jarak(i, 3))
        d = Daftar(isi, ("Ruang dan waktu", "Status", ""), status_lebar=132, aksi_lebar=112)
        d.pack(fill="x")
        if not daftar:
            d.kosong("Belum ada booking. Buka menu Cari Ruang untuk memesan ruang.")
        for b in daftar:
            jenis = {"menunggu": "wn", "disetujui": "ok", "ditolak": "bad", "dibatalkan": "bad"}.get(b.status, "ac")
            aksi = None if b.status == "dibatalkan" else (
                "Batalkan", lambda i=b.id: self.batalkan_booking(i), "bahaya")
            d.item(b.ruang, f"{HARI[b.hari]}, {b.jam()}  -  {b.keperluan}",
                   (b.status.title(), jenis), aksi)

    def batalkan_booking(self, id_booking):
        berhasil = self.sistem.hapus_booking(id_booking, self.akun)
        self.pesan = ("Booking berhasil dibatalkan." if berhasil else
                      "Booking tidak dapat dibatalkan.", "ok" if berhasil else "wn")
        self.render()


class MahasiswaFrame(Shell):
    MENU = [("cari", "cari", "Cari Ruang"), ("jadwal", "jadwal", "Jadwal Kelas"),
            ("book", "booking", "Booking Saya"), ("notif", "notif", "Notifikasi")]
    JUDUL = {"cari": ("Cari Ruang Kosong", "Pilih hari dan jam, lalu booking ruang yang tersedia"),
             "jadwal": ("Jadwal Kelas", "Jadwal kuliah mingguan Senin - Jumat, pukul 07:00 - 18:00"),
             "book": ("Booking Saya", "Daftar booking ruang yang sudah kamu ajukan"),
             "notif": ("Notifikasi", "Informasi persetujuan booking dan pembatalan kelas")}

    def __init__(self, app, akun):
        super().__init__(app, akun, f"NIM {akun.username.split('@', 1)[0]}\nKelas {akun.kelas}")

    def ubah(self, _=None):
        self.after(1, self.render)

    def p_cari(self, isi):
        self.tampilkan_pencarian_ruang(isi)

    def booking(self, ruang):
        self.booking_ruang(ruang)

    def p_jadwal(self, isi):
        jadwal_mingguan(isi, self.sistem.jadwal_kelas(self.akun.kelas),
                        lambda s: (s.matkul, f"{s.ruang}\n{self.sistem.dosen_matkul(s.matkul)}"))

    def p_book(self, isi):
        self.tampilkan_booking_saya(isi)

    def p_notif(self, isi):
        daftar = self.sistem.notifikasi_untuk(self.akun)
        belum_dibaca = sum(1 for n in daftar if n.get("dibaca") != "1")
        atas = tk.Frame(isi, bg=C["bg"])
        atas.pack(fill="x", pady=(0, 12))
        titik(atas, C["wn"] if belum_dibaca else C["ok"], C["bg"]).pack(side="left", padx=(0, 8))
        tk.Label(atas, text=f"{belum_dibaca} notifikasi belum dibaca", bg=C["bg"],
                 fg=C["tx2"], font=ft(10)).pack(side="left")
        if belum_dibaca:
            Tombol(atas, "Tandai semua dibaca", self.tandai_semua_notif, "lembut").pack(side="right")
        d = Daftar(isi, ("Notifikasi", "Status", ""), status_lebar=132, aksi_lebar=136)
        d.pack(fill="x")
        if not daftar:
            d.kosong("Belum ada notifikasi. Pemberitahuan booking dan pembatalan kelas akan muncul di sini.")
        for n in daftar:
            status = ("Belum dibaca", "wn") if n.get("dibaca") != "1" else ("Sudah dibaca", "ok")
            aksi = None if n.get("dibaca") == "1" else (
                "Tandai dibaca", lambda i=n.get("id"): self.tandai_notif(i), "lembut")
            d.item(n.get("judul", "Notifikasi"),
                   f"{n.get('pesan', '')}\n{n.get('waktu', '')}", status, aksi)

    def tandai_notif(self, id_notifikasi):
        self.sistem.tandai_notifikasi_dibaca(id_notifikasi, self.akun)
        self.render()

    def tandai_semua_notif(self):
        self.sistem.tandai_semua_notifikasi_dibaca(self.akun)
        self.render()

    def batalkan(self, id_booking):
        self.batalkan_booking(id_booking)


class DosenFrame(Shell):
    MENU = [("kelas", "kelas", "Kelas Diampu"),
            ("ruang", "ruang", "Status Ruang / Booking"),
            ("book", "booking", "Booking Saya"),
            ("jadwal", "jadwal", "Jadwal Mengajar"),
            ("matkul", "matkul", "Mata Kuliah")]
    JUDUL = {"kelas": ("Kelas yang Diampu", "Tandai kelas batal agar ruangnya muncul sebagai kosong"),
             "ruang": ("Status Ruang & Booking", "Lihat status semua ruang dan booking ruang secara mandiri"),
             "book": ("Booking Saya", "Daftar booking ruang yang dibuat dengan akun dosen ini"),
             "jadwal": ("Jadwal Mengajar", "Jadwal mingguan semua kelas yang kamu ampu"),
             "matkul": ("Mata Kuliah", "Pilih maksimal 3 mata kuliah yang kamu ampu")}

    def __init__(self, app, dosen):
        self.dosen = dosen
        super().__init__(app, dosen, "Dosen")

    def p_ruang(self, isi):
        self.tampilkan_pencarian_ruang(isi)

    def p_book(self, isi):
        self.tampilkan_booking_saya(isi)

    def booking(self, ruang):
        self.booking_ruang(ruang)

    def batalkan(self, id_booking):
        self.batalkan_booking(id_booking)

    def p_kelas(self, isi):
        daftar = self.sistem.sesi_diampu(self.dosen)
        n_batal = sum(1 for s in daftar if s.batal)
        st = baris_kolom(isi, 3, pady=(0, 16))
        for i, (teks, nilai, warna) in enumerate([("Total kelas", len(daftar), None),
                                                   ("Kelas aktif", len(daftar) - n_batal, C["ok"]),
                                                   ("Kelas batal", n_batal, C["bad"])]):
            kartu_statistik(st, teks, str(nilai), warna).grid(row=0, column=i, sticky="nsew", padx=jarak(i, 3))
        d = Daftar(isi, ("Mata kuliah dan jadwal", "Status", ""), status_lebar=132, aksi_lebar=128)
        d.pack(fill="x")
        if not daftar:
            d.kosong("Belum ada mata kuliah. Pilih di menu Mata Kuliah.")
        for s in daftar:
            aksi = ("Aktifkan", lambda i=s.id: self.ubah(i, False), "lembut") if s.batal \
                else ("Tandai batal", lambda i=s.id: self.ubah(i, True), "bahaya")
            d.item(f"{s.matkul}  -  Kelas {s.kelas}", f"{HARI[s.hari]}, {s.jam()} di {s.ruang}",
                   ("Batal", "bad") if s.batal else ("Aktif", "ok"), aksi, coret=s.batal)

    def ubah(self, id_sesi, batal):
        self.sistem.ubah_status(id_sesi, batal, self.dosen)
        self.pesan = ("Status kelas diperbarui. Mahasiswa kelas terkait mendapat notifikasi jika kelas dibatalkan.", "ok")
        self.render()

    def p_jadwal(self, isi):
        jadwal_mingguan(isi, self.sistem.sesi_diampu(self.dosen),
                        lambda s: (s.matkul, f"Kelas {s.kelas} - {s.ruang}"))

    def p_matkul(self, isi):
        atas = tk.Frame(isi, bg=C["bg"])
        atas.pack(fill="x", pady=(0, 12))
        tk.Label(atas, text="Pilih mata kuliah yang kamu ampu", font=ft(12, True), bg=C["bg"],
                 fg=C["tx"]).pack(side="left")
        Pil(atas, f"{len(self.dosen.matkul)} / 3 dipilih", "ac").pack(side="right")
        grid = tk.Frame(isi, bg=C["bg"])
        grid.pack(fill="x")
        daftar_kartu = []
        for mk in MATKUL:
            dipilih = mk in self.dosen.matkul
            pemilik = self.sistem.dosen_matkul(mk)
            bg = C["ac2"] if dipilih else C["card"]
            kt = tk.Frame(grid, bg=bg, padx=20, pady=20, highlightthickness=1,
                          highlightbackground=C["ac"] if dipilih else C["ln"])
            tk.Label(kt, text=mk, bg=bg, fg=C["tx"], font=ft(12, True), anchor="w",
                     justify="left").pack(fill="x")
            if dipilih:
                ket = "Kamu mengampu mata kuliah ini"
            elif pemilik != "-":
                ket = f"Saat ini: {pemilik}"
            else:
                ket = "Belum ada pengampu"
            tk.Label(kt, text=ket, bg=bg, fg=C["tx2"], font=ft(9), anchor="w").pack(
                fill="x", pady=(4, 20))
            Tombol(kt, "Lepas" if dipilih else "Ampu mata kuliah", lambda m=mk: self.pilih(m),
                   "bahaya" if dipilih else "aksen").pack(fill="x")
            daftar_kartu.append(kt)
        grid_responsif(grid, daftar_kartu, 260, 3, 12)

    def pilih(self, mk):
        ok, pesan = self.sistem.toggle_matkul(self.dosen, mk)
        self.pesan = ("Daftar mata kuliah diperbarui.", "ok") if ok else (pesan, "wn")
        self.render()


class AdminFrame(Shell):
    """Dashboard admin untuk persetujuan booking, pengelolaan kelas, dan riwayat."""
    MENU = [("booking", "cek", "ACC Booking"),
            ("kelas", "kelola", "Kelola Kelas"),
            ("riwayat", "riwayat", "Riwayat Aktivitas")]
    JUDUL = {"booking": ("Persetujuan Booking", "Periksa permintaan booking dari mahasiswa dan dosen"),
             "kelas": ("Kelola Jadwal Kelas", "Tambah, edit, atau hapus jadwal kelas"),
             "riwayat": ("Riwayat Aktivitas", "Catatan aktivitas yang dilakukan di aplikasi")}

    def __init__(self, app, akun):
        super().__init__(app, akun, "Administrator")

    def p_booking(self, isi):
        semua = self.sistem.semua_booking()
        st = baris_kolom(isi, 3, pady=(0, 16))
        for i, (teks, warna, jumlah) in enumerate([
                ("Menunggu persetujuan", C["wn"], sum(1 for b in semua if b.status == "menunggu")),
                ("Disetujui", C["ok"], sum(1 for b in semua if b.status == "disetujui")),
                ("Ditolak / dibatalkan", C["bad"],
                 sum(1 for b in semua if b.status in ("ditolak", "dibatalkan")))]):
            kartu_statistik(st, teks, str(jumlah), warna).grid(row=0, column=i, sticky="nsew",
                                                               padx=jarak(i, 3))
        d = Daftar(isi, ("Permintaan booking", "Status", ""), status_lebar=132, aksi_lebar=184)
        d.pack(fill="x")
        if not semua:
            d.kosong("Belum ada permintaan booking.")
        for b in semua:
            pemesan = self.sistem.akun.get(b.username)
            nama = pemesan.nama if pemesan else b.username
            detail = (f"Pemesan: {nama} ({b.username}) | Kelas: {b.kelas}\n"
                      f"{HARI[b.hari]}, {b.jam()} | Ruang {b.ruang}\n"
                      f"Keperluan: {b.keperluan}")
            jenis = {"menunggu": "wn", "disetujui": "ok", "ditolak": "bad", "dibatalkan": "bad"}.get(b.status, "ac")
            aksi = [("Setujui", lambda i=b.id: self.proses_booking(i, "disetujui"), "utama"),
                    ("Tolak", lambda i=b.id: self.proses_booking(i, "ditolak"), "bahaya")] \
                if b.status == "menunggu" else None
            d.item(f"Booking #{b.id} - {b.ruang}", detail, (b.status.title(), jenis), aksi)

    def proses_booking(self, id_booking, status):
        ok, pesan = self.sistem.proses_booking(id_booking, status, self.akun)
        self.pesan = (pesan, "ok" if ok else "wn")
        self.render()

    def p_kelas(self, isi):
        daftar = self.sistem.semua_sesi()
        n_batal = sum(1 for s in daftar if s.batal)
        atas = tk.Frame(isi, bg=C["bg"])
        atas.pack(fill="x", pady=(0, 16))
        tk.Label(atas, text="Daftar seluruh jadwal", bg=C["bg"], fg=C["tx"],
                 font=ft(12, True)).pack(side="left")
        Tombol(atas, "Tambah kelas", self.dialog_tambah, "utama").pack(side="right")
        st = baris_kolom(isi, 3, pady=(0, 16))
        for i, (teks, nilai, warna) in enumerate([("Total jadwal", len(daftar), None),
                                                   ("Kelas aktif", len(daftar) - n_batal, C["ok"]),
                                                   ("Kelas batal", n_batal, C["bad"])]):
            kartu_statistik(st, teks, str(nilai), warna).grid(row=0, column=i, sticky="nsew", padx=jarak(i, 3))
        d = Daftar(isi, ("Mata kuliah dan jadwal", "Status", ""), status_lebar=132, aksi_lebar=160)
        d.pack(fill="x")
        if not daftar:
            d.kosong("Belum ada jadwal kelas. Tekan Tambah kelas untuk membuat jadwal.")
        for s in daftar:
            d.item(f"{s.matkul} - Kelas {s.kelas}",
                   f"{HARI[s.hari]}, {s.jam()} | {s.ruang} | ID: {s.id}",
                   ("Batal", "bad") if s.batal else ("Aktif", "ok"),
                   [("Edit", lambda sesi=s: self.dialog_edit(sesi), "lembut"),
                    ("Hapus", lambda i=s.id: self.hapus_kelas(i), "bahaya")])

    def dialog_tambah(self):
        self._dialog_kelas()

    def dialog_edit(self, sesi):
        self._dialog_kelas(sesi)

    def _dialog_kelas(self, sesi=None):
        dialog = tk.Toplevel(self)
        dialog.title("Edit Jadwal Kelas" if sesi else "Tambah Jadwal Kelas")
        dialog.configure(bg=C["bg"])
        dialog.geometry("480x580")
        dialog.resizable(False, False)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        isi = kartu(dialog, padx=28, pady=24)
        isi.pack(fill="both", expand=True, padx=16, pady=16)
        isi.columnconfigure((0, 1), weight=1, uniform="dlg")
        tk.Label(isi, text="Edit jadwal" if sesi else "Jadwal baru", bg=C["card"], fg=C["tx"],
                 font=ft(18, True)).grid(row=0, column=0, columnspan=2, sticky="w")
        tk.Label(isi, text="Lengkapi informasi kelas", bg=C["card"], fg=C["tx2"],
                 font=ft(10)).grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 8))

        nilai_awal = {
            "kelas": sesi.kelas if sesi else KELAS[0],
            "matkul": sesi.matkul if sesi else MATKUL[0],
            "hari": HARI[sesi.hari] if sesi else HARI[0],
            "mulai": jam_str(sesi.mulai) if sesi else "07:00",
            "selesai": jam_str(sesi.selesai) if sesi else "08:40",
            "ruang": sesi.ruang if sesi else RUANG[0],
        }
        variabel = {k: tk.StringVar(value=v) for k, v in nilai_awal.items()}

        def sisi(kolom, span):
            return (0, 0) if span == 2 else ((0, 8) if kolom == 0 else (8, 0))

        def kombo(label, key, opsi, baris, kolom=0, span=1):
            label_kecil(isi, label).grid(row=baris, column=kolom, columnspan=span, sticky="w",
                                         pady=(12, 4), padx=sisi(kolom, span))
            ttk.Combobox(isi, textvariable=variabel[key], values=opsi, state="readonly").grid(
                row=baris + 1, column=kolom, columnspan=span, sticky="ew", padx=sisi(kolom, span))

        def isian(label, key, baris, kolom):
            label_kecil(isi, label).grid(row=baris, column=kolom, sticky="w", pady=(12, 4),
                                         padx=sisi(kolom, 1))
            ttk.Entry(isi, textvariable=variabel[key]).grid(row=baris + 1, column=kolom, sticky="ew",
                                                            padx=sisi(kolom, 1))

        kombo("Kelas", "kelas", KELAS, 2, 0)
        kombo("Hari", "hari", HARI, 2, 1)
        kombo("Mata kuliah", "matkul", MATKUL, 4, 0, 2)
        kombo("Ruang", "ruang", RUANG, 6, 0, 2)
        isian("Jam mulai (HH:MM)", "mulai", 8, 0)
        isian("Jam selesai (HH:MM)", "selesai", 8, 1)

        def simpan():
            try:
                hari = HARI.index(variabel["hari"].get())
                mulai = jam_ke_menit(variabel["mulai"].get().strip())
                selesai = jam_ke_menit(variabel["selesai"].get().strip())
            except (ValueError, IndexError):
                messagebox.showerror("Data tidak valid", "Periksa pilihan hari dan format jam HH:MM.", parent=dialog)
                return
            data = (variabel["kelas"].get(), variabel["matkul"].get(), hari,
                    mulai, selesai, variabel["ruang"].get())
            if sesi:
                ok, pesan = self.sistem.edit_sesi(sesi.id, *data, self.akun)
            else:
                ok, pesan = self.sistem.tambah_sesi(*data, self.akun)
            if not ok:
                messagebox.showwarning("Tidak dapat menyimpan", pesan, parent=dialog)
                return
            dialog.destroy()
            self.pesan = (pesan, "ok")
            self.render()

        tombol = tk.Frame(isi, bg=C["card"])
        tombol.grid(row=10, column=0, columnspan=2, sticky="ew", pady=(24, 0))
        Tombol(tombol, "Simpan jadwal", simpan, "utama", tinggi=44).pack(fill="x")
        Tombol(tombol, "Batal", dialog.destroy, "lembut", tinggi=36).pack(fill="x", pady=(8, 0))

    def hapus_kelas(self, id_sesi):
        if messagebox.askyesno("Hapus Kelas", "Yakin ingin menghapus jadwal kelas ini?"):
            if self.sistem.hapus_sesi(id_sesi, self.akun):
                self.pesan = ("Jadwal kelas berhasil dihapus.", "ok")
                self.render()

    def p_riwayat(self, isi):
        daftar = list(reversed(self.sistem.riwayat))
        d = Daftar(isi, ("Aktivitas",))
        d.pack(fill="x")
        if not daftar:
            d.kosong("Belum ada aktivitas yang tercatat.")
        for r in daftar:
            d.item(r.get("aktivitas", "Aktivitas"),
                   f"{r.get('waktu', '')} | Oleh: {r.get('aktor', '')}\n{r.get('detail', '')}")


if __name__ == "__main__":
    App().mainloop()
