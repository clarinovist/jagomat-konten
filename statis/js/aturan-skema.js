// Susunan halaman Aturan per fitur. Data saja; "jalur" menunjuk kunci di data.aturan[fitur].
import { PF, SEMUA_PF, BENTUK, HARI } from './util.js';
import { PILIHAN_RENTANG } from './rentang.js';
import { UKURAN } from './ukuran.js';

const teks = (jalur, label, lain = {}) => ({ jenis: 'teks', jalur, label, ...lain });
const angka = (jalur, label, lain = {}) => ({ jenis: 'angka', jalur, label, ...lain });
const area = (jalur, label, pisah, t) => ({ jenis: 'area', jalur, label, pisah, t });
const saklar = (jalur, label, t) => ({ jenis: 'saklar', jalur, label, t });
const deret = (isi, kelas = '') => ({ jenis: 'deret', isi, kelas });
/** "sebut" memberi label untuk nilai tersimpan yang tidak ada di pilihan. */
const pilih = (jalur, label, opsi, sebut, t) => ({ jenis: 'pilih', jalur, label, opsi, sebut, t });

const desimal = (n) => Number(n).toLocaleString('id-ID');
const sama = (daftar) => daftar.map((n) => [n, String(n)]);
const hari = (daftar) => daftar.map((n) => [n, `${n} hari`]);
const kali = (n) => `${desimal(n)} kali`;
const nHari = (n) => `${n} hari`;
const HARI7 = HARI.map((nama, i) => [i, nama]);
const banyak = (jalur, label, t) => ({ jenis: 'banyak', jalur, label, opsi: HARI7, t });
const jam = (jalur, label) => teks(jalur, label, { jam: true, ph: '19.00' });
const link = (jalur, label) => teks(jalur, label, { link: true, ph: 'https://' });

const bentukJadwal = (j) => ({
  h: BENTUK[j],
  t: j === 'soal' ? 'Tayang di YouTube' : 'Tayang di Instagram dan TikTok',
  isi: [deret([jam(`bentuk.${j}.jam`, 'Jam'), teks(`bentuk.${j}.tags`, 'Hashtag')], 'jh'), banyak(`bentuk.${j}.hari`, 'Hari tayang')],
});

const home = {
  judul: 'Aturan Home', nama: 'Home', balik: 'home', bagian: [
    { h: 'Target followers', t: 'Dipakai untuk batang kemajuan di Home', isi: [deret(SEMUA_PF.map((k) => angka(`target.${k}`, PF[k], { bolehKosong: true })))] },
    { h: 'Link profil', t: 'Muncul sebagai tombol Buka profil di tiap kartu', isi: [deret(SEMUA_PF.map((k) => link(`profil.${k}`, PF[k])))] },
    { h: 'Rentang awal', isi: [pilih('rentang', 'Yang tampil saat Home dan Evaluasi dibuka', PILIHAN_RENTANG, nHari)] },
    { h: 'Catat followers', isi: [pilih('catat_hari', 'Setiap hari', HARI7, String, 'Dicatat di hari yang sama supaya pertumbuhannya sebanding')] },
  ],
};

const jadwal = {
  judul: 'Aturan jadwal', nama: 'jadwal', balik: 'jadwal', bagian: [
    ...Object.keys(BENTUK).map(bentukJadwal),
    {
      h: 'Kepadatan dan pengingat', isi: [
        pilih('maks_per_hari', 'Posting per hari di satu platform', sama([1, 2, 3]), String, 'Lebih dari ini muncul peringatan, tetapi tetap bisa disimpan. Story tidak dihitung.'),
        pilih('ingat_draf', 'Ingatkan konten yang masih Draf', hari([2, 3, 5, 7]), nHari, 'Sebelum tanggal tayang, muncul di Perlu dikerjakan'),
      ],
    },
    {
      h: 'Syarat sebelum Terjadwal', t: 'Dicek otomatis, tanpa menunggu persetujuan siapa pun', isi: [
        saklar('syarat.berkas', 'Berkas sudah diunggah'), saklar('syarat.caption', 'Caption terisi'),
        saklar('syarat.pin', 'Komentar pin terisi'), saklar('syarat.link', 'Link tayang wajib diisi', 'Dicek saat menandai Sudah tayang'),
        pilih('maks_hashtag', 'Hashtag paling banyak', sama([3, 5, 10]), String),
      ],
    },
    {
      h: 'Isi caption', isi: [
        area('kata_dihindari', 'Kata yang dihindari', 'koma', 'Pisahkan dengan koma. Konten yang memuatnya tidak bisa dijadwalkan.'),
        area('pengingat', 'Pengingat di tiap konten', 'baris', 'Satu baris satu pengingat. Hanya mengingatkan, tidak menahan.'),
      ],
    },
  ],
};

