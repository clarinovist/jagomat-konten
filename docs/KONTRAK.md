# Kontrak teknis dashboard konten

Satu proses Python (stdlib saja, 3.12+, tanpa paket pihak ketiga) + SQLite + berkas statis. Kelak satu kontainer
di VPS yang sama dengan tim.jagomat.id. Berkas utama di disk; R2 menyimpan salinannya. Alamat: https://konten.jagomat.id. Tampilan acuan: `docs/desain/mockup.html`. Bahasa kode, pesan, dan komentar: Indonesia.

## Keputusan Pemilik (30 Des 2026)

- Mirroring: satu konten = satu jadwal, tayang di beberapa platform. Status, link, insight per platform.
- YouTube khusus video soal (`soal`). `reels` dan `feed` bawaan ke Instagram + TikTok, tidak ke YouTube.
- Story hanya Instagram, tiap hari, aset sendiri. Facebook ikut Instagram.
- Status hanya: `Draf`, `Terjadwal`, `Sudah tayang`. Tidak ada cek Guru di dashboard.
- Berkas di R2 (bukan Drive). Tanpa combo box; pakai tombol pilihan dan kalender kecil.
- Aturan kerja disebar di tiap fitur dan boleh diubah tim. Terpusat hanya akun, tim, dan sambungan API.
- Rentang waktu Home dan Evaluasi bisa dipilih: 1 minggu, 2 minggu, 1 bulan, 3 bulan, atau tanggal bebas.
- Bank punya tab ketiga, Pustaka: semua konten kita untuk dicari, dilihat hasilnya, dan dipakai ulang. Isinya kelak ratusan.
- Label hasil otomatis: `Winning`, `Tidak winning`, `Belum dinilai`. Tidak bisa diganti manual. Hasil per kelompok ada di Evaluasi.
- Video soal dikelompokkan per lomba (SASMO, OSN).
- Dana iklan hanya boleh disetujui peran `pemilik`. Token API (Claude) tidak boleh.

## Bentuk data

Platform: `ig` `tt` `yt`. Tanggal `YYYY-MM-DD` (WIB), jam `HH.MM`.

`GET /api/semua` ->
```
{ saya:{nama,peran:"pemilik"|"tim"|"token"}, hari_ini, sejak,
  konten:[{id,kode,bentuk:"reels"|"feed"|"soal",judul,tgl|null,jam,caption,pin,tags,catatan,kelompok,berkas:[B],
           label:LABEL|null, dari:{id,kode,tgl|null}|null, ulang:[{id,kode,tgl|null}],
           tayang:{ig?:{status,link,caption|null,pin|null,berkas:[B],insight:{...}|null,insight_api:{kolom:tgl},alasan:""|teks,hasil:H|null}, tt?:..., yt?:...}}],
  story:[{tgl,jam,tema,catatan,status,link,berkas:[B],insight|null,insight_api}],        // hanya hari yang tersimpan
  bank:[{id,jenis:"ide"|"ref",judul,catatan,link,bentuk|null,platform|null,asal,kelompok:""|teks,dibuat:"YYYY-MM-DD"}],
  iklan:[{id,judul,pesan_ke,format,teks,judul_iklan,tombol,link,berkas:{feed:B|null,tegak:B|null}}],
  kampanye:{nama,tujuan,pesan:[..],dana_harian|null,lama_hari|null,status},
  pengikut:{ig:[{tgl,jumlah}],tt:[..],yt:[..]},
  evaluasi:[{id,dari,sampai,kelompok:"ig"|"tt"|"yt"|"umum",konten_id|null,alasan,ide}] }
B = {id,nama,tipe,ukuran,url:"/berkas/<id>",mini:"/berkas/<id>/mini"|null}
H = {label:LABEL, sebab:""|teks, nilai:angka|null, kali:angka|null, pembanding:bilangan}
LABEL = "Winning"|"Tidak winning"|"Belum dinilai"
```
`dari` = konten asal bila dipakai ulang; `ulang` = konten yang dibuat darinya.

