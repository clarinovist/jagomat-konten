// Pengaturan > Sambungan dan hasil iklan 30 hari. Keduanya hanya untuk Pemilik (GET /api/sambungan).
// Kunci tidak pernah lewat halaman ini: Pemilik memasangnya di server.
import { esc, angka, rupiah } from './util.js';
import { data, baca, setSambungan, gambar } from './keadaan.js';
import { minta, muatUlang } from './api.js';
import { jalankan } from './aksi.js';
import { kosong, pil, tombol } from './komponen.js';

const SEGAR_MS = 30000;
const PANTAU_MS = 4000;
const LAYANAN = [
  ['r2', 'Cloudflare R2', 'Menyimpan salinan berkas dan data'], ['instagram', 'Instagram', 'Mengambil insight dan followers'],
  ['tiktok', 'TikTok', 'Mengambil tayangan video'], ['youtube', 'YouTube', 'Mengambil tayangan, suka, komentar, dan subscriber'],
  ['meta', 'Meta Ads', 'Mengambil hasil iklan, hanya membaca'],
];
const TANDA = {
  belum: ['', 'Belum tersambung'], tidak_lengkap: ['Draf', 'Kunci belum lengkap'],
  menunggu: ['Terjadwal', 'Menunggu diuji'], tersambung: ['Sudah', 'Tersambung'],
  ditolak: ['Draf', 'Kunci ditolak, perlu diperiksa'], manual: ['', 'Dicatat manual'],
};
const BISA_AMBIL = ['menunggu', 'tersambung', 'ditolak'];
// Pixel berjalan di jagomat.id, jadi ID-nya disimpan di sana; di sini hanya tautan, tanpa menebak statusnya.
const URL_PIXEL = 'https://jagomat.id/admin/sakelar#pixel-iklan';
const ALASAN_TIKTOK = 'TikTok butuh aplikasi yang lolos tinjauan TikTok, jadi angkanya diisi manual.';

let sedangMemuat = false;
let jedaPantau = 0;

async function muat() {
  if (sedangMemuat) return;
  sedangMemuat = true;
  try {
    simpan((await minta('GET', '/api/sambungan')).sambungan);
  } catch (e) {
    console.error('sambungan', e);
    setSambungan({ ...baca().sambungan, galat: e.message, dimuat: Date.now() });
  } finally {
    sedangMemuat = false;
    gambar();
  }
}

/** Selama ada tarikan yang masih berjalan, statusnya ditanya lagi. */
function simpan(isi) {
  setSambungan({ isi, dimuat: Date.now() });
  clearTimeout(jedaPantau);
  if (Object.values(isi).some((s) => s.sedang)) jedaPantau = setTimeout(muat, PANTAU_MS);
}

/** Keadaan terakhir; yang sudah lama diambil ulang di belakang layar. */
function terkini() {
  const s = baca().sambungan;
  if (!s || Date.now() - s.dimuat > SEGAR_MS) muat();
  return s;
}

const waktu = (t) => new Date(t).toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' });
const hari = (tgl) => new Date(`${tgl}T00:00:00`).toLocaleDateString('id-ID', { dateStyle: 'medium' });
const belumAda = (s) => {
  if (s?.galat) return `<p class="pesan-galat mt12">${esc(s.galat)}</p>${tombol({ aksi: 'muat-sambungan', isi: 'Coba lagi' })}`;
  return '<p class="mt12">Memuat...</p>';
};

function ringkasR2({ salinan }) {
  if (salinan?.total == null) return '';
  const cadangan = salinan.cadangan ? ` Cadangan data terakhir ${hari(salinan.cadangan)}.` : '';
  return `<small>${angka(salinan.tersalin)} dari ${angka(salinan.total)} berkas tersalin.${cadangan}</small>`;
}