const story = {
  judul: 'Aturan story', nama: 'jadwal', balik: 'jadwal', bagian: [
    {
      h: 'Jadwal story', isi: [
        jam('jam', 'Jam'),
        banyak('hari', 'Hari tayang', 'Hari yang dimatikan tidak muncul sebagai Perlu aset'),
        pilih('ingat_aset', 'Ingatkan aset yang belum ada', hari([1, 2, 3, 5]), nHari, 'Sebelum tayang, muncul di Perlu dikerjakan'),
      ],
    },
    { h: 'Tema dan stiker tiap hari', t: 'Dipakai story berikutnya yang asetnya belum diunggah', isi: [{ jenis: 'tema', jalur: 'tema' }] },
  ],
};

const evaluasi = {
  judul: 'Aturan evaluasi', nama: 'evaluasi', balik: 'evaluasi', bagian: [
    {
      h: 'Ukuran winning', t: 'Setiap platform dibandingkan dengan kontennya sendiri',
      isi: SEMUA_PF.map((k) => pilih(`ukuran.${k}`, PF[k], Object.entries(UKURAN[k]).map(([v, u]) => [v, u.nama]), String)),
    },
    {
      h: 'Kapan disebut winning', t: 'Labelnya terpasang otomatis di kalender, Pustaka, Evaluasi, dan halaman kontennya', isi: [
        pilih('kali', 'Dibanding rata-rata konten lain', [1.2, 1.5, 2].map((n) => [n, kali(n)]), kali),
        angka('min_tayangan', 'Tayangan paling sedikit untuk dinilai', { t: 'Di bawah ini labelnya Belum dinilai' }),
        pilih('min_konten', 'Jumlah konten sebelum disebut pola', sama([3, 5, 8]), String),
      ],
    },
    {
      h: 'Waktu', isi: [
        pilih('baca_hari', 'Insight dibaca pada hari ke', sama([3, 7, 14]), String, 'Umur kontennya disamakan supaya adil'),
        pilih('hari', 'Claude menulis evaluasi tiap', HARI7, String),
      ],
    },
    { h: 'Tindak lanjut', isi: [saklar('tawarkan_iklan', 'Tawarkan konten teratas jadi iklan', 'Menampilkan tombol Jadikan iklan')] },
  ],
};

const bank = {
  judul: 'Aturan bank konten', nama: 'bank', balik: 'bank', bagian: [
    {
      h: 'Ide', isi: [
        area('kelompok', 'Kelompok ide', 'koma', 'Pisahkan dengan koma. Dipakai untuk memilah ide.'),
        pilih('stok', 'Stok ide paling sedikit', sama([4, 8, 12]), String, 'Kalau kurang, muncul peringatan di Bank'),
        pilih('basi_hari', 'Tandai ide yang belum dipakai selama', hari([30, 60, 90]), nHari),
        saklar('ide_wajib_catatan', 'Ide wajib punya catatan'),
      ],
    },
    {
      h: 'Pustaka', isi: [
        pilih('jeda_ulang', 'Jarak sebelum konten dipakai ulang', hari([30, 60, 90]), nHari,
          'Kalau lebih cepat dari ini muncul peringatan, tetapi tetap bisa disimpan'),
      ],
    },
    { h: 'Referensi', isi: [saklar('ref_wajib_link', 'Referensi wajib punya link'), teks('pengingat', 'Pengingat saat menambah referensi')] },
  ],
};

const iklan = {
  judul: 'Aturan iklan', nama: 'iklan', balik: 'iklan', bagian: [
    { h: 'Batas dana', pemilik: true, isi: [angka('batas_harian', 'Dana paling banyak per hari (Rp)', { t: 'Persetujuan di atas batas ini ditolak' })] },
    {
      h: 'Isian bawaan iklan', isi: [
        link('link', 'Link tujuan'),
        pilih('tombol', 'Tombol', ['Daftar', 'Pelajari selengkapnya', 'Kirim pesan'].map((x) => [x, x]), String),
      ],
    },
    {
      h: 'Cara menguji', isi: [
        pilih('pembeda', 'Yang dibedakan dalam satu uji', [['pesan', 'Pesan'], ['visual', 'Gambar atau video'], ['judul', 'Judul']], String, 'Satu hal saja, supaya ketahuan apa yang membuatnya menang'),
        pilih('lama_min', 'Lama uji paling sebentar', hari([3, 5, 7]), nHari),
        pilih('kreatif_min', 'Kreatif lengkap sebelum minta dana', sama([2, 3, 4]), String),
      ],
    },
    {
      h: 'Cara menilai', t: 'Claude menandai dan memberi saran. Yang menghentikan iklan tetap Pemilik.',
      isi: [deret([angka('target_biaya', 'Target biaya per akun baru (Rp)'), angka('tinjau_biaya', 'Tinjau bila terpakai tanpa hasil (Rp)')])],
    },
  ],
};

export const SKEMA = { home, jadwal, story, evaluasi, bank, iklan };