**Jendela waktu.** Semua jalur yang mengembalikan bentuk penuh menerima query `?sejak=YYYY-MM-DD` (bawaan: hari_ini - 200 hari;
bentuk salah 400) dan mengembalikan nilai yang dipakai di `sejak`. `konten` hanya memuat yang `tgl`-nya null, `tgl >= sejak`, atau belum
tayang di semua platformnya; `story` hanya `tgl >= sejak`. Tampilan mundur sendiri bila rentang, kalender, atau konten yang dibuka lebih
lama. Rata-rata pembanding selalu dihitung dari SEMUA konten, bukan dari jendela.
`caption`/`pin`/`berkas` di `tayang` yang null/kosong berarti ikut milik konten.
Insight: ig reach view like komen simpan bagi; tt view like komen simpan bagi; yt view like komen tonton(0-100) subs;
story view balas ketuk. Bilangan >= 0 (tonton boleh desimal). Yang kosong tidak disimpan.
`insight_api` = kolom yang angkanya dari API beserta tanggal ambilnya. Kolom itu terkunci untuk semua peran: nilai lain ditolak 409, yang tidak
dikirim tetap. Insight konten hanya diterima bila status platformnya `Sudah tayang` (409). Tandanya disimpan di kunci `api` dalam `insight.nilai`.

## Label hasil (dihitung server, satu-satunya sumber)

`hasil` null bila status platform bukan `Sudah tayang`. Memakai insight tercatat terakhir. `Belum dinilai` dengan `sebab`, diperiksa berurutan:
insight kosong; insight dicatat sebelum `tgl + evaluasi.baca_hari` (tgl null = lewati syarat ini; sebab menyebut tanggal mulai dinilai);
`view` < `min_tayangan`; angka untuk ukuran aktif belum lengkap (mis. reach kosong atau 0); tidak ada konten lain di platform itu yang
lolos syarat yang sama, atau rata-ratanya 0. Selain itu `kali` = nilai / rata-rata nilai konten LAIN yang lolos di platform itu, dibulatkan
2 desimal, dan `Winning` bila `kali >= evaluasi.kali`. Konten arsip yang pernah tayang tetap ikut dihitung. Ukuran: ig `bagi` =
(simpan+bagi)/reach*100, tt `bagi` = (simpan+bagi)/view*100, `like` memakai penyebut yang sama, `view`, `tonton`, `subs` apa adanya; simpan dan
bagi boleh salah satu kosong, tidak keduanya. `label` konten: `Winning` bila ada satu platform Winning; kalau tidak, `Tidak winning` bila ada;
kalau tidak, `Belum dinilai` bila semua platformnya sudah tayang; selain itu null.

`tayang.alasan` = jawaban "Kenapa hasilnya begini?", ditulis Claude atau tim. Tabel `evaluasi` tetap untuk ide lanjutan dan catatan umum.

## Aturan per fitur

