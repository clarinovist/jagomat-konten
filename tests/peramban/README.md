# Uji peramban

Mencoba frontend di Chrome headless terhadap server asli dengan data sementara (folder tmp, dihapus setelah
selesai). Butuh Node 22+ dan Google Chrome; tanpa paket tambahan. Sandi akun uji dibuat acak tiap kali jalan.

Jalankan satu per satu (masing-masing menyalakan server di port 8797 dan Chrome, lalu mematikannya):

```
nice -n 10 node tests/peramban/uji-halaman.mjs   # semua halaman, rentang, followers, formulir Aturan
nice -n 10 node tests/peramban/uji-konten.mjs    # cek otomatis vs server, jadwal, bank, iklan, evaluasi, penyegaran, peran
nice -n 10 node tests/peramban/uji-jadwal.mjs    # Jadwal padat: batas per hari, dialog isi hari, lipatan, penanda story
nice -n 10 node tests/peramban/uji-lebar.mjs     # lebar 500 dan 360: luapan dan sasaran sentuh
nice -n 10 node tests/peramban/uji-pustaka.mjs   # Pustaka 60 konten: cari, saring, muat lagi, gulir, galat, jendela "sejak"
nice -n 10 node tests/peramban/uji-hasil.mjs     # label hasil, pakai ulang, arsip, teks HTML, gambar kecil (butuh ffmpeg)
```

Lingkungan opsional: `UJI_PORT`, `UJI_PORT_CDP`, `CHROME` (lokasi Chrome), `UJI_FOTO` (folder tangkapan layar,
hanya `uji-lebar.mjs`).

Lebar 360 memakai emulasi viewport, bukan iframe: server menolak dibingkai (`frame-ancestors 'none'`).
