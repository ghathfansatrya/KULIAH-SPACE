"""Model data + pengolahan CSV untuk aplikasi KULIAH SPACE."""
import csv
import hashlib
import hmac
import os
import secrets
from datetime import datetime

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat"]
KELAS = ["A", "B", "C", "D", "E"]
MATKUL = ["Aljabar Matriks", "Matematika Dasar", "Matematika Diskrit",
          "Pemrograman Dasar", "Arsitektur Komputer", "Sistem Operasi"]
RUANG = ["R101", "R102", "R103", "R201", "R202", "R203", "Lab 1", "Lab 2"]
SKS_MENIT = 50
JAM_BUKA, JAM_TUTUP = 7 * 60, 18 * 60
JAM_MULAI_KULIAH = [7 * 60, 9 * 60, 11 * 60, 13 * 60, 15 * 60]

AKUN_MAHASISWA = []
KELAS_AKUN_MAHASISWA = {}
AKUN_DOSEN = []
AKUN_ADMIN = ("admin@kuliahspace.local", "Admin@123", "Administrator")
LEGACY_USERNAME_MAP = {}


def hash_password(password, salt=None):
    """Hash password memakai PBKDF2-HMAC-SHA256 dengan salt acak."""
    salt = salt or secrets.token_hex(16)
    hasil = hashlib.pbkdf2_hmac(
        "sha256", str(password).encode("utf-8"), bytes.fromhex(salt), 200_000
    ).hex()
    return f"pbkdf2_sha256${salt}${hasil}"


def _sudah_hash(password):
    return isinstance(password, str) and password.startswith("pbkdf2_sha256$")


def verifikasi_password(password, password_hash):
    """Memeriksa password tanpa menyimpan atau menampilkan password asli."""
    try:
        algoritma, salt, digest = password_hash.split("$", 2)
        if algoritma != "pbkdf2_sha256":
            return False
        pembanding = hash_password(password, salt).split("$", 2)[2]
        return hmac.compare_digest(digest, pembanding)
    except (AttributeError, ValueError):
        return False


def jam_str(menit):
    """Mengubah menit sejak tengah malam menjadi HH:MM."""
    return f"{menit // 60:02d}:{menit % 60:02d}"


def jam_ke_menit(teks):
    """Mengubah teks HH:MM menjadi menit sejak tengah malam."""
    jam, menit = teks.split(":", 1)
    jam, menit = int(jam), int(menit)
    if not (0 <= jam <= 23 and 0 <= menit <= 59):
        raise ValueError("Format jam tidak valid.")
    return jam * 60 + menit


def _path(nama):
    return os.path.join(DATA_DIR, nama)


class Akun:
    def __init__(self, username, password, role, nama):
        self.username = username
        # Password versi lama yang masih teks biasa langsung dimigrasikan.
        self.password = password if _sudah_hash(password) else hash_password(password)
        self.role = role
        self.nama = nama

    def cek_password(self, password):
        return verifikasi_password(password, self.password)


class Mahasiswa(Akun):
    def __init__(self, username, password, nama, kelas=None):
        super().__init__(username, password, "mhs", nama)
        self.kelas = kelas or KELAS_AKUN_MAHASISWA.get(self.username)


class Dosen(Akun):
    MAKS_MATKUL = 3

    def __init__(self, username, password, nama):
        super().__init__(username, password, "dosen", nama)
        self.matkul = []

    def bisa_tambah_matkul(self):
        return len(self.matkul) < self.MAKS_MATKUL


class Admin(Akun):
    def __init__(self, username, password, nama):
        super().__init__(username, password, "admin", nama)


class Sesi:
    """Satu sesi kuliah mingguan sebuah kelas."""

    def __init__(self, id, kelas, matkul, hari, mulai, selesai, ruang, batal=False):
        self.id = id
        self.kelas = kelas
        self.matkul = matkul
        self.hari = hari
        self.mulai = mulai
        self.selesai = selesai
        self.ruang = ruang
        self.batal = batal

    def bentrok(self, hari, mulai, selesai, ruang):
        return (self.hari == hari and self.ruang == ruang
                and self.mulai < selesai and self.selesai > mulai)

    def jam(self):
        return f"{jam_str(self.mulai)}-{jam_str(self.selesai)}"


