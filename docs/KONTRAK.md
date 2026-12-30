# Kontrak teknis dashboard konten

Satu proses Python (stdlib saja, 3.12+, tanpa paket pihak ketiga) + SQLite + berkas statis. Kelak satu kontainer
di VPS yang sama dengan tim.jagomat.id. Tahap ini lokal: penyimpanan berkas di disk, R2 dan Meta menyusul.
Alamat kelak: https://konten.jagomat.id (belum dipasang). Tampilan acuan: `docs/desain/mockup.html`. Bahasa kode, pesan, dan komentar: Indonesia.

## Keputusan Pemilik (30 Des 2026)

- Mirroring: satu konten = satu jadwal, tayang di beberapa platform. Status, link, insight per platform.
- YouTube khusus video soal (`soal`). `reels` dan `feed` bawaan ke Instagram + TikTok, tidak ke YouTube.
- Story hanya Instagram, tiap hari, aset sendiri. Facebook ikut Instagram.
- Status hanya: `Draf`, `Terjadwal`, `Sudah tayang`. Tidak ada cek Guru di dashboard.
- Berkas di R2 (bukan Drive). Tanpa combo box; pakai tombol pilihan dan kalender kecil.
- Dana iklan hanya boleh disetujui peran `pemilik`. Token API (Claude) tidak boleh.

## Bentuk data

Platform: `ig` `tt` `yt`. Tanggal `YYYY-MM-DD` (WIB), jam `HH.MM`.

`GET /api/semua` ->
```
{ saya:{nama,peran:"pemilik"|"tim"|"token"}, hari_ini,
  konten:[{id,kode,bentuk:"reels"|"feed"|"soal",judul,tgl|null,jam,caption,pin,tags,catatan,berkas:[B],
           tayang:{ig?:{status,link,caption|null,pin|null,berkas:[B],insight:{...}|null}, tt?:..., yt?:...}}],
  story:[{tgl,jam,tema,catatan,status,link,berkas:[B],insight|null}],        // hanya hari yang tersimpan
  bank:[{id,jenis:"ide"|"ref",judul,catatan,link,bentuk|null,platform|null,asal}],
  iklan:[{id,judul,pesan_ke,format,teks,judul_iklan,tombol,link,berkas:{feed:B|null,tegak:B|null}}],
  kampanye:{nama,tujuan,pesan:[..],dana_harian|null,lama_hari|null,status},
  pengikut:{ig:[{tgl,jumlah}],tt:[..],yt:[..]}, target:{ig:n|null,tt:..,yt:..},
  evaluasi:[{id,dari,sampai,kelompok:"ig"|"tt"|"yt"|"umum",konten_id|null,alasan,ide}] }
B = {id,nama,tipe,ukuran,url:"/berkas/<id>"}
```
`caption`/`pin`/`berkas` di `tayang` yang null/kosong berarti ikut milik konten.
Insight: ig reach view like komen simpan bagi; tt view like komen simpan bagi; yt view like komen tonton(0-100) subs;
story view balas ketuk. Bilangan >= 0 (tonton boleh desimal). Yang kosong tidak disimpan.

## API

Semua perubahan mengembalikan bentuk penuh `/api/semua` terbaru (HTTP 200). Galat: `{galat:"pesan untuk pengguna"}`
dengan 400/401/403/404/409/413/429.

| Metode dan jalur | Isi |
|---|---|
| POST /api/masuk | {nama,sandi} -> 200 {ok:true} + cookie; POST /api/keluar |
| POST /api/konten | {judul,bentuk,platform:[..],tgl|null,jam,caption?,pin?,tags?,catatan?,bank_id?} (bank_id: ide dihapus dari bank) |
| PATCH /api/konten/ID | kolom mana pun dari judul,tgl,jam,caption,pin,tags,catatan,bentuk |
| DELETE /api/konten/ID | arsip (dihapus dari tampilan, tidak dihapus dari DB) |
| PUT /api/konten/ID/tayang/PF | {status?,link?,caption?,pin?}; membuat bila belum ada (status Draf) |
| DELETE /api/konten/ID/tayang/PF | lepas dari platform; ditolak bila tinggal satu atau sudah tayang |
| PUT /api/insight | {jenis:"konten"|"story",ref:id|tgl,platform?,nilai:{..}}; satu baris per tanggal catat, terbaru yang tampil |
| PATCH /api/story/TGL | {jam?,tema?,catatan?,status?,link?}; membuat bila belum ada |
| POST /api/berkas?jenis=konten|story|iklan&ref=..&platform=..&slot=feed|tegak&nama=.. | badan = isi berkas mentah |
| DELETE /api/berkas/ID | lepas berkas |
| GET /berkas/ID (?unduh=1) | isi berkas, wajib masuk, dukung Range |
| POST/PATCH/DELETE /api/bank(/ID) | {jenis,judul,catatan,link,bentuk,platform,asal} |
| POST/PATCH/DELETE /api/iklan(/ID) | kolom iklan |
| PATCH /api/kampanye | {nama?,tujuan?,pesan?} siapa pun yang masuk; {dana_harian,lama_hari,status} hanya pemilik |
| PUT /api/pengikut | {platform,tgl,jumlah} |
| PUT /api/target | {platform,jumlah} hanya pemilik |
| POST/DELETE /api/evaluasi(/ID) | {dari,sampai,kelompok,konten_id,alasan,ide} |
| POST /api/sandi | {lama,baru}: ganti sandi sendiri; sesi lain milik akun itu dicabut |
| GET /api/akun | hanya pemilik -> {akun:[{id,nama,peran,aktif,terakhir_masuk|null}]} |
| POST /api/akun | hanya pemilik; {nama,peran,sandi} -> bentuk GET /api/akun |
| PATCH /api/akun/ID | hanya pemilik; {peran?,aktif?,sandi?} -> bentuk GET /api/akun; ganti sandi, peran, atau nonaktif mencabut semua sesi akun itu |