`/api/semua` memuat `aturan`, `aturan_diubah:{FITUR:{oleh,kapan}|null}`, `sambungan:{r2,instagram,tiktok,youtube,analitik,meta}` (boolean saja:
true bila tersambung; lihat bagian Sambungan), dan `penyimpanan:{terpakai_byte,jumlah}`. Hari = 0 (Senin) sampai 6 (Minggu). Nilai di bawah adalah bawaan.
```
aturan:{
 home:{rentang:30 (7|14|30|90), target:{ig:null,tt:null,yt:null}, profil:{ig:"",tt:"",yt:""}, catat_hari:0},
 jadwal:{bentuk:{reels:{jam:"19.00",tags:UMUM,hari:[1]},feed:{jam:"19.00",tags:UMUM,hari:[3]},soal:{jam:"16.00",tags:SOAL,hari:[2]}},
   maks_per_hari:1 (1-10), ingat_draf:5 (0-30), syarat:{berkas:true,caption:true,pin:false,link:false}, maks_hashtag:5 (0-30),
   kata_dihindari:["pasti","dijamin","menjamin","mendiagnosis lengkap","menemukan semua kelemahan","ditinjau Guru"],
   pengingat:["Nyalakan label AI bila tokohnya buatan AI","Tidak ada nama, foto, atau nilai anak asli",
              "Tulis (Percakapan rekaan) bila isi chat-nya dibuat sendiri"]},
 story:{jam:"12.00", hari:[0,1,2,3,4,5,6], ingat_aset:3 (0-30), tema:[{tema,catatan} x7]},
 evaluasi:{ukuran:{ig:"bagi",tt:"bagi",yt:"tonton"}, kali:1.5 (1-10), min_tayangan:500, min_konten:5 (1-100), baca_hari:7 (0-60),
   hari:0, tawarkan_iklan:true},
 bank:{kelompok:["Guru menjawab","Drama belajar","Komedi grup WA","Soal tebak","SASMO","OSN"], stok:8 (0-1000), basi_hari:60 (1-365),
   jeda_ulang:60 (1-365),
   ide_wajib_catatan:false, ref_wajib_link:true, pengingat:"Tiru polanya, bukan gambar, musik, atau kalimatnya."},
 iklan:{batas_harian:300000, link:"https://jagomat.id/daftar?dari=ig", tombol:"Daftar", pembeda:"pesan" (pesan|visual|judul),
   lama_min:3 (1-30), kreatif_min:3 (0-20), target_biaya:25000, tinjau_biaya:75000} }
```
Ukuran: ig `bagi` (simpan+bagi per reach) `like` (per reach) `view`; tt `bagi` (per view) `like` (per view) `view`; yt `tonton` `subs` `view`.
Siapa pun yang masuk (termasuk token) boleh mengubah, kecuali `iklan.batas_harian`: hanya pemilik (403). Kunci asing ditolak 400.
Daftar diganti utuh, objek digabung per kunci. `oleh` = nama akun atau token.

Ditegakkan server:
- Konten, story, dan iklan baru memakai jam, tags, tema, link, dan tombol dari aturan bila kolomnya tidak dikirim. Yang lama tidak berubah.
- PUT tayang dengan status `Terjadwal` (dari status lain) ditolak 400 bila syarat aktif tidak terpenuhi: berkas (milik platform atau konten),
  caption, pin, jumlah hashtag > maks_hashtag, atau caption/pin memuat kata_dihindari (kata utuh, tanpa beda huruf besar/kecil).
  Caption/pin yang ikut dikirim dalam permintaan yang sama dihitung. Pesan menyebut semua yang kurang. Status `Sudah tayang` hanya
  menuntut link bila syarat.link aktif, karena yang sudah tayang adalah kenyataan. Impor tidak terkena syarat.
- Bank: `catatan` wajib untuk ide baru bila ide_wajib_catatan; `link` wajib untuk referensi baru bila ref_wajib_link.
- Persetujuan dana baru: dana_harian <= batas_harian, lama_hari >= lama_min, dan jumlah iklan yang feed serta tegaknya lengkap >= kreatif_min.

Sisanya (kepadatan, hari tayang, pengingat, peringkat, stok, target biaya) hanya mengingatkan dan dihitung di tampilan.

## API

Semua perubahan mengembalikan bentuk penuh `/api/semua` terbaru (HTTP 200). Galat: `{galat:"pesan untuk pengguna"}`
dengan 400/401/403/404/409/413/429.

