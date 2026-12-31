// Baca, tampilkan, dan urai nilai aturan. Fungsi murni.
import { POLA_JAM, angka, bolehLink } from './util.js';

export const ambil = (obj, jalur) => jalur.split('.').reduce((o, k) => o?.[k], obj);

/** Salinan baru dengan nilai di jalur diganti; yang lain tidak disentuh. */
export function pasang(obj, jalur, nilai) {
  const [kunci, ...sisa] = jalur.split('.');
  const baru = sisa.length ? pasang(obj?.[kunci] ?? {}, sisa.join('.'), nilai) : nilai;
  return Array.isArray(obj) ? obj.map((v, i) => (String(i) === kunci ? baru : v)) : { ...obj, [kunci]: baru };
}

/** Semua isian satu halaman; tabel dibuka menjadi isian di dalamnya. */
export const daftarIsian = (bagian) => bagian.flatMap((b) => b.isi).flatMap((x) => x.isi ?? [x]);

/** Bentuk teks di kolom isian. */
export function keKolom(x, v) {
  if (x.jenis === 'angka') return v === null || v === undefined ? '' : angka(v);
  if (x.jenis === 'baris') return (v ?? []).join('\n');
  return v ?? '';
}

/** Potong teks menjadi butir tanpa yang kosong. */
export const pecah = (teks, pola) => teks.split(pola).map((s) => s.trim()).filter(Boolean);

function uraiAngka(x, teks) {
  const bersih = teks.replace(/^Rp/i, '').replace(/[.\s]/g, '');
  if (!bersih && x.bolehKosong) return { nilai: null };
  return /^\d+$/.test(bersih) ? { nilai: Number(bersih) } : { galat: `${x.label}: isi dengan angka.` };
}

function uraiTeks(x, teks) {
  const nilai = teks.trim();
  if (x.jam && !new RegExp(`^${POLA_JAM}$`).test(nilai)) return { galat: `${x.label}: tulis jamnya seperti 19.00.` };
  if (x.link && nilai && !bolehLink(nilai)) return { galat: 'Link harus diawali http:// atau https://' };
  return { nilai };
}

/** Kembalikan {nilai} atau {galat}; hanya untuk isian yang diketik. */
export function urai(x, teks) {
  if (x.jenis === 'angka') return uraiAngka(x, teks);
  if (x.jenis === 'baris') return { nilai: pecah(teks, /\n/) };
  return uraiTeks(x, teks);
}
