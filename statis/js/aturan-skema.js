// Susunan halaman Aturan per fitur. Data saja; "jalur" menunjuk kunci di data.aturan[fitur].
import { PF, SEMUA_PF, BENTUK, HARI } from './util.js';
import { PILIHAN_RENTANG } from './rentang.js';
import { UKURAN } from './ukuran.js';

const teks = (jalur, label, lain = {}) => ({ jenis: 'teks', jalur, label, ...lain });
const angka = (jalur, label, lain = {}) => ({ jenis: 'angka', jalur, label, ...lain });
/** Daftar teks: "keping" ditambah dan dihapus satu per satu, "baris" diketik satu baris satu butir. */
const keping = (jalur, label, ph, t) => ({ jenis: 'keping', jalur, label, ph, t });
const baris = (jalur, label, satuan, t) => ({ jenis: 'baris', jalur, label, satuan, t });
const saklar = (jalur, label, t) => ({ jenis: 'saklar', jalur, label, t });
/** "sebut" memberi label untuk nilai tersimpan yang tidak ada di pilihan. */
const pilih = (jalur, label, opsi, sebut, t) => ({ jenis: 'pilih', jalur, label, opsi, sebut, t });

const desimal = (n) => Number(n).toLocaleString('id-ID');
const sebelumnya = (n) => `${n} hari sebelumnya`;
const ingat = (daftar) => daftar.map((n) => [n, sebelumnya(n)]);
const sama = (daftar) => daftar.map((n) => [n, String(n)]);
const hari = (daftar) => daftar.map((n) => [n, `${n} hari`]);
const kali = (n) => `${desimal(n)} kali`;
const nHari = (n) => `${n} hari`;
const HARI7 = HARI.map((nama, i) => [i, nama]);
const banyak = (jalur, label, t) => ({ jenis: 'banyak', jalur, label, opsi: HARI7, t });
const jam = (jalur, label) => teks(jalur, label, { jam: true, ph: '19.00' });
const link = (jalur, label) => teks(jalur, label, { link: true, ph: 'https://' });

const perPlatform = (buat) => SEMUA_PF.map(buat);

/** Tiga bentuk dalam satu tabel; kolomnya jam, hari, dan hashtag. */
const tabelBentuk = {
  jenis: 'tabelBentuk',
  isi: Object.entries(BENTUK).flatMap(([j, nama]) => [
    jam(`bentuk.${j}.jam`, `Jam ${nama}`), banyak(`bentuk.${j}.hari`, `Hari tayang ${nama}`), teks(`bentuk.${j}.tags`, `Hashtag ${nama}`),
  ]),
};

const home = {
  judul: 'Aturan Home', nama: 'Home', balik: 'home', bagian: [
    { h: 'Target followers', t: 'Untuk batang kemajuan di Home', isi: perPlatform((k) => angka(`target.${k}`, PF[k], { bolehKosong: true })) },
    { h: 'Link profil', t: 'Tombol Buka profil di tiap kartu', isi: perPlatform((k) => link(`profil.${k}`, PF[k])) },
    {
      h: 'Waktu', isi: [
        pilih('rentang', 'Rentang saat Home dan Evaluasi dibuka', PILIHAN_RENTANG, nHari),
        pilih('catat_hari', 'Followers dicatat setiap', HARI7, String, 'Dicatat di hari yang sama supaya pertumbuhannya sebanding'),
      ],
    },
  ],
};