| Metode dan jalur | Isi |
|---|---|
| POST /api/masuk | {nama,sandi} -> 200 {ok:true} + cookie; POST /api/keluar |
| POST /api/konten | {judul,bentuk,platform:[..],tgl|null,jam,caption?,pin?,tags?,catatan?,kelompok?,bank_id?} (bank_id: ide dihapus dari bank; kelompoknya dipakai bila kelompok tidak dikirim) |
| GET /api/konten/ID | {id,tgl|null,arsip:bool}; untuk membuka konten di luar jendela |
| PATCH /api/konten/ID | kolom mana pun dari judul,tgl,jam,caption,pin,tags,catatan,bentuk,kelompok |
| POST /api/konten/ID/ulang | {judul?,bentuk?,platform?:[..],tgl|null,jam?,kelompok?}: konten baru berstatus Draf dari konten lama (boleh yang diarsipkan). Caption, pin, tags, dan berkas (umum serta khusus platform yang ikut) disalin; link, insight, alasan tidak. Berkas fisik dipakai bersama. Yang tidak dikirim mengikuti konten lama, kecuali jam dari aturan. `dari` mengarah ke konten lama. Hanya untuk yang sudah tayang (minimal satu platform) atau diarsipkan, selain itu 409 |
| POST /api/konten/ID/kembalikan | keluarkan dari arsip |
| DELETE /api/konten/ID | arsip (dihapus dari tampilan, tidak dihapus dari DB) |
| PUT /api/konten/ID/tayang/PF | {status?,link?,caption?,pin?,alasan?} (alasan maks 2000); membuat bila belum ada (status Draf) |
| DELETE /api/konten/ID/tayang/PF | lepas dari platform; ditolak bila tinggal satu atau sudah tayang |
| PUT /api/insight | {jenis:"konten"|"story",ref:id|tgl,platform?,nilai:{..}}; satu baris per tanggal catat, terbaru yang tampil |
| PATCH /api/story/TGL | {jam?,tema?,catatan?,status?,link?}; membuat bila belum ada |
| POST /api/berkas?jenis=konten|story|iklan&ref=..&platform=..&slot=feed|tegak&nama=.. | badan = isi berkas mentah |
| DELETE /api/berkas/ID | lepas berkas |
| GET /berkas/ID (?unduh=1) | isi berkas, wajib masuk, dukung Range |
| POST /api/berkas/ID/mini | badan mentah JPEG/WEBP/PNG maks 300 KB, dicek dari isi awal -> {ok:true}. Dibuat peramban. Terikat ke berkas fisik, jadi salinan pakai ulang ikut memakainya; ikut terhapus bersama berkas fisiknya. Mengganti yang lama |
| GET /berkas/ID/mini | gambar kecil, wajib masuk |
| GET /api/pustaka | lihat bagian Pustaka |
| POST/PATCH/DELETE /api/bank(/ID) | {jenis,judul,catatan,link,bentuk,platform,asal,kelompok} |
| POST/PATCH/DELETE /api/iklan(/ID) | kolom iklan |
| PATCH /api/kampanye | {nama?,tujuan?,pesan?} siapa pun yang masuk; {dana_harian,lama_hari,status} hanya pemilik |
| PUT /api/pengikut | {platform,tgl,jumlah} |
| POST/DELETE /api/evaluasi(/ID) | {dari,sampai,kelompok,konten_id,alasan,ide} |
| POST /api/sandi | {lama,baru}: ganti sandi sendiri; sesi lain milik akun itu dicabut |
| GET /api/akun | hanya pemilik -> {akun:[{id,nama,peran,aktif,terakhir_masuk|null}]} |
| POST /api/akun | hanya pemilik; {nama,peran,sandi} -> bentuk GET /api/akun |
| PATCH /api/akun/ID | hanya pemilik; {peran?,aktif?,sandi?} -> bentuk GET /api/akun; ganti sandi, peran, atau nonaktif mencabut semua sesi akun itu |

| GET /api/sambungan | hanya pemilik lewat sesi -> {sambungan:{..}} (bagian Sambungan) |
| POST /api/sambungan/NAMA/ambil | hanya pemilik lewat sesi; NAMA = r2, youtube, analitik, instagram, tiktok, meta; 409 bila kuncinya belum terpasang -> bentuk GET /api/sambungan |
| PATCH /api/aturan/FITUR | FITUR = home, jadwal, story, evaluasi, bank, iklan. Sebagian atau seluruh bentuk fitur itu |
| DELETE /api/aturan/FITUR | kembali ke bawaan (bagian khusus pemilik hanya ikut kembali bila yang meminta pemilik) |

### Sambungan

Kunci hanya dari environment, dibaca sekali saat server mulai; tidak ada jalur web untuk mengisi, membaca, atau menghapusnya.
Variabel: `KONTEN_R2_ID_AKUN`, `KONTEN_R2_BUCKET` (bawaan jagomat-konten), `KONTEN_R2_ID_KUNCI`, `KONTEN_R2_RAHASIA`,
`KONTEN_YT_KUNCI`, `KONTEN_YT_KANAL`, `KONTEN_YA_ID`, `KONTEN_YA_RAHASIA`, `KONTEN_IG_TOKEN`, `KONTEN_TT_KUNCI`, `KONTEN_TT_RAHASIA`, `KONTEN_META_TOKEN`,
`KONTEN_META_AKUN`.

