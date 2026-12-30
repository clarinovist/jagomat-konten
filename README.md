# Dashboard konten Jagomat

Jadwal, berkas, caption, insight, evaluasi, bank ide, dan iklan dalam satu tempat. Kelak di
`https://konten.jagomat.id`; sekarang baru berjalan di laptop.

Python 3.12+ tanpa paket tambahan, SQLite, dan halaman statis. Rancangan dan API: [docs/KONTRAK.md](docs/KONTRAK.md).
Tampilan acuan: `docs/desain/mockup.html`.

## Membuka di laptop

```
cd ~/Documents/jagomat/konten
python3 kelola.py akun NAMA --peran pemilik   # sekali saja; sandi diketik di prompt, minimal 10 karakter
python3 server.py                             # lalu buka http://127.0.0.1:8790, berhenti dengan Ctrl+C
```

Isi awal dari planner: `python3 kelola.py impor benih/planner.json`. Aman diulang, yang sudah ada dilewati.
Lupa sandi: `python3 kelola.py sandi NAMA`. Akun tim dibuat dari halaman Pengaturan.

## Data

Semua ada di `data/` (tidak masuk Git): `konten.db` dan `berkas/`. Cadangan harus memuat keduanya. Selagi server
berjalan, salin basis data dengan `sqlite3 data/konten.db ".backup 'tujuan.db'"`, bukan dengan `cp`.
Jangan mengunggah foto, suara, atau data anak dan orang tua.

## Tes

`nice -n 10 python3 -W error -m unittest discover -s tests`

## Sebelum dipasang ke server (perlu izin Pemilik)

- nginx: teruskan `Host` asli dan `X-Real-IP`, `client_max_body_size 500m`, `proxy_request_buffering off`, HTTPS.
  Tanpa `Host` asli semua perubahan ditolak 403.
- `KONTEN_HTTPS=1` dan `KONTEN_PROXY=1` (sudah ada di `compose.yaml`).
- Impor dijalankan di laptop, lalu folder `data/` disalin; benih menunjuk ke berkas di laptop.
- Cadangan terjadwal dan uji pemulihan.

## Belum ada

Penyimpanan R2, sambungan Instagram, TikTok, YouTube, dan Meta. "Setujui dana" hanya mencatat keputusan Pemilik;
tidak ada iklan yang berjalan dari sini.