| PATCH /api/pengaturan | hanya pemilik; sebagian atau seluruh bentuk `pengaturan` di bawah |

`/api/semua` juga memuat `penyimpanan:{terpakai_byte,jumlah}` dan
```
pengaturan:{ bawaan:{reels:{jam,tags},feed:{jam,tags},soal:{jam,tags}}, story_jam,
  tema_story:[{tema,catatan} x7, Senin dulu], profil:{ig,tt,yt} (URL http/https atau ""),
  iklan:{batas_harian, link}, sambungan:{r2:false,instagram:false,tiktok:false,youtube:false,meta:false} (baca saja) }
```
Isi bawaan: jam reels/feed 19.00, soal 16.00, story 12.00; tags reels/feed "#belajarmatematika #anaksd #orangtuasd #temanibelajar",
soal "#soalmatematika #matematikasd #olimpiadematematika"; batas_harian 300000; link https://jagomat.id/daftar?dari=ig;
tema story seperti mockup. Konten, story, dan iklan baru memakai bawaan ini bila kolomnya tidak dikirim; konten lama tidak berubah.
`dana_harian` di atas `batas_harian` ditolak 400. Kunci API TIDAK diterima atau disimpan pada tahap ini.

Akun: sandi 10-200 karakter, nama unik tanpa membedakan huruf besar/kecil. Pemilik aktif terakhir tidak bisa dinonaktifkan atau
diturunkan (409). Token API tidak bisa memakai jalur akun dan sandi (403). Tidak ada pendaftaran umum dan tidak ada reset lewat email:
lupa sandi = Pemilik membuatkan sandi baru.

Platform `yt` pada konten selain `soal` ditolak 400. `Dana disetujui` butuh dana_harian dan lama_hari (400 bila kosong), dan
keduanya terkunci (409) sampai persetujuan dibatalkan.

Status kampanye tahap ini: `Menunggu dana` -> `Dana disetujui` (dan kembali). `Jalan` ditolak 409 sampai Meta tersambung.

## Keamanan

- Sandi: `hashlib.scrypt` + garam acak; token sesi dan token API disimpan sebagai SHA-256.
- Cookie `konten_sesi`: HttpOnly, SameSite=Strict, Path=/, 30 hari, Secure bila KONTEN_HTTPS=1.
- Selain GET: wajib header `X-Konten: 1` dan, bila ada, Origin harus sama dengan Host. Token memakai `Authorization: Bearer`.
- Masuk dibatasi 5 gagal per 15 menit per nama dan per IP (429). Pesan gagal sama untuk nama atau sandi yang salah.
- Unggah: png jpg webp mp4 mov, dicek dari isi awal berkas, maks 500 MB, dialirkan ke disk (tidak dimuat ke memori).
  Nama berkas pengguna hanya disimpan sebagai teks; jalur di disk memakai id acak.
- Semua SQL berparameter. CSP: default-src 'self'; img-src/media-src 'self' blob:; tanpa inline script; nosniff; no-referrer; frame-ancestors 'none'.
- Link dari pengguna hanya http/https.
- Log tidak memuat sandi, token, atau isi badan permintaan.

## Menjalankan

`python3 kelola.py siapkan|akun NAMA --peran pemilik|sandi NAMA|token NAMA|impor benih/planner.json`,
`python3 server.py` (127.0.0.1:8790; KONTEN_DATA, KONTEN_PORT, KONTEN_HOST, KONTEN_HTTPS).
Sandi dibaca dari prompt/stdin, tidak dari argumen.