```
sambungan:{ r2|instagram|tiktok|youtube|analitik|meta:
              {status, sedang:bool, identitas, berhasil:waktu|null, galat:""|teks, peringatan:""|teks} }
status = "belum" (kosong) | "tidak_lengkap" (sebagian atau bentuk salah) | "menunggu" (belum ada panggilan berhasil sejak server mulai)
         | "tersambung" | "ditolak"
r2 juga: salinan:{tersalin,total,cadangan:"YYYY-MM-DD"|null};  meta juga: iklan:{biaya,tayangan,jangkauan,klik}|null, mata_uang
```

`galat` dan `peringatan` adalah pesan tetap; jawaban mentah layanan, URL, dan kunci tidak disimpan atau dicatat.

Tarikan: satu utas latar tiap 6 jam (pertama beberapa detik sesudah server mulai), ditambah salinan R2 segera sesudah unggah.
"Ambil sekarang" menunggu maksimal 20 detik, sisanya diteruskan di belakang (`sedang` true). Host tetap di kode, hanya HTTPS,
tanpa mengikuti pengalihan, dengan batas waktu dan ukuran jawaban.

- **Sasaran insight:** konten tidak diarsipkan, status `Sudah tayang`, link cocok, `tgl` dalam 90 hari (YouTube dan TikTok:
  semua umur).
- **Penggabungan:** hanya angka yang didapat yang menimpa nilai terakhir; kosong tidak menimpa, dan 0 tidak menimpa angka > 0.
  Kolom manual (ig story ketuk, tt simpan) tetap. Berlaku juga untuk pengikut.
- **YouTube:** view, like, komen, dan followers yt (dibulatkan YouTube). Video publik di daftar unggahan kanal yang belum
  ditautkan di konten mana pun (termasuk draf dan arsip) dibuat menjadi konten `soal` berstatus `Sudah tayang`, bertanggal
  terbit WIB, dengan catatan "Diambil otomatis dari YouTube.". Selama catatan itu tidak diubah, konten tersebut diarsipkan
  begitu video yang sama ditautkan di konten lain yang sudah tayang (lihat **Salinan otomatis**). Yang diarsipkan tidak
  dibuat ulang.
- **YouTube Analytics (`analitik`):** tonton (averageViewPercentage, 1 desimal, bisa di atas 100 dan tidak dipotong) dan subs
  (subscribersGained) sepanjang umur video, satu panggilan per video, untuk semua video yang sudah tayang. Izin diberikan
  lewat `kelola.py youtube` (state acak, kedua scope wajib, akunnya harus punya kanal). Refresh token di
  `data/token-youtube.json` (0600, tidak disalin ke R2) bersama SHA-256 client ID; client ID diganti = dianggap belum ada
  izin. Video tanpa data dilewati; bila semuanya tanpa data, `galat` = "Belum ada angka dari YouTube Analytics...".
- **Postingan Instagram:** Reels menjadi `reels`, foto dan carousel menjadi `feed`, 90 hari terakhir, dengan caption asli dan judul
  dari baris pertamanya. Aturan link, arsip, dan salinannya sama dengan YouTube; catatannya "Diambil otomatis dari Instagram.".
- **Instagram:** reach, view, like, komen, simpan, bagi, followers ig, story view dan balas untuk hari ini. Metrik yang ditolak
  dilewati satu per satu. Token berawalan `EAA` (login terpadu) memakai `graph.facebook.com` dan tidak diperpanjang. Token lain diperpanjang bila lebih dari 7 hari; hasilnya di `data/token-instagram.json` (0600) bersama SHA-256
  token env asalnya, dan diabaikan bila token env diganti.