function rincian(kunci, s) {
  if (s.status === 'manual') return `<small>${ALASAN_TIKTOK}</small>`;
  const terakhir = s.berhasil ? `Terakhir berhasil ${waktu(s.berhasil)}` : '';
  const ket = [s.identitas, terakhir].filter(Boolean).map(esc).join('. ');
  const pesan = [s.galat, s.peringatan].filter(Boolean).map((p) => `<p class="pesan-galat">${esc(p)}</p>`).join('');
  const ambil = BISA_AMBIL.includes(s.status)
    ? tombol({ aksi: 'ambil-sambungan', isi: s.sedang ? 'Sedang diambil...' : 'Ambil sekarang', kelas: 'tombol salin', data: { v: kunci }, mati: s.sedang })
    : '';
  return `${ket ? `<small>${ket}</small>` : ''}${kunci === 'r2' ? ringkasR2(s) : ''}${pesan}${ambil}`;
}

function baris([kunci, nama, guna], s) {
  const [kelas, teks] = TANDA[s.status] ?? TANDA.belum;
  const isi = rincian(kunci, s);
  return `<div><span><b>${nama}</b><small>${guna}</small></span><span>${pil(kelas, teks)}</span>
    ${isi ? `<div class="rinci">${isi}</div>` : ''}</div>`;
}

const barisPixel = () => `<div><span><b>Meta Pixel</b><small>Menghitung kunjungan dan pendaftaran dari iklan</small></span><span>${pil('', 'Diatur di jagomat.id')}</span>
    <div class="rinci"><small>ID Pixel diisi di admin jagomat.id, tab Pembayaran dan layanan. Masuk sebagai admin dulu.</small><a class="tombol salin" href="${URL_PIXEL}" target="_blank" rel="noopener noreferrer">Atur Meta Pixel</a></div></div>`;

export function daftarSambungan() {
  const s = terkini();
  if (!s?.isi) return belumAda(s);
  const gagal = s.galat ? `<p class="pesan-galat mt12">${esc(s.galat)}</p>` : '';
  return `${gagal}<div class="atr sambung mt12">${LAYANAN.map((l) => baris(l, s.isi[l[0]])).join('')}${barisPixel()}</div>`;
}

const jumlah = (n) => (n == null ? '-' : angka(n));
const biaya = (n, mata) => {
  if (n == null) return '-';
  return mata === 'IDR' || !mata ? rupiah(Math.round(n)) : `${esc(mata)} ${angka(n)}`;
};

function angkaIklan(meta) {
  const { iklan, mata_uang: mata, berhasil } = meta;
  if (!iklan) return kosong('Belum ada iklan yang berjalan', 'Dalam 30 hari terakhir.');
  const butir = [['Biaya', biaya(iklan.biaya, mata)], ['Tayangan', jumlah(iklan.tayangan)],
    ['Jangkauan', jumlah(iklan.jangkauan)], ['Klik', jumlah(iklan.klik)]];
  return `<dl class="hasil-iklan">${butir.map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join('')}</dl>
    <p class="kecil mt12">Diambil ${waktu(berhasil)}.</p>`;
}

export const metaTersambung = () => Boolean(data().sambungan?.meta);

export function hasilIklan() {
  if (!metaTersambung()) return kosong('Belum ada hasil', 'Hasil muncul setelah Meta tersambung dan iklan tayang.');
  if (data().saya.peran !== 'pemilik') return kosong('Hasil tersedia', 'Hasil iklan hanya tampil untuk Pemilik.');
  const s = terkini();
  const meta = s?.isi?.meta;
  if (meta?.status !== 'tersambung' || !meta.berhasil) return belumAda(s);
  const gagal = meta.galat ? `<p class="pesan-galat mb12">${esc(meta.galat)}</p>` : '';
  return gagal + angkaIklan(meta);
}

export const catatanTayang = () => (metaTersambung()
  ? 'Meta tersambung untuk membaca hasil saja. Iklan dipasang lewat Meta Ads Manager.'
  : 'Belum tersambung ke Meta, jadi iklan belum tayang.');

const ambil = (el) => jalankan(el, async () => {
  simpan((await minta('POST', `/api/sambungan/${el.dataset.v}/ambil`)).sambungan);
  await muatUlang();
  gambar();
});

export const aksi = {
  'ambil-sambungan': ambil,
  'muat-sambungan': () => { setSambungan(null); gambar(); },
};