class Booking:
    def __init__(self, id, username, kelas, hari, mulai, selesai, ruang, keperluan,
                 status="menunggu"):
        self.id = id
        self.username = username
        self.kelas = kelas
        self.hari = hari
        self.mulai = mulai
        self.selesai = selesai
        self.ruang = ruang
        self.keperluan = keperluan
        self.status = status

    def bentrok(self, hari, mulai, selesai, ruang):
        return (self.status in ("menunggu", "disetujui") and self.hari == hari
                and self.ruang == ruang and self.mulai < selesai and self.selesai > mulai)

    def jam(self):
        return f"{jam_str(self.mulai)}-{jam_str(self.selesai)}"


class SistemKelas:
    """Mengelola akun, jadwal, booking, notifikasi, riwayat, dan file CSV."""

    FILE_AKUN = "akun.csv"
    FILE_JADWAL = "jadwal.csv"
    FILE_BOOKING = "booking.csv"
    FILE_DOSEN_MATKUL = "dosen_matkul.csv"
    FILE_RIWAYAT = "riwayat_aktivitas.csv"
    FILE_NOTIFIKASI = "notifikasi.csv"

    def __init__(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        self.akun, self.sesi, self.booking = {}, [], []
        self.riwayat, self.notifikasi = [], []

        # Hanya buat data contoh saat file inti belum ada. File lama tidak ditimpa.
        if not os.path.exists(_path(self.FILE_AKUN)) or not os.path.exists(_path(self.FILE_JADWAL)):
            self._buat_data_awal()
        self._muat()
        self._pastikan_akun_resmi()
        self._simpan_semua()

    def _buat_data_awal(self):
        self.akun = {}
        for email, password, nama in AKUN_MAHASISWA:
            self.akun[email] = Mahasiswa(email, password, nama)
        for email, password, nama, matkul in AKUN_DOSEN:
            dosen = Dosen(email, password, nama)
            dosen.matkul = list(matkul)
            self.akun[email] = dosen
        email, password, nama = AKUN_ADMIN
        self.akun[email] = Admin(email, password, nama)

        self.sesi = []
        terpakai = set()
        for c, kelas in enumerate(KELAS):
            for k, mk in enumerate(MATKUL):
                hari = (c + k) % 5
                mulai = JAM_MULAI_KULIAH[(k * 2 + c + (1 if k > 4 else 0)) % 5]
                r = (c * 2 + k) % len(RUANG)
                while (hari, mulai, r) in terpakai:
                    r = (r + 1) % len(RUANG)
                terpakai.add((hari, mulai, r))
                self.sesi.append(Sesi(f"{kelas}{k}", kelas, mk, hari, mulai,
                                      mulai + 2 * SKS_MENIT, RUANG[r]))
        self.booking, self.riwayat, self.notifikasi = [], [], []
        self._simpan_semua()

    def _muat(self):
        self.akun, self.sesi, self.booking = {}, [], []
        self.riwayat, self.notifikasi = [], []

        if os.path.exists(_path(self.FILE_AKUN)):
            with open(_path(self.FILE_AKUN), newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    username = (r.get("username") or "").strip().lower()
                    role = (r.get("role") or "mhs").strip().lower()
                    password = r.get("password") or ""
                    nama = (r.get("nama") or username).strip()
                    if not username:
                        continue
                    if role == "dosen":
                        self.akun[username] = Dosen(username, password, nama)
                    elif role == "admin":
                        self.akun[username] = Admin(username, password, nama)
                    else:
                        self.akun[username] = Mahasiswa(
                            username, password, nama, (r.get("kelas") or "").strip() or None
                        )

        if os.path.exists(_path(self.FILE_DOSEN_MATKUL)):
            with open(_path(self.FILE_DOSEN_MATKUL), newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    dosen = self.akun.get(r.get("username", ""))
                    if isinstance(dosen, Dosen) and r.get("matkul"):
                        if r["matkul"] not in dosen.matkul:
                            dosen.matkul.append(r["matkul"])

        baris_jadwal = []
        if os.path.exists(_path(self.FILE_JADWAL)):
            with open(_path(self.FILE_JADWAL), newline="", encoding="utf-8") as f:
                baris_jadwal = list(csv.DictReader(f))
        baris_booking = []
        if os.path.exists(_path(self.FILE_BOOKING)):
            with open(_path(self.FILE_BOOKING), newline="", encoding="utf-8") as f:
                baris_booking = list(csv.DictReader(f))

        def format_lama(baris):
            try:
                return bool(baris) and all(
                    0 <= int(r["mulai"]) <= 24 and 0 <= int(r["selesai"]) <= 24
                    for r in baris
                )
            except (KeyError, TypeError, ValueError):
                return False

        jadwal_lama, booking_lama = format_lama(baris_jadwal), format_lama(baris_booking)
        for r in baris_jadwal:
            mulai = int(r["mulai"]) * (60 if jadwal_lama else 1)
            selesai = int(r["selesai"]) * (60 if jadwal_lama else 1)
            self.sesi.append(Sesi(
                r["id"], r["kelas"], r["matkul"], int(r["hari"]), mulai, selesai,
                r["ruang"], (r.get("batal") or "0") == "1"
            ))
        for r in baris_booking:
            mulai = int(r["mulai"]) * (60 if booking_lama else 1)
            selesai = int(r["selesai"]) * (60 if booking_lama else 1)
            # Booking dari format lama sebelumnya langsung aktif, jadi dipertahankan sebagai disetujui.
            status_default = "disetujui" if "status" not in r else (r.get("status") or "menunggu")
            self.booking.append(Booking(
                int(r["id"]), r["username"], r.get("kelas", ""), int(r["hari"]),
                mulai, selesai, r["ruang"], r.get("keperluan", ""), status_default
            ))

        if os.path.exists(_path(self.FILE_RIWAYAT)):
            with open(_path(self.FILE_RIWAYAT), newline="", encoding="utf-8") as f:
                self.riwayat = list(csv.DictReader(f))
        if os.path.exists(_path(self.FILE_NOTIFIKASI)):
            with open(_path(self.FILE_NOTIFIKASI), newline="", encoding="utf-8") as f:
                self.notifikasi = list(csv.DictReader(f))

    def _pastikan_akun_resmi(self):
        """Tambahkan akun contoh yang belum ada tanpa menghapus akun yang tersimpan."""
        for email, password, nama in AKUN_MAHASISWA:
            if email not in self.akun:
                self.akun[email] = Mahasiswa(email, password, nama)
            akun = self.akun[email]
            if isinstance(akun, Mahasiswa):
                akun.kelas = KELAS_AKUN_MAHASISWA[email]
        for email, password, nama, default_matkul in AKUN_DOSEN:
            if email not in self.akun:
                dosen = Dosen(email, password, nama)
                dosen.matkul = list(default_matkul)
                self.akun[email] = dosen
            elif isinstance(self.akun[email], Dosen) and not self.akun[email].matkul:
                self.akun[email].matkul = list(default_matkul)
        email, password, nama = AKUN_ADMIN
        if email not in self.akun:
            self.akun[email] = Admin(email, password, nama)

        for booking in self.booking:
            booking.username = LEGACY_USERNAME_MAP.get(
                (booking.username or "").strip().lower(), (booking.username or "").strip().lower()
            )
            pemilik = self.akun.get(booking.username)
            if isinstance(pemilik, Mahasiswa):
                booking.kelas = pemilik.kelas
            elif isinstance(pemilik, Dosen):
                booking.kelas = "Dosen"

    def _tulis(self, nama, header, baris):
        with open(_path(nama), "w", newline="", encoding="utf-8") as f:
            penulis = csv.writer(f)
            penulis.writerow(header)
            penulis.writerows(baris)

    def _simpan_semua(self):
        self._tulis(self.FILE_AKUN, ["username", "password", "role", "nama", "kelas"], [
            [a.username, a.password, a.role, a.nama,
             getattr(a, "kelas", "") if isinstance(a, Mahasiswa) else ""]
            for a in self.akun.values()
        ])
        self._tulis(self.FILE_DOSEN_MATKUL, ["username", "matkul"], [
            [a.username, mk] for a in self.akun.values() if isinstance(a, Dosen) for mk in a.matkul
        ])
        self._tulis(self.FILE_JADWAL,
                    ["id", "kelas", "matkul", "hari", "mulai", "selesai", "ruang", "batal"], [
            [s.id, s.kelas, s.matkul, s.hari, s.mulai, s.selesai, s.ruang, 1 if s.batal else 0]
            for s in self.sesi
        ])
        self._tulis(self.FILE_BOOKING,
                    ["id", "username", "kelas", "hari", "mulai", "selesai", "ruang", "keperluan", "status"], [
            [b.id, b.username, b.kelas, b.hari, b.mulai, b.selesai, b.ruang, b.keperluan, b.status]
            for b in self.booking
        ])
        self._tulis(self.FILE_RIWAYAT, ["waktu", "aktor", "aktivitas", "detail"], [
            [r.get("waktu", ""), r.get("aktor", ""), r.get("aktivitas", ""), r.get("detail", "")]
            for r in self.riwayat
        ])
        self._tulis(self.FILE_NOTIFIKASI,
                    ["id", "username", "judul", "pesan", "waktu", "dibaca"], [
            [n.get("id", ""), n.get("username", ""), n.get("judul", ""),
             n.get("pesan", ""), n.get("waktu", ""), n.get("dibaca", "0")]
            for n in self.notifikasi
        ])

    # ---------- login ----------
    def login(self, username, password, role):
        username = (username or "").strip().lower()
        role = (role or "").strip().lower()
        if "@" not in username:
            domain = {
                "mhs": "@mhs.unesa.ac.id",
                "dosen": "@dosen.unesa.ac.id",
                "admin": "@kuliahspace.local",
            }.get(role, "")
            username += domain
        if role == "admin" and username != AKUN_ADMIN[0]:
            return None
        akun = self.akun.get(username)
        if akun is not None and akun.role == role and akun.cek_password((password or "").strip()):
            return akun
        return None

    # ---------- pendaftaran akun ----------
    def daftar_akun(self, role, nama, identitas, password, kelas=None):
        """Mendaftarkan mahasiswa atau dosen baru; akun Admin tidak dapat didaftarkan."""
        role = (role or "").strip().lower()
        nama = (nama or "").strip()
        identitas = (identitas or "").strip().lower()
        password = (password or "").strip()

        if role not in ("mhs", "dosen"):
            return False, "Pendaftaran hanya tersedia untuk mahasiswa dan dosen.", None
        if len(nama) < 2:
            return False, "Nama harus diisi minimal 2 karakter.", None
        if len(password) < 8:
            return False, "Password minimal 8 karakter.", None

        if role == "mhs":
            if not identitas.isdigit() or not (8 <= len(identitas) <= 20):
                return False, "NIM harus berupa 8-20 digit angka.", None
            if kelas not in KELAS:
                return False, "Pilih kelas A sampai E.", None
            username = identitas + "@mhs.unesa.ac.id"
        else:
            if not identitas:
                return False, "Email dosen harus diisi.", None
            if "@" not in identitas:
                identitas += "@dosen.unesa.ac.id"
            if (identitas.count("@") != 1 or
                    not identitas.endswith("@dosen.unesa.ac.id") or
                    not identitas.split("@", 1)[0]):
                return False, "Gunakan email dengan domain @dosen.unesa.ac.id.", None
            username = identitas

        # Email Admin adalah alamat khusus dan tidak boleh dibuat melalui pendaftaran umum.
        if username == AKUN_ADMIN[0] or username.endswith("@kuliahspace.local"):
            return False, "Email khusus Admin tidak dapat digunakan untuk pendaftaran umum.", None
        if username in self.akun:
            return False, "Email/NIM sudah terdaftar. Silakan masuk menggunakan akun tersebut.", None

        password_tersimpan = hash_password(password)
        if role == "mhs":
            akun_baru = Mahasiswa(username, password_tersimpan, nama, kelas)
        else:
            akun_baru = Dosen(username, password_tersimpan, nama)
        self.akun[username] = akun_baru
        self.catat_aktivitas(akun_baru, "Mendaftar akun", f"Pendaftaran akun {role}: {username}")
        return True, "Pendaftaran berhasil. Silakan masuk menggunakan akun baru.", username

    # ---------- riwayat dan notifikasi ----------
    def catat_aktivitas(self, aktor, aktivitas, detail):
        nama_aktor = getattr(aktor, "nama", str(aktor or "Sistem"))
        self.riwayat.append({
            "waktu": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "aktor": nama_aktor,
            "aktivitas": aktivitas,
            "detail": detail,
        })
        self._simpan_semua()

    def tambah_notifikasi(self, username, judul, pesan):
        baru_id = max([int(n.get("id", 0)) for n in self.notifikasi] or [0]) + 1
        self.notifikasi.append({
            "id": str(baru_id), "username": username, "judul": judul,
            "pesan": pesan, "waktu": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "dibaca": "0",
        })
        self._simpan_semua()

    def notifikasi_untuk(self, akun):
        return sorted(
            [n for n in self.notifikasi if n.get("username") == akun.username],
            key=lambda n: n.get("waktu", ""), reverse=True
        )

    def tandai_notifikasi_dibaca(self, id_notifikasi, akun):
        for n in self.notifikasi:
            if n.get("id") == str(id_notifikasi) and n.get("username") == akun.username:
                n["dibaca"] = "1"
                break
        self._simpan_semua()

    def tandai_semua_notifikasi_dibaca(self, akun):
        for n in self.notifikasi:
            if n.get("username") == akun.username:
                n["dibaca"] = "1"
        self._simpan_semua()

    # ---------- pencarian & booking ----------
    def cari_ruang(self, hari, mulai, selesai):
        """Mengembalikan daftar (ruang, status, keterangan)."""
        hasil = []
        for ruang in RUANG:
            status, ket, batal = "Kosong", "", None
            for s in self.sesi:
                if not s.bentrok(hari, mulai, selesai, ruang):
                    continue
                if s.batal:
                    batal = s
                else:
                    status, ket = "Terpakai", f"{s.matkul} - Kelas {s.kelas}"
                    break
            if status == "Kosong":
                for b in self.booking:
                    if b.bentrok(hari, mulai, selesai, ruang):
                        pemesan = self.akun.get(b.username)
                        nama_pemesan = pemesan.nama if pemesan else b.username
                        keterangan = (f"dosen: {nama_pemesan}" if b.kelas == "Dosen"
                                      else f"kelas {b.kelas}")
                        status = "Dibooking"
                        ket = f"{b.keperluan} ({keterangan}; {b.status})"
                        break
            if status == "Kosong" and batal is not None:
                ket = f"Kelas {batal.kelas} - {batal.matkul} batal"
            hasil.append((ruang, status, ket))
        return hasil

    def tambah_booking(self, akun, hari, mulai, durasi_menit, ruang, keperluan):
        if durasi_menit <= 0 or durasi_menit % SKS_MENIT != 0:
            return False, "Durasi harus berupa kelipatan 1 SKS (50 menit)."
        selesai = mulai + durasi_menit
        if mulai < JAM_BUKA or selesai > JAM_TUTUP:
            return False, "Jam harus di antara 07:00 dan 18:00."
        for ruang_i, status, _ in self.cari_ruang(hari, mulai, selesai):
            if ruang_i == ruang and status != "Kosong":
                return False, "Ruang sudah tidak kosong."
        baru_id = max([b.id for b in self.booking], default=0) + 1
        kelas_pemesan = getattr(akun, "kelas", "Dosen") or "Dosen"
        self.booking.append(Booking(
            baru_id, akun.username, kelas_pemesan, hari, mulai, selesai,
            ruang, keperluan or "Belajar kelompok", "menunggu"
        ))
        self.catat_aktivitas(akun, "Mengajukan booking", f"Ruang {ruang}, {HARI[hari]} {jam_str(mulai)}-{jam_str(selesai)}")
        self._simpan_semua()
        return True, f"Permintaan booking {ruang} dikirim dan menunggu persetujuan Admin."

    def booking_milik(self, akun):
        return [b for b in self.booking if b.username == akun.username]

    def semua_booking(self):
        return sorted(self.booking, key=lambda b: b.id, reverse=True)

    def proses_booking(self, id_booking, status, admin):
        if status not in ("disetujui", "ditolak"):
            return False, "Status persetujuan tidak valid."
        for b in self.booking:
            if b.id == id_booking:
                if b.status != "menunggu":
                    return False, "Booking ini sudah diproses sebelumnya."
                b.status = status
                pemilik = self.akun.get(b.username)
                nama_status = "disetujui" if status == "disetujui" else "ditolak"
                judul = "Booking Disetujui" if status == "disetujui" else "Booking Ditolak"
                pesan = (f"Booking ruang {b.ruang} pada {HARI[b.hari]}, {b.jam()} "
                         f"telah {nama_status} oleh Admin.")
                self.tambah_notifikasi(b.username, judul, pesan)
                self.catat_aktivitas(admin, f"Booking {nama_status}",
                                     f"ID {b.id}, pemesan {pemilik.nama if pemilik else b.username}, ruang {b.ruang}")
                self._simpan_semua()
                return True, f"Booking berhasil {nama_status}."
        return False, "Data booking tidak ditemukan."

    def hapus_booking(self, id_booking, aktor=None):
        for b in self.booking:
            if b.id == id_booking and b.status in ("menunggu", "disetujui", "ditolak"):
                b.status = "dibatalkan"
                if aktor is not None:
                    self.catat_aktivitas(aktor, "Membatalkan booking",
                                         f"ID {b.id}, ruang {b.ruang}, {HARI[b.hari]} {b.jam()}")
                self._simpan_semua()
                return True
        return False

    # ---------- jadwal dan kelas ----------
    def jadwal_kelas(self, kelas):
        return sorted([s for s in self.sesi if s.kelas == kelas], key=lambda s: (s.hari, s.mulai))

    def semua_sesi(self):
        return sorted(self.sesi, key=lambda s: (s.hari, s.mulai, s.kelas))

    def dosen_matkul(self, matkul):
        for akun in self.akun.values():
            if isinstance(akun, Dosen) and matkul in akun.matkul:
                return akun.nama
        return "-"

    def _validasi_sesi(self, kelas, matkul, hari, mulai, selesai, ruang, id_dikecualikan=None):
        if kelas not in KELAS or matkul not in MATKUL or ruang not in RUANG:
            return False, "Kelas, mata kuliah, atau ruang tidak valid."
        if not isinstance(hari, int) or not 0 <= hari < len(HARI):
            return False, "Hari tidak valid."
        if mulai < JAM_BUKA or selesai > JAM_TUTUP or selesai <= mulai:
            return False, "Jam kelas harus berada di antara 07:00 dan 18:00."
        for s in self.sesi:
            if s.id == id_dikecualikan:
                continue
            waktu_tumpang_tindih = (s.hari == hari and s.mulai < selesai and s.selesai > mulai and not s.batal)
            if waktu_tumpang_tindih and s.kelas == kelas:
                return False, f"Kelas {kelas} sudah memiliki jadwal lain pada waktu tersebut."
            if s.bentrok(hari, mulai, selesai, ruang) and not s.batal:
                return False, f"Ruang {ruang} sudah digunakan kelas lain pada waktu tersebut."
        return True, ""

    def tambah_sesi(self, kelas, matkul, hari, mulai, selesai, ruang, admin):
        valid, pesan = self._validasi_sesi(kelas, matkul, hari, mulai, selesai, ruang)
        if not valid:
            return False, pesan
        nomor = max([int(str(s.id)[3:]) for s in self.sesi
                     if str(s.id).startswith("ADM") and str(s.id)[3:].isdigit()] or [0]) + 1
        sesi = Sesi(f"ADM{nomor}", kelas, matkul, hari, mulai, selesai, ruang)
        self.sesi.append(sesi)
        self.catat_aktivitas(admin, "Menambahkan kelas",
                             f"{matkul}, kelas {kelas}, {HARI[hari]} {sesi.jam()}, {ruang}")
        self._simpan_semua()
        return True, "Kelas berhasil ditambahkan."

    def edit_sesi(self, id_sesi, kelas, matkul, hari, mulai, selesai, ruang, admin):
        sesi = next((s for s in self.sesi if s.id == id_sesi), None)
        if sesi is None:
            return False, "Kelas tidak ditemukan."
        valid, pesan = self._validasi_sesi(kelas, matkul, hari, mulai, selesai, ruang, id_sesi)
        if not valid:
            return False, pesan
        sesi.kelas, sesi.matkul, sesi.hari = kelas, matkul, hari
        sesi.mulai, sesi.selesai, sesi.ruang = mulai, selesai, ruang
        self.catat_aktivitas(admin, "Mengedit kelas",
                             f"ID {id_sesi}: {matkul}, kelas {kelas}, {HARI[hari]} {sesi.jam()}, {ruang}")
        self._simpan_semua()
        return True, "Data kelas berhasil diperbarui."

    def hapus_sesi(self, id_sesi, admin):
        sesi = next((s for s in self.sesi if s.id == id_sesi), None)
        if sesi is None:
            return False
        detail = f"{sesi.matkul}, kelas {sesi.kelas}, {HARI[sesi.hari]} {sesi.jam()}, {sesi.ruang}"
        self.sesi.remove(sesi)
        self.catat_aktivitas(admin, "Menghapus kelas", detail)
        self._simpan_semua()
        return True

    # ---------- fitur dosen ----------
    def sesi_diampu(self, dosen):
        return sorted([s for s in self.sesi if s.matkul in dosen.matkul],
                      key=lambda s: (s.hari, s.mulai))

    def ubah_status(self, id_sesi, batal, aktor=None):
        for s in self.sesi:
            if s.id == id_sesi:
                if s.batal == bool(batal):
                    return
                s.batal = bool(batal)
                aksi = "Membatalkan kelas" if batal else "Mengaktifkan kembali kelas"
                detail = f"{s.matkul}, kelas {s.kelas}, {HARI[s.hari]} {s.jam()}, {s.ruang}"
                self.catat_aktivitas(aktor or "Dosen", aksi, detail)
                if batal:
                    # Kirim notifikasi hanya kepada mahasiswa kelas yang terdampak.
                    for akun in self.akun.values():
                        if isinstance(akun, Mahasiswa) and akun.kelas == s.kelas:
                            pesan = (f"Kelas {s.matkul} untuk kelas {s.kelas} pada "
                                     f"{HARI[s.hari]}, {s.jam()} di {s.ruang} dibatalkan oleh dosen.")
                            self.tambah_notifikasi(akun.username, "Kelas Dibatalkan", pesan)
                self._simpan_semua()
                return

    def toggle_matkul(self, dosen, matkul):
        if matkul in dosen.matkul:
            dosen.matkul.remove(matkul)
        elif not dosen.bisa_tambah_matkul():
            return False, "Maksimal 3 mata kuliah."
        else:
            for akun in self.akun.values():
                if isinstance(akun, Dosen) and matkul in akun.matkul:
                    akun.matkul.remove(matkul)
            dosen.matkul.append(matkul)
        self._simpan_semua()
        self.catat_aktivitas(dosen, "Mengubah mata kuliah diampu", ", ".join(dosen.matkul))
        return True, ""
