# Memasang ke server

Server `biznet-sekolahdesain`, folder `/opt/konten` (`compose.yaml`, `.env`, `data/`), nginx host di depannya.
Memasang perlu izin Pemilik. Push ke `main` hanya menguji dan membangun image.

## Rilis baru

1. Tunggu workflow "Tes dan image" lulus, lalu catat digest di ringkasannya (`ghcr.io/clarinovist/jagomat-konten@sha256:...`).
2. Cadangkan `data/` (di bawah), salin `compose.yaml` bila berubah.
3. Ganti `KONTEN_IMAGE` di `/opt/konten/.env`, lalu `docker compose pull && docker compose up -d`.
4. Cek `docker compose ps` (healthy) dan buka situsnya. Mundur = kembalikan digest lama lalu `up -d`.

## Alamat dan HTTPS

DNS: `konten` A `103.150.101.11`, **DNS only**. Lewat proxy Cloudflare, unggahan di atas 100 MB ditolak.
Sertifikat: `certbot certonly --webroot -w /var/www/html -d konten.jagomat.id`. Vhost: [nginx.conf](nginx.conf).

## Akun

`ssh -t biznet-sekolahdesain "docker exec -it jagomat-konten python3 kelola.py akun NAMA --peran pemilik"`
Sandi diketik di prompt. Lupa sandi: ganti `akun NAMA --peran pemilik` dengan `sandi NAMA`.

## Cadangan

Harus memuat `konten.db` dan `berkas/`. Basis data disalin dengan `sqlite3 ... ".backup"`, bukan `cp`.
Cadangan terjadwal belum ada.