const jadwal = {
  judul: 'Aturan jadwal', nama: 'jadwal', balik: 'jadwal', bagian: [
    { h: 'Jam dan hari tayang', t: 'Isian awal saat menambah konten', penuh: true, isi: [tabelBentuk] },
    {
      h: 'Batas dan pengingat', isi: [
        pilih('maks_per_hari', 'Posting per hari di satu platform', sama([1, 2, 3]), String, 'Lebih dari ini muncul peringatan, tetapi tetap bisa disimpan. Story tidak dihitung.'),
        pilih('ingat_draf', 'Ingatkan konten yang masih Draf', ingat([2, 3, 5, 7]), sebelumnya, 'Muncul di Perlu dikerjakan'),
        pilih('maks_hashtag', 'Hashtag paling banyak', sama([3, 5, 10]), String),
      ],
    },
    {
      h: 'Syarat sebelum Terjadwal', t: 'Dicek otomatis', isi: [
        saklar('syarat.berkas', 'Berkas sudah diunggah'), saklar('syarat.caption', 'Caption terisi'),
        saklar('syarat.pin', 'Komentar pin terisi'), saklar('syarat.link', 'Link tayang terisi', 'Dicek saat menandai Sudah tayang'),
      ],
    },
    {
      h: 'Isi caption', isi: [
        keping('kata_dihindari', 'Kata yang dihindari', 'Tambah kata', 'Konten yang memuatnya tidak bisa dijadwalkan'),
        baris('pengingat', 'Pengingat di tiap konten', 'pengingat', 'Satu baris satu pengingat. Hanya mengingatkan, tidak menahan.'),
      ],
    },
  ],
};

const story = {
  judul: 'Aturan story', nama: 'jadwal', balik: 'jadwal', bagian: [
    {
      h: 'Waktu', isi: [
        jam('jam', 'Jam tayang'),
        pilih('ingat_aset', 'Ingatkan aset yang belum ada', ingat([1, 2, 3, 5]), sebelumnya, 'Muncul di Perlu dikerjakan dan ditandai kuning di kalender'),
      ],
    },
    {
      h: 'Tema tiap hari', t: 'Hari yang dimatikan tidak ditagih asetnya', penuh: true,
      isi: [{ jenis: 'tabelTema', isi: [banyak('hari', 'Hari tayang'), { jenis: 'tema', jalur: 'tema' }] }],
    },
  ],
};

const evaluasi = {
  judul: 'Aturan evaluasi', nama: 'evaluasi', balik: 'evaluasi', bagian: [
    {
      h: 'Ukuran winning', t: 'Tiap platform dibandingkan dengan kontennya sendiri',
      isi: SEMUA_PF.map((k) => pilih(`ukuran.${k}`, PF[k], Object.entries(UKURAN[k]).map(([v, u]) => [v, u.nama]), String)),
    },
    {
      h: 'Kapan disebut winning', t: 'Labelnya terpasang otomatis', isi: [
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
    { h: 'Kelompok ide', t: 'Untuk memilah ide', isi: [keping('kelompok', 'Kelompok ide', 'Tambah kelompok')] },
    {
      h: 'Ide', isi: [
        pilih('stok', 'Stok ide paling sedikit', sama([4, 8, 12]), String, 'Kalau kurang, muncul peringatan di Bank'),
        pilih('basi_hari', 'Tandai ide yang belum dipakai selama', hari([30, 60, 90]), nHari),
        saklar('ide_wajib_catatan', 'Ide wajib punya catatan'),
      ],
    },
    {
      h: 'Pustaka', isi: [
        pilih('jeda_ulang', 'Jarak sebelum konten dipakai ulang', hari([30, 60, 90]), nHari,
          'Lebih cepat dari ini muncul peringatan, tetapi tetap bisa disimpan'),
      ],
    },
    { h: 'Referensi', isi: [saklar('ref_wajib_link', 'Referensi wajib punya link'), teks('pengingat', 'Pengingat saat menambah')] },
  ],
};

const iklan = {
  judul: 'Aturan iklan', nama: 'iklan', balik: 'iklan', bagian: [
    { h: 'Dana', t: 'Hanya bisa diubah Pemilik', pemilik: true, isi: [angka('batas_harian', 'Paling banyak per hari', { rupiah: true, t: 'Persetujuan di atas batas ini ditolak' })] },
    {
      h: 'Isian awal iklan', isi: [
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
      h: 'Cara menilai', t: 'Claude memberi saran, yang menghentikan iklan tetap Pemilik',
      isi: [angka('target_biaya', 'Target biaya per akun baru', { rupiah: true }), angka('tinjau_biaya', 'Tinjau bila terpakai tanpa hasil', { rupiah: true })],
    },
  ],
};

export const SKEMA = { home, jadwal, story, evaluasi, bank, iklan };
