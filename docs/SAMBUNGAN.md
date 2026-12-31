# Sambungan: cara Pemilik memasang kunci

Kunci dipasang di server lewat environment kontainer, tidak lewat halaman web. Jangan mengirim kunci lewat chat,
email, atau tiket, dan jangan memasukkannya ke Git (repo ini publik). Beri tiap kunci izin sesempit mungkin.

Nama menu di situs layanan bisa berubah. Langkah di bawah disusun dari dokumentasi resmi dan belum dicoba dari awal
sampai akhir dengan akun sungguhan.

## Memasang

```
scp scripts/isi-kunci.sh biznet-sekolahdesain:               # dari laptop, ke folder rumah
ssh -t biznet-sekolahdesain "sudo bash isi-kunci.sh"         # pilih layanan, tempel nilai (tidak tampil)
ssh -t biznet-sekolahdesain "cd /opt/konten && sudo docker compose up -d"
```

Satu kali jalan mengisi satu layanan; baris layanan lain tidak diubah. Hasilnya `/opt/konten/rahasia.env`, mode 600
milik root, terpisah dari `.env`. Sesudah itu buka Pengaturan > Sambungan, lalu tekan **Ambil sekarang**.

| Status | Artinya |
|---|---|
| Belum tersambung | Variabel layanan itu kosong |
| Kunci belum lengkap | Ada yang kosong atau bentuknya salah |
| Menunggu diuji | Kunci ada, belum ada panggilan yang berhasil sejak server menyala |
| Tersambung | Panggilan sungguhan berhasil |
| Kunci ditolak, perlu diperiksa | Layanan menolak kunci atau izinnya kurang |

**Memutus:** hapus baris layanan itu (`sudo nano /opt/konten/rahasia.env`), jalankan `sudo docker compose up -d`,
lalu cabut kuncinya di situs layanan. Untuk Instagram, hapus juga `data/token-instagram.json`; untuk TikTok,
`data/token-tiktok.json`; untuk YouTube Analytics, `data/token-youtube.json`. Angka yang sudah terambil tetap ada.

## Cloudflare R2

Variabel: `KONTEN_R2_ID_AKUN`, `KONTEN_R2_BUCKET` (bawaan `jagomat-konten`), `KONTEN_R2_ID_KUNCI`, `KONTEN_R2_RAHASIA`.

1. Dashboard Cloudflare > R2 > **Create bucket** bernama `jagomat-konten`. Lokasi otomatis, tanpa jurisdiction
   (endpoint jurisdiction belum didukung). Akses publik biarkan mati.
2. R2 > **Manage API tokens** > **Create API token**. Izin **Object Read & Write**, dan **Apply to specific buckets
   only**: `jagomat-konten` saja.
3. Salin **Access Key ID** dan **Secret Access Key** (hanya ditampilkan sekali). ID akun (32 huruf/angka) ada di
   halaman ringkasan R2.

Untuk mencoba di laptop pakai bucket lain, supaya cadangan produksi tidak tercampur.

## YouTube

Variabel: `KONTEN_YT_KUNCI`, `KONTEN_YT_KANAL` (`@nama` atau ID `UC...`).

