# Dashboard konten Jagomat

Jadwal, berkas, caption, insight, evaluasi, bank ide, dan iklan dalam satu tempat, di `https://konten.jagomat.id`.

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

Semua ada di `data/` (tidak masuk Git): `konten.db`, `berkas/`, `token-instagram.json` (bila Instagram dipasang), dan
`token-tiktok.json` dan `token-youtube.json` (bila sudah diberi izin).
Cadangan harus memuat basis data dan berkas; bila R2 tersambung, salinannya dibuat otomatis. Selagi server
berjalan, salin basis data dengan `sqlite3 data/konten.db ".backup 'tujuan.db'"`, bukan dengan `cp`.
Jangan mengunggah foto, suara, atau data anak dan orang tua.

Batas unggah: gambar 10 MB, video 50 MB (`KONTEN_MAKS_GAMBAR_MB`, `KONTEN_MAKS_VIDEO_MB`). Berlaku juga untuk `kelola.py impor`.

## Tes

`nice -n 10 python3 -W error -m unittest discover -s tests`

## Memasang

Lihat [docs/PASANG.md](docs/PASANG.md). Benih menunjuk ke berkas di laptop, jadi impor dijalankan di laptop lalu `data/` disalin.

## Sambungan

Cloudflare R2 (salinan berkas dan basis data), YouTube, Instagram, TikTok, dan Meta Ads (hanya membaca). Kunci dipasang
Pemilik di server lewat `rahasia.env`, bukan lewat web: [docs/SAMBUNGAN.md](docs/SAMBUNGAN.md). TikTok juga perlu izin
akun sekali per 180 hari (`kelola.py tiktok`), dan YouTube Analytics sekali (`kelola.py youtube`). Tanpa kunci, semuanya tetap bisa diisi manual. Mencoba di laptop: variabel
yang sama dibaca dari environment saat `server.py` dijalankan.

## Belum ada

Simpan dan lama tonton TikTok (tidak tersedia di API, jadi diisi manual). "Setujui dana" hanya mencatat keputusan
Pemilik; tidak ada iklan yang dibuat atau dijalankan dari sini.