- **TikTok:** izin akun diberikan lewat `kelola.py tiktok` (state acak, ketiga scope wajib). Token di
  `data/token-tiktok.json` (0600, tidak disalin ke R2) bersama SHA-256 client key; client key diganti = dianggap belum ada izin.
  Token akses dipakai bila masih berlaku lebih dari 5 menit; kalau tidak, disegarkan dan **disimpan dulu** sebelum dipakai.
  Tanpa izin, `galat` = "Izin akun TikTok belum diberikan..." dan status tetap `menunggu`. Sisa izin 14 hari atau kurang
  memberi `peringatan` berisi tanggal habisnya (WIB). Diambil: followers tt, semua video publik (20 per halaman, maks 50
  halaman; halaman pertama gagal = tarikan gagal, halaman berikutnya gagal = yang sudah didapat dicatat), lalu view, like,
  komen, bagi untuk semua umur. Simpan tetap manual. Video menjadi `reels`, foto geser menjadi `feed`; catatannya
  "Diambil otomatis dari TikTok.". Link yang dikenali hanya `tiktok.com/@akun/(video|photo)/ID`; link tidak pernah dipanggil.
  Video ber-ID dan waktu sah yang `share_url`-nya tidak terbaca tidak dicatat sebagai konten; sisanya tetap dicatat dan
  `galat` = "Jawaban layanan tidak terbaca." (galat halaman didahulukan).
  Tarikan berkala menjalankan TikTok sesudah Instagram.
- **Penggabungan caption** (Instagram dan TikTok, bukan video `soal`): postingan yang belum ditautkan di mana pun dicocokkan
  ke konten ber-`tgl` dalam 3 hari dari waktu terbit, sudah `Sudah tayang` berlink di platform lain, dan link platform ini
  kosong atau tidak terurai. Caption umum atau khusus dibandingkan tanpa tagar, spasi digabung, tanpa beda huruf besar/kecil:
  cocok bila minimal 25 huruf pertamanya sama; ujungnya boleh berbeda (caption kosong tidak pernah cocok). Konten aktif dengan
  awalan sama terpanjang = ditautkan di situ; bila seri = konten baru. Tidak ada yang aktif tetapi ada arsip: dicari konten aktif
  yang `Sudah tayang` dengan postingan platform lain milik arsip itu (dibandingkan lewat ID hasil urai link, bukan teksnya).
  Tepat satu pemegang dan link platform ini di sana kosong atau tidak terurai = ditautkan ke pemegang itu, apa pun
  caption-nya; platform ini di sana sudah terisi, atau pemegangnya lebih dari satu = konten baru; tidak ada pemegang =
  ditautkan ke arsip (`tgl` terdekat, lalu id terkecil) dan tetap diarsipkan. Yang berubah hanya status dan link platform itu.
- **Salinan otomatis:** salinan yang juga memuat link platform lain hanya diarsipkan bila link itu pun sudah `Sudah tayang`
  di konten tujuan yang sama. Kalau belum, baris tayang dan insight platform yang pindah dihapus dari salinan; sisanya tetap.
  Bila konten tujuannya buatan tim, salinan otomatis dari platform mana pun yang memuat postingan itu ikut mengalah.
- **Meta:** hanya GET; hasil akun iklan 30 hari terakhir. Tanpa tayangan atau biaya = `iklan:null`.
- **R2:** `berkas/<kunci>` (disk tetap utama dan tidak pernah dihapus karena R2; berkas yang hilang di disk diambil dari R2),
  `db/konten-YYYY-MM-DD.db` (30 terakhir), `uji/<acak>` sesaat untuk menguji. Objek berkas dihapus hanya bila dashboard
  melepas berkas itu dan tidak ada baris lain yang merujuknya. Gambar kecil ada di basis data.

Skema versi 2 menambah tabel `sambungan` dan `r2_hapus`; versi 1 dinaikkan otomatis tanpa mengubah data.

### Pustaka

