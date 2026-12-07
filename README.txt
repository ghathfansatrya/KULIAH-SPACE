KULIAH SPACE - CAMPUS MANAGEMENT SYSTEM
Versi pengembangan: Admin, pendaftaran akun, persetujuan booking, pengelolaan kelas, riwayat, dan notifikasi

1. CARA MENJALANKAN
- Ekstrak folder KULIAH_SPACE dari ZIP.
- Pastikan Python 3 sudah terpasang di Windows.
- Jalankan file run.bat, atau buka terminal pada folder ini lalu jalankan:
    python main.py
- Aplikasi menggunakan Tkinter dan library bawaan Python. Tidak perlu pip install.

2. AKUN ADMIN KHUSUS
  Email    : admin@kuliahspace.local
  Password : Admin@123
  Pada halaman login, klik "Masuk sebagai admin" di bagian bawah kartu login.
  Email harus menggunakan alamat khusus di atas (atau ketik "admin").

  Pendaftaran umum tidak menyediakan role Admin. Email tersebut hanya digunakan
  untuk masuk ke dashboard administrator.

3. PENDAFTARAN AKUN BARU
Pada halaman Login, tekan tombol "Daftar Akun Mahasiswa / Dosen".

MAHASISWA BARU
- Pilih jenis akun Mahasiswa.
- Isi nama lengkap, NIM 8-20 digit, kelas A-E, dan password minimal 8 karakter.
- Email login dibuat otomatis dengan format: NIM@mhs.unesa.ac.id.

DOSEN BARU
- Pilih jenis akun Dosen.
- Isi nama lengkap dan email berdomain @dosen.unesa.ac.id.
- Boleh mengisi nama email saja; domain @dosen.unesa.ac.id akan ditambahkan otomatis.
- Password minimal 8 karakter.
- Setelah login, dosen dapat memilih mata kuliah yang diampu melalui menu Mata Kuliah.

Setelah pendaftaran berhasil, aplikasi langsung kembali ke halaman Login dan mengisi email
akun yang baru dibuat. Akun tersimpan di data/akun.csv dan dapat digunakan kembali
setelah aplikasi ditutup dan dibuka ulang. Email/NIM yang sudah terdaftar tidak dapat
didaftarkan dua kali.

4. AKUN
Tidak ada akun mahasiswa/dosen bawaan. Semua akun dibuat lewat tombol Daftar.
Akun admin satu-satunya yang tersedia sejak awal.

5. FITUR APLIKASI
ADMIN
- ACC Booking: menyetujui atau menolak permintaan booking.
- Kelola Kelas: menambah, mengedit, dan menghapus jadwal kelas.
- Riwayat Aktivitas: melihat aktivitas penting di dalam aplikasi.

MAHASISWA
- Melihat jadwal kelas dan mencari ruang kosong.
- Booking ruang dan melihat status permintaannya.
- Menerima notifikasi hasil persetujuan/penolakan booking.
- Menerima notifikasi saat kelas sesuai kelasnya dibatalkan dosen.
- Menandai notifikasi sudah dibaca, satu per satu atau sekaligus.

DOSEN
- Melihat jadwal mengajar dan status ruang.
- Membatalkan atau mengaktifkan kelas yang diampu.
- Memilih maksimal 3 mata kuliah yang diampu.
- Saat dosen membatalkan kelas, mahasiswa di kelas tersebut menerima notifikasi.

6. PENYIMPANAN DATA CSV
Pada pertama kali dijalankan, aplikasi membuat folder data secara otomatis.
File yang digunakan:
- data/akun.csv
- data/jadwal.csv
- data/booking.csv
- data/dosen_matkul.csv
- data/riwayat_aktivitas.csv
- data/notifikasi.csv

Password di akun.csv disimpan sebagai hash PBKDF2-HMAC-SHA256 dengan salt acak,
bukan sebagai password teks biasa. Data CSV diperbarui saat ada perubahan.
Booking baru memiliki status Menunggu sampai Admin menyetujuinya atau menolaknya.
Booking versi lama yang belum memiliki kolom status dipertahankan sebagai Disetujui.

7. CATATAN
- Simpan folder data agar akun, jadwal, booking, notifikasi, dan riwayat tidak hilang.
- Untuk mengatur ulang data demo, tutup aplikasi lalu hapus folder data. Saat
  aplikasi dijalankan kembali, data contoh akan dibuat ulang.
- Pendaftaran pada proyek desktop ini belum memakai verifikasi email kampus. Karena
  itu, aplikasi ditujukan untuk demonstrasi lokal/proyek kuliah, bukan autentikasi
  produksi atau sistem resmi kampus.

8. TAMPILAN
- Antarmuka memakai Tkinter murni (tanpa library tambahan): sidebar dengan ikon garis, kartu statistik,
  tabel data, grid ruang yang menyesuaikan lebar jendela, dan jadwal mingguan berwarna per mata kuliah.
- Font utama Segoe UI (bawaan Windows). Warna status: hijau = Kosong, merah = Terpakai, kuning = Dibooking.