1. [Google Cloud Console](https://console.cloud.google.com/): buat atau pilih project, lalu **Enable** "YouTube Data API v3".
2. **APIs & Services** > **Credentials** > **Create credentials** > **API key**.
3. Buka kuncinya > **API restrictions** > **Restrict key** > pilih **YouTube Data API v3** saja. Bila ingin lebih
   sempit, batasi juga ke alamat IP keluar server.

Semua video publik di kanal masuk sendiri sebagai konten Video soal yang sudah tayang, termasuk Shorts. Untuk video yang
sudah ada jadwalnya, tempel link-nya di konten itu dan tandai Sudah tayang; salinan otomatisnya diarsipkan pada tarikan
berikutnya. Video yang tidak perlu tampil cukup diarsipkan.

Angka yang sudah diambil dari API tidak bisa diubah manual, berlaku juga untuk Instagram.

Hanya data publik yang dibaca. Jumlah subscriber dibulatkan oleh YouTube (3 angka penting). Rata-rata ditonton dan
subscriber baru per video tidak tersedia lewat kunci API; keduanya diambil lewat YouTube Analytics di bawah. Tanpa
sambungan itu, keduanya diisi manual.

## YouTube Analytics

Variabel: `KONTEN_YA_ID` (client ID), `KONTEN_YA_RAHASIA` (client secret). Hanya membaca, dengan izin pemilik kanal.

Menyiapkan di [Google Cloud Console](https://console.cloud.google.com/), project yang sama dengan kunci API:

1. **Enable** "YouTube Analytics API". "YouTube Data API v3" juga harus aktif.
2. **Google Auth Platform** > **Branding**: isi nama aplikasi, email, halaman utama `https://jagomat.id/`, kebijakan
   privasi `https://jagomat.id/kebijakan-privasi`, dan authorized domain `jagomat.id`. Logo dikosongkan.
3. **Audience**: **External**, lalu **Publish app** sampai **In production**. Bila dibiarkan **Testing**, izinnya habis
   setiap 7 hari.
4. **Clients** > **Create client** > **Web application**, dengan **Authorized redirect URIs** `https://konten.jagomat.id/`
   (harus sama persis, termasuk garis miring di ujung).

Memasang, sesudah `isi-kunci.sh` terbaru disalin ke server seperti di atas:

```
ssh -t biznet-sekolahdesain "sudo bash isi-kunci.sh"                                          # pilih analitik
ssh -t biznet-sekolahdesain "cd /opt/konten && sudo docker compose up -d"
ssh -t biznet-sekolahdesain "cd /opt/konten && sudo docker compose exec konten python3 kelola.py youtube"
```

Langkah terakhir menampilkan alamat izin. Buka di browser, pilih akun dan kanal yang benar, centang kedua izin, lalu
salin seluruh alamat halaman `konten.jagomat.id` yang muncul dan tempel di terminal (tidak tampil). Google bisa
menampilkan "Google hasn't verified this app": tekan **Advanced**, lalu lanjutkan. Kalau berhasil, tercetak
`Tersambung ke kanal ...`. Sesudah itu tekan **Ambil sekarang**.

- Izin tidak punya tanggal habis, tetapi berhenti bila dicabut di akun Google atau tidak dipakai 6 bulan. Halaman
  Sambungan akan menampilkan pesannya; jalankan lagi `kelola.py youtube`.
- Izin disimpan di `data/token-youtube.json` (0600, tidak disalin ke R2). **Memutus:** hapus berkas itu dan baris
  `KONTEN_YA_*` di `rahasia.env`, lalu cabut aksesnya di akun Google.
- Angka YouTube Analytics bisa terlambat beberapa hari, jadi video baru belum langsung terisi.

## Instagram

Variabel: `KONTEN_IG_TOKEN`.

1. Akun Instagram harus akun profesional (Bisnis atau Kreator) dan publik.
2. [developers.facebook.com](https://developers.facebook.com/apps/) > **Create app** > kasus penggunaan **Manage messaging &
   content on Instagram** > **Customize** > **API setup with Unified login**. Login Instagram sudah ditutup untuk aplikasi baru.
3. Di bagian konfigurasi, tambahkan izin `instagram_manage_insights`. `instagram_basic` sudah termasuk. Kedaluwarsa: tidak pernah.
4. Daftarkan akun Instagram sebagai penguji (Instagram Tester), terima undangannya, lalu buat token di bagian token akses.

Postingan 90 hari terakhir masuk sendiri sebagai Reels atau Feed yang sudah tayang. Untuk yang sudah ada jadwalnya, tempel
link-nya di konten itu dan tandai Sudah tayang; salinan otomatisnya diarsipkan pada tarikan berikutnya.

Token login terpadu berawalan `EAA`, dipakai di `graph.facebook.com`, dan tidak diperpanjang server. Bila berhenti berlaku,
statusnya "Kunci ditolak": buat token baru, lalu jalankan `isi-kunci.sh` lagi.

Token dari aplikasi lama (login Instagram) tetap didukung: berlaku 60 hari dan diperpanjang sendiri sesudah 7 hari. Yang baru
disimpan di `data/token-instagram.json` (0600, tidak disalin ke R2). Bila gagal, halaman Sambungan menampilkan tanggal habisnya.

## Meta Ads (hanya membaca)

Variabel: `KONTEN_META_TOKEN`, `KONTEN_META_AKUN` (`act_` diikuti angka).

1. [Business settings](https://business.facebook.com/settings) > **Users** > **System users** > **Add** (peran Employee).
2. **Assign assets** > pilih akun iklannya, izin melihat performa saja (bukan mengelola kampanye).
3. **Generate new token** untuk app tadi dengan izin **`ads_read` saja**. Jangan beri `ads_management`.
4. ID akun iklan: angka di Ads Manager, ditulis `act_<angka>`.

Dashboard hanya membaca hasil 30 hari terakhir. Ia tidak membuat, mengubah, atau menjalankan iklan.

## Meta Pixel

Bukan sambungan dashboard ini. ID Pixel diisi di admin jagomat.id: Pengaturan layanan, tab Pembayaran dan layanan, kartu
Meta Pixel. Halaman Sambungan hanya memuat tautannya. ID Pixel bukan rahasia, tetapi token Meta tidak boleh diisi di sana.

## TikTok

Variabel: `KONTEN_TT_KUNCI` (client key), `KONTEN_TT_RAHASIA` (client secret). Hanya membaca, lewat mode **Sandbox**
sehingga aplikasinya tidak perlu ditinjau TikTok.

Menyiapkan aplikasi di [developers.tiktok.com](https://developers.tiktok.com/):

1. Buat aplikasi jenis **Other**, lalu **Create Sandbox**.
2. Di dalam Sandbox, tambahkan produk **Login Kit** dengan **Redirect URI** `https://konten.jagomat.id/` (harus sama
   persis, termasuk garis miring di ujung).
3. Scopes: `user.info.basic`, `user.info.stats`, `video.list`.
4. Tekan **Apply changes**.
5. Di **Target users**, tambahkan akun TikTok yang mau disambungkan.
6. Jangan tekan **Submit for review**.

Client key dan secret **Sandbox** berbeda dari yang di Production. Pakai yang Sandbox.

Memasang, sesudah `isi-kunci.sh` disalin ke server seperti di atas:

```
ssh -t biznet-sekolahdesain "sudo bash isi-kunci.sh"                                          # pilih tiktok
ssh -t biznet-sekolahdesain "cd /opt/konten && sudo docker compose up -d"
ssh -t biznet-sekolahdesain "cd /opt/konten && sudo docker compose exec konten python3 kelola.py tiktok"
```

Langkah terakhir menampilkan alamat izin. Buka di browser, masuk dengan akun TikTok tadi, setujui ketiga izin, lalu
salin seluruh alamat halaman `konten.jagomat.id` yang muncul dan tempel di terminal (tidak tampil). Kalau berhasil,
tercetak `Tersambung sebagai ...`. Sesudah itu tekan **Ambil sekarang**.

- Izin berlaku 180 hari. Mulai 14 hari sebelum habis, halaman Sambungan menampilkan peringatan berisi tanggalnya;
  jalankan lagi perintah `kelola.py tiktok`. Bila client key diganti, izinnya juga harus diberikan ulang.
- Token disimpan di `data/token-tiktok.json` (0600, tidak disalin ke R2). **Memutus:** hapus berkas itu (dan baris
  `KONTEN_TT_*` di `rahasia.env`).
- Yang diambil: video publik, tayangan, suka, komentar, dibagikan, dan pengikut. Simpan dan lama tonton tidak tersedia,
  jadi tetap diisi manual.- Di konten yang sudah ada jadwalnya, tempel link lengkap (`https://www.tiktok.com/@akun/video/...`). Link pendek
  `vt.tiktok.com` atau `vm.tiktok.com` tidak dikenali, kecuali caption-nya cocok dan konten itu sudah tayang di platform lain.
- Bila Sambungan menampilkan "Jawaban layanan tidak terbaca." padahal tersambung, ada video yang link-nya tidak dikenali
  sehingga tidak dicatat. Laporkan ke pengembang; video yang lain tetap masuk.
- Sandbox dibuat untuk uji coba, jadi TikTok sewaktu-waktu bisa membatasinya.

## Video yang sama di beberapa platform

Postingan baru yang caption-nya sama dengan konten yang sudah tayang di platform lain (jadwalnya berselisih paling lama
3 hari, minimal 25 huruf pertama sama) ditautkan di konten itu, bukan dibuat konten baru. Tagar diabaikan dan ujung caption
boleh berbeda. Bila lebih dari satu konten aktif cocok, dipilih yang awalannya paling panjang; bila seri, dibuat konten baru. Bila yang cocok hanya konten yang diarsipkan, dicari dulu konten aktif yang
sudah tayang dengan postingan yang sama di platform lain milik arsip itu: bila tepat satu dan platform barunya di sana
belum terisi, ditautkan di konten aktif itu; bila sudah terisi atau ada lebih dari satu, dibuat konten baru; bila tidak
ada, ditautkan di arsip dan tetap diarsipkan. Caption konten tidak diubah.

Bila salinan otomatis memuat dua platform lalu tim menautkan salah satunya di konten sendiri, hanya platform itu yang
dilepas dari salinan (beserta angkanya di salinan). Salinannya diarsipkan setelah semua link-nya ada di konten tim.