`GET /api/pustaka?cari&hasil&status&bentuk&platform&kelompok&tahun&bulan&urut&lewat&batas` (semua opsional, nilai asing 400):
`hasil` = winning|tidak|belum; `status` = Draf|Terjadwal|Sudah tayang|Diarsipkan (Sudah tayang = minimal satu platform); `tahun` YYYY; `bulan`
YYYY-MM; `urut` = baru (tgl terbaru dulu, tanpa tanggal paling atas) | hasil (`kali` tertinggi dulu, yang belum dinilai di belakang); `lewat` >= 0;
`batas` 1-100, bawaan 24. `cari` dicocokkan tanpa beda huruf besar/kecil ke judul, kode, caption (umum dan khusus), tags, kelompok. Arsip hanya
tampil bila status=Diarsipkan. Bila `platform` dikirim, `hasil` dan `urut=hasil` memakai hasil di platform itu. Urutan stabil (id terbaru sebagai penentu).
```
{ jumlah, tahun:["2027",..], bulan:{"2027-01":12,..},      // bulan: jumlah per bulan dari semua saringan KECUALI bulan; tahun: semua tahun yang ada isinya
  butir:[{id,kode,judul,bentuk,kelompok,tgl|null,status:"Draf"|"Terjadwal"|"N dari M tayang"|"Sudah tayang",arsip,label:LABEL|null,
          dari:{id,kode,tgl|null}|null, platform:{ig?:H|null,..}, alasan:""|teks,   // alasan milik platform dengan `kali` tertinggi
          gambar:B|null}] }                                  // berkas pertama
```

Akun: sandi 10-200 karakter, nama unik tanpa membedakan huruf besar/kecil. Pemilik aktif terakhir tidak bisa dinonaktifkan atau
diturunkan (409). Token API tidak bisa memakai jalur akun dan sandi (403). Tidak ada pendaftaran umum dan tidak ada reset lewat email:
lupa sandi = Pemilik membuatkan sandi baru.

Platform `yt` pada konten selain `soal` ditolak 400. `Dana disetujui` butuh dana_harian dan lama_hari (400 bila kosong), dan
keduanya terkunci (409) sampai persetujuan dibatalkan.

Status kampanye tahap ini: `Menunggu dana` -> `Dana disetujui` (dan kembali). `Jalan` ditolak 409: dashboard tidak menjalankan iklan.

## Keamanan

- Sandi: `hashlib.scrypt` + garam acak; token sesi dan token API disimpan sebagai SHA-256.
- Cookie `konten_sesi`: HttpOnly, SameSite=Strict, Path=/, 30 hari, Secure bila KONTEN_HTTPS=1.
- Selain GET: wajib header `X-Konten: 1` dan, bila ada, Origin harus sama dengan Host. Token memakai `Authorization: Bearer`.
- Masuk dibatasi 5 gagal per 15 menit per nama dan per IP (429). Pesan gagal sama untuk nama atau sandi yang salah.
- Unggah: png jpg webp mp4 mov, dicek dari isi awal berkas, dialirkan ke disk (tidak dimuat ke memori). Gambar maks 10 MB,
  video maks 50 MB (MB = 1024*1024; `KONTEN_MAKS_GAMBAR_MB` dan `KONTEN_MAKS_VIDEO_MB`, bulat 1-500, nilai lain menolak
  mulai). Content-Length di atas batas terbesar ditolak 413 sebelum badan dibaca; batas per jenis ditentukan dari isi awal,
  bukan nama atau Content-Type. `/api/semua` memuat `batas_unggah:{gambar,video}` (byte). Berkas lama di atas batas tetap
  bisa dibuka, diunduh, dan disalin ke R2.
  Nama berkas pengguna hanya disimpan sebagai teks; jalur di disk memakai id acak.
- Semua SQL berparameter. CSP: default-src 'self'; img-src/media-src 'self' blob:; tanpa inline script; nosniff; no-referrer; frame-ancestors 'none'.
- Link dari pengguna hanya http/https.
- Log tidak memuat sandi, token, kunci sambungan, atau isi badan permintaan. Kunci sambungan tidak ada di basis data,
  respons, atau pesan galat.

## Menjalankan

`python3 kelola.py siapkan|akun NAMA --peran pemilik|sandi NAMA|token NAMA|impor benih/planner.json|tiktok|youtube`,
`python3 server.py` (127.0.0.1:8790; KONTEN_DATA, KONTEN_PORT, KONTEN_HOST, KONTEN_HTTPS, KONTEN_MAKS_GAMBAR_MB,
KONTEN_MAKS_VIDEO_MB, dan variabel Sambungan),
`sudo bash scripts/isi-kunci.sh [berkas]` di server.
Sandi dibaca dari prompt/stdin, tidak dari argumen.
