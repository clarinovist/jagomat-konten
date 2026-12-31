// Turunan dari data /api/semua. Semua fungsi di sini murni; angka kerja diambil dari data.aturan.
import { SEMUA_PF, STATUS, TAYANG, hariKe, selisih } from './util.js';

export const bolehPlatform = (bentuk) => (bentuk === 'soal' ? SEMUA_PF : ['ig', 'tt']);
export const platformKonten = (c) => SEMUA_PF.filter((k) => c.tayang?.[k]);
export const cariKonten = (d, id) => d.konten.find((c) => String(c.id) === String(id));
export const cariIklan = (d, id) => d.iklan.find((a) => String(a.id) === String(id));

export function statusKonten(c) {
  const semua = platformKonten(c).map((k) => c.tayang[k].status);
  const tayang = semua.filter((s) => s === TAYANG).length;
  if (semua.length && tayang === semua.length) return TAYANG;
  if (tayang) return `${tayang} dari ${semua.length} tayang`;
  return !semua.length || semua.includes(STATUS[0]) ? STATUS[0] : STATUS[1];
}

/** Berkas dan teks milik platform; bila kosong ikut milik konten. */
export const punyaBerkasSendiri = (c, k) => Boolean(c.tayang[k]?.berkas?.length);
export const berkasPlatform = (c, k) => (punyaBerkasSendiri(c, k) ? c.tayang[k].berkas : c.berkas ?? []);
export const teksPlatform = (c, k, bidang) => c.tayang[k]?.[bidang] || c[bidang] || '';

/** Benar untuk "Sudah tayang" dan "N dari M tayang". */
export const pernahTayang = (status) => status.endsWith('tayang');

export function storyVirtual(d, tgl) {
  const aturan = d.aturan.story;
  const tema = aturan.tema[hariKe(tgl)];
  return {
    tgl, jam: aturan.jam, tema: tema?.tema || 'Story', catatan: tema?.catatan || '',
    status: STATUS[0], link: '', berkas: [], insight: null, virtual: true,
  };
}
export const storyHari = (d, tgl) => d.story.find((s) => s.tgl === tgl) ?? storyVirtual(d, tgl);
export const siap = (s) => Boolean(s.berkas?.length);
/** Story diperhitungkan pada hari tayang menurut aturan, atau bila sudah ada isinya. */
export const storyDipakai = (d, s) => d.aturan.story.hari.includes(hariKe(s.tgl)) || siap(s) || s.status === TAYANG;
export function labelStory(d, s) {
  if (siap(s) || s.status === TAYANG) return s.status;
  if (!storyDipakai(d, s)) return 'Libur';
  return s.tgl < d.hari_ini ? 'Kosong' : 'Perlu aset';
}

/** Keadaan story di kalender: siap, dekat (perlu aset dan sudah waktunya diingatkan), perlu, kosong, atau libur. */
export function keadaanStory(d, s) {
  const label = labelStory(d, s);
  if (label === 'Kosong' || label === 'Libur') return label.toLowerCase();
  if (label !== 'Perlu aset') return 'siap';
  return selisih(d.hari_ini, s.tgl) <= d.aturan.story.ingat_aset ? 'dekat' : 'perlu';
}

export const urutJadwal = (daftar) =>
  [...daftar].sort((a, b) => `${a.tgl ?? '9999'} ${a.jam}`.localeCompare(`${b.tgl ?? '9999'} ${b.jam}`));

export const asetIklanLengkap = (a) => Boolean(a.berkas?.feed && a.berkas?.tegak);
