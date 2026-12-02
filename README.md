# AI Motion Studio

Studio video privat untuk mencoba alur *image to video*. Anggota mengunggah gambar, menulis prompt, memilih durasi dan rasio, lalu membuka atau mengunduh hasil dari riwayat. Mode simulasi memakai klip orisinal bertema planet. Isi gambar dan prompt tidak mengubah isi klip contoh.

## Mulai di Windows

Siapkan Python 3.12+ dan FFmpeg dengan encoder H.264 `libx264` di PATH. Buka **Mulai Studio.cmd** dari folder proyek. Pada penggunaan pertama, peluncur memasang dependensi, membuat database, dan menyiapkan enam MP4 contoh. Biarkan jendela peluncur terbuka selama menggunakan studio.

Browser akan membuka formulir untuk membuat admin pertama. Pilih nama pengguna dan kata sandi sendiri. Setelah itu, masuk di [studio lokal](http://127.0.0.1:8765/) dengan nama pengguna atau email. Jika browser tidak terbuka, buka `runtime/buka-studio.html` di komputer server. Tautan penyiapan lokal berlaku 24 jam dan otomatis berhenti berfungsi setelah ada akun. Jalankan ulang peluncur untuk memperbaruinya.

## Menggunakan studio

1. Pilih JPG, PNG, atau WebP hingga 10 MB dan 25 megapiksel. Tulis gerakan kamera atau subjek. Tombol **Simpan** menambahkan prompt ke pustaka pribadi.
2. Pilih 5, 10, atau 15 detik serta rasio lanskap atau potret. Klik **Buat video simulasi**.
3. Setelah selesai, putar hasil atau klik **MP4** untuk mengunduh. Anda bisa menutup tab selama proses berlangsung. Buka **Riwayat generasi** untuk kembali ke hasil.
4. **Gunakan ulang** mengisi editor dengan pengaturan sebelumnya. Setelah thumbnail kedaluwarsa, pilih gambar baru untuk memakai kembali pengaturan.
5. Di **Panel admin → Pengguna**, tambahkan anggota atau admin. Gunakan **Edit** untuk mengganti email, peran, status aktif, atau kata sandi. Pengguna dapat mengganti kata sandinya sendiri di **Pengaturan akun**.

## Teknologi dan penyimpanan

Django 5.2 menangani autentikasi, hash kata sandi, CSRF, sesi server, dan templat. JavaScript biasa menangani editor serta unggahan. Waitress menjalankan aplikasi WSGI. Font Plus Jakarta Sans disertakan bersama lisensi OFL.

| Data | Lokasi dan masa simpan |
| --- | --- |
| Akun, sesi, prompt, preferensi, dan riwayat | SQLite di `runtime/studio.sqlite3`, atau folder volume persisten dari `STUDIO_DATA` |
| Gambar sumber | Dibaca untuk validasi dan thumbnail. Berkas asli dilepas setelah permintaan selesai |
| Thumbnail pribadi | WebP hingga 500 × 500 di database, disajikan melalui endpoint yang memeriksa pemilik. Default satu hari, dapat diatur 1–30 hari untuk generasi baru |
| Video simulasi | Enam berkas bersama di `runtime/samples/`. Setiap generasi merujuk klip yang cocok dengan rasio dan durasinya |
| Kredensial Kling | Dienkripsi dengan Fernet sebelum tersimpan di database. Pada host produksi, kunci enkripsi dan kunci Django harus disuplai oleh secret store |
| Konfigurasi lokal | Kunci pengembangan dibuat saat pertama dijalankan. Seluruh folder runtime bersifat privat, termasuk berkas pembuka admin pertama |

Skema awal ada di [migrasi studio](studio/migrations/0001_initial.py). `Generation` menyimpan UUID, pemilik, kunci idempotensi, provider, prompt, format, status, dan waktu kedaluwarsa thumbnail. Database menolak permintaan ganda dengan pasangan pemilik dan kunci yang sama. `sync_jobs` memulihkan pekerjaan berdasarkan waktu di database, menandainya gagal jika sampel hilang, dan membersihkan thumbnail yang kedaluwarsa. Pembacaan studio juga menyelaraskan status. Riwayat tetap tersedia setelah thumbnail dibersihkan.

## Menjalankan secara manual

Di macOS/Linux, buat lingkungan dan pasang dependensi dari folder proyek.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python scripts/build_samples.py
python manage.py local_studio
```

Di Windows PowerShell, gunakan `.\.venv\Scripts\python.exe` untuk menggantikan `python` setelah lingkungan virtual dibuat. Peluncur lokal menjalankan server dan worker. Gunakan Ctrl+C untuk menghentikannya. Untuk pengujian, jalankan `python manage.py test`.

## Deployment ke host Python

Gunakan satu instance aplikasi dengan volume persisten yang mendukung locking SQLite, serta reverse proxy HTTPS. Batasi akses sistem berkas untuk akun layanan. Arahkan proxy hanya ke proses Waitress di loopback. Proxy harus menimpa header `X-Forwarded-Proto` dan membatasi ukuran unggahan ke 12 MB. Deployment multi-instance membutuhkan database dan penyimpanan bersama.

1. Pasang Python, FFmpeg, dan dependensi di atas. Ekspor variabel dari [.env.example](.env.example) melalui konfigurasi host. Aplikasi membaca environment proses. Tetapkan `STUDIO_PRODUCTION=1`, hostname, dan lokasi volume.
2. Buat `DJANGO_SECRET_KEY` dengan `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`. Buat `STUDIO_ENCRYPTION_KEY` dengan `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. Simpan keduanya di secret store host. Cadangkan kunci enkripsi terpisah dari database.
3. Cadangkan database sebelum upgrade, lalu jalankan perintah berikut dengan environment layanan. Perintah `createsuperuser` diperlukan hanya untuk inisialisasi pertama.

```sh
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python scripts/build_samples.py --output "$STUDIO_DATA/samples"
python manage.py createsuperuser
python manage.py check --deploy
```

4. Jalankan layanan web dan worker di bawah process supervisor dengan auto-restart. Contoh untuk proxy yang mendengarkan pada host yang sama.

```sh
waitress-serve --listen=127.0.0.1:8765 --trusted-proxy=127.0.0.1 --trusted-proxy-headers=x-forwarded-proto --max-request-body-size=12582912 config.wsgi:application
python manage.py sync_jobs --watch
```

Mode produksi mengaktifkan cookie HTTPS serta redirect TLS. Jalankan `python manage.py clearsessions` berkala. Cadangkan SQLite menggunakan mekanisme backup yang konsisten. Uji pemulihan dengan secret store dan volume yang sama. GitHub menyimpan kode dan materi referensi proyek.

## API Kling dan Live Mode

Di **Panel admin → Konfigurasi API**, simpan API key resmi Kling dan model identifier milik akun. Base URL terkunci ke host resmi. Kolom key kosong saat edit akan mempertahankan nilai lama. **Tes koneksi gratis** meminta informasi penggunaan melalui backend. Respons yang disimpan hanya status koneksi. Tombol **Hapus konfigurasi** membersihkan kredensial dan model.

**Live Mode terkunci dalam rilis ini.** Menyimpan kredensial tidak mengaktifkan pembuatan video berbayar. Adapter `studio/providers/kling_tasks.py` menyiapkan pengiriman dan pencarian tugas berdasarkan external ID untuk skema `kling-3.0`. Kontraknya diuji dengan respons tiruan. Untuk rilis live, verifikasi akun/model dan biaya bersama pemilik, sambungkan worker persisten dengan pencatatan ID tugas dan hasil provider, lalu uji satu permintaan dengan persetujuan eksplisit. URL media provider memerlukan penanganan kedaluwarsa pada rilis tersebut. Model lain memerlukan pemeriksaan kapabilitas tersendiri.

[Dokumentasi image-to-video Kling](https://kling.ai/document-api/api/video/3-0-omni/image-to-video) · [Dokumentasi pemeriksaan akun](https://kling.ai/document-api/api/assets/account-usage)

## Status pratinjau dan Git

Branch pengembangan proyek adalah [mvp/initial-simulation](https://github.com/heryanjo/BO---Ai-Studio/tree/mvp/initial-simulation). Pratinjau berjalan lokal. ChatGPT Sites mendukung Worker ES modules, D1, dan R2. Deployment aplikasi Django ini membutuhkan host WSGI dan volume persisten. Referensi UI dan brief asli ada di [folder docs](docs/).
