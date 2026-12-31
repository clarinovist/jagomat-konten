# Memasang ke server

Server `biznet-sekolahdesain`, folder `/opt/konten` (`compose.yaml`, `.env`, `data/`), nginx host di depannya.
Memasang perlu izin Pemilik. Push ke `main` hanya menguji dan membangun image.

Sesudah `rahasia.env` ada (milik root, mode 600), semua perintah `docker compose` di folder ini harus memakai `sudo`.
`compose.yaml` memakai `env_file` dengan `required: false`, jadi butuh Docker Compose 2.24 atau lebih baru
(`docker compose version`).

## Rilis baru

1. Tunggu workflow "Tes dan image" lulus, lalu catat digest di ringkasannya (`ghcr.io/clarinovist/jagomat-konten@sha256:...`).
2. Cadangkan `data/` (di bawah), salin `compose.yaml` bila berubah.
3. Ganti `KONTEN_IMAGE` di `/opt/konten/.env`, lalu `docker compose pull && docker compose up -d`.
4. Cek `docker compose ps` (healthy) dan buka situsnya. Mundur = kembalikan digest lama lalu `up -d`.

## Alamat dan HTTPS

DNS: `konten` A `103.150.101.11`, **DNS only**. Lewat proxy Cloudflare, unggahan di atas 100 MB ditolak.
Sertifikat: `certbot certonly --webroot -w /var/www/acme -d konten.jagomat.id`. Vhost: [nginx.conf](nginx.conf).

## Akun

`ssh -t biznet-sekolahdesain "docker exec -it jagomat-konten python3 kelola.py akun NAMA --peran pemilik"`
Sandi diketik di prompt. Lupa sandi: ganti `akun NAMA --peran pemilik` dengan `sandi NAMA`.

## Batas unggah

Bawaan: gambar 10 MB, video 50 MB. Mengubahnya: tambahkan `KONTEN_MAKS_GAMBAR_MB` atau `KONTEN_MAKS_VIDEO_MB` di
`environment` pada `compose.yaml`. `client_max_body_size` jalur unggah di vhost harus sedikit di atas batas terbesar
(sekarang `55m`). Rilis yang membawa batas ini perlu vhost di server diperbarui juga: salin [nginx.conf](nginx.conf),
lalu `sudo nginx -t && sudo systemctl reload nginx`.

## Cadangan

Harus memuat `konten.db` dan `berkas/`. Selagi aplikasi berjalan, basis data jangan disalin dengan `cp`. Host tidak punya
`sqlite3`, jadi buat salinannya dari dalam kontainer:

```
docker exec jagomat-konten python3 -c "import sqlite3; sqlite3.connect('/data/konten.db').execute(\"VACUUM INTO '/data/cadangan.db'\")"
```

Pindahkan `data/cadangan.db` dan `data/berkas/` ke luar server, lalu hapus `data/cadangan.db`.
`data/token-instagram.json` tidak perlu dicadangkan (rahasia, dan dibuat lagi dari `rahasia.env`).
`data/token-tiktok.json` juga tidak perlu (rahasia); bila hilang, beri izin lagi dengan
`sudo docker compose exec konten python3 kelola.py tiktok`. Begitu juga `data/token-youtube.json`, dengan
`kelola.py youtube`.

Bila R2 sudah tersambung, ini berjalan sendiri: tiap berkas disalin ke `berkas/<kunci>` segera sesudah diunggah, dan
basis data disalin tiap hari ke `db/konten-YYYY-MM-DD.db` (30 terakhir disimpan). Selagi R2 belum tersambung, cadangan
otomatis tidak ada.

## Kunci sambungan

Cara memasang dan mendapatkan tiap kunci: [SAMBUNGAN.md](SAMBUNGAN.md).

- `/opt/konten/rahasia.env`: mode 600 milik root. Jangan digabung ke `.env`. Cek: `stat -c '%a %U' rahasia.env`.
- Nilai environment kontainer terlihat oleh siapa pun yang boleh memakai Docker (`docker inspect`). Jangan menyalin
  keluaran `docker inspect` atau `docker compose config` ke chat atau log.

## Memulihkan dari R2

1. Ambil cadangan basis data terbaru dari bucket (`db/konten-YYYY-MM-DD.db`) lewat dashboard Cloudflare.
2. `sudo docker compose stop`. Simpan dulu `data/konten.db*` yang lama di tempat lain, lalu taruh cadangan itu sebagai
   `data/konten.db` (tanpa `konten.db-wal` dan `konten.db-shm`), pemilik `10026:10026`.
3. `sudo docker compose up -d`. Berkas yang tidak ada di disk diambil sendiri dari R2 saat pertama dibuka. Untuk
   mengambil semuanya sekaligus, salin isi `berkas/` di bucket ke `data/berkas/` dengan klien S3 (mis. rclone).

## Mundur dari skema versi 2

Image lama menolak basis data versi 2 (`versi 2 lebih baru dari aplikasi ini`). Versi 2 hanya menambah dua tabel
(status sambungan dan antrean hapus R2), jadi bisa diturunkan tanpa kehilangan isi:

```
sudo docker compose stop
sudo docker compose run --rm konten python3 -c "import sqlite3; c = sqlite3.connect('/data/konten.db'); c.executescript('DROP TABLE sambungan; DROP TABLE r2_hapus; PRAGMA user_version = 1;'); c.close()"
```

Lalu kembalikan digest lama di `.env` dan `sudo docker compose up -d`. Cadangkan `data/` dulu. Alternatifnya
mengembalikan cadangan sebelum rilis, tetapi perubahan sesudahnya hilang.
