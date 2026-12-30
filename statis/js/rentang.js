// Rentang waktu bersama untuk Home dan Evaluasi.
import { geserHari, selisih, rentang } from './util.js';
import { data, ui, ubahUI, gambar } from './keadaan.js';
import { galat, hapusGalat } from './aksi.js';
import { pilihan, kolom } from './komponen.js';

export const PILIHAN_RENTANG = [[7, '1 minggu'], [14, '2 minggu'], [30, '1 bulan'], [90, '3 bulan']];
const BEBAS = 'atur';

/** {p, dari, sampai, sebelum: {dari, sampai}}; "sebelum" sama panjang dan tepat mendahului. */
export function rentangAktif() {
  const pilih = ui().rentang;
  const kini = data().hari_ini;
  const p = pilih?.p ?? data().aturan.home.rentang;
  const sampai = p === BEBAS ? pilih.sampai : kini;
  const dari = p === BEBAS ? pilih.dari : geserHari(kini, 1 - p);
  const panjangnya = selisih(dari, sampai) + 1;
  return { p, dari, sampai, sebelum: { dari: geserHari(dari, -panjangnya), sampai: geserHari(dari, -1) } };
}

export const dalamRentang = (tgl, { dari, sampai }) => Boolean(tgl) && tgl >= dari && tgl <= sampai;
export const judulRentang = () => { const r = rentangAktif(); return rentang(r.dari, r.sampai); };

export function pilihRentang() {
  const r = rentangAktif();
  const lain = PILIHAN_RENTANG.some(([v]) => v === r.p) || r.p === BEBAS ? [] : [[r.p, `${r.p} hari`]];
  const tombol = [...PILIHAN_RENTANG, ...lain, [BEBAS, 'Pilih tanggal']]
    .map(([v, isi]) => pilihan({ aksi: 'rentang', v, isi, on: r.p === v })).join('');
  const isian = (name, label, nilai) => kolom({
    label, name, jenis: 'date', nilai, max: data().hari_ini, id: `rentang-${name}`, 'data-ganti': 'tanggal-rentang',
  });
  const bebas = r.p === BEBAS ? `<div class="isian">${isian('dari', 'Dari', r.dari)}${isian('sampai', 'Sampai', r.sampai)}</div>` : '';
  return `<div class="rentang"><div class="pilih" role="group" aria-label="Rentang waktu">${tombol}</div>${bebas}</div>`;
}

function pilihPanjang(el) {
  const { dari, sampai } = rentangAktif();
  const v = el.dataset.v;
  ubahUI({ rentang: v === BEBAS ? { p: BEBAS, dari, sampai } : { p: Number(v) } });
  gambar();
}

/** Tanggal yang belum sah dibiarkan di kolomnya supaya bisa dibetulkan. */
function pilihTanggal() {
  const [dari, sampai] = ['dari', 'sampai'].map((n) => document.querySelector(`#rentang-${n}`).value);
  if (!dari || !sampai) return;
  if (dari > sampai) { galat('Tanggal awal harus sebelum tanggal akhir.'); return; }
  if (sampai > data().hari_ini) { galat('Tanggal akhir paling jauh hari ini.'); return; }
  hapusGalat();
  ubahUI({ rentang: { p: BEBAS, dari, sampai } });
  gambar();
}

export const aksi = { rentang: pilihPanjang };
export const ganti = { 'tanggal-rentang': pilihTanggal };
