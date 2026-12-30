// Gambar kecil dibuat di peramban. Kegagalan hanya dicatat: berkas aslinya tetap terpakai.
import { kirimMini } from './api.js';
import { videoKah } from './komponen.js';

const SISI = 480;
const BATAS_BYTE = 300 * 1024;
const BATAS_MS = 10000;
const MUTU = [['image/webp', 0.8], ['image/jpeg', 0.7], ['image/jpeg', 0.4]];
const dicoba = new Set();
let antrean = Promise.resolve();

function kanvas(sumber, lebar, tinggi) {
  if (!lebar || !tinggi) throw new Error('ukuran gambar tidak terbaca');
  const skala = Math.min(1, SISI / Math.max(lebar, tinggi));
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(lebar * skala));
  c.height = Math.max(1, Math.round(tinggi * skala));
  const g = c.getContext('2d');
  g.fillStyle = '#fff'; // bagian tembus pandang tidak boleh jadi hitam di JPEG
  g.fillRect(0, 0, c.width, c.height);
  g.drawImage(sumber, 0, 0, c.width, c.height);
  return c;
}

async function dariGambar(blob) {
  const bit = await createImageBitmap(blob);
  try { return kanvas(bit, bit.width, bit.height); } finally { bit.close(); }
}

/** Bingkai awal video, dibaca lewat alamat blob:. */
function dariVideo(blob) {
  const url = URL.createObjectURL(blob);
  const v = document.createElement('video');
  let jeda;
  const bingkai = new Promise((selesai, gagal) => {
    jeda = setTimeout(() => gagal(new Error('video terlalu lama dibaca')), BATAS_MS);
    v.onerror = () => gagal(new Error('video tidak bisa dibaca'));
    v.onloadeddata = () => { v.currentTime = Math.min(0.5, (v.duration || 1) / 2); };
    v.onseeked = () => {
      try { selesai(kanvas(v, v.videoWidth, v.videoHeight)); } catch (e) { gagal(e); }
    };
    Object.assign(v, { muted: true, playsInline: true, preload: 'auto', src: url });
  });
  return bingkai.finally(() => {
    clearTimeout(jeda);
    v.removeAttribute('src');
    v.load();
    URL.revokeObjectURL(url);
  });
}

async function kemas(c) {
  for (const [tipe, mutu] of MUTU) {
    const hasil = await new Promise((selesai) => { c.toBlob(selesai, tipe, mutu); });
    if (hasil?.type === tipe && hasil.size <= BATAS_BYTE) return hasil;
  }
  throw new Error('gambar kecil terlalu besar');
}

async function buat(id, tipe, ambilBlob) {
  try {
    const blob = await ambilBlob();
    const c = await (videoKah({ tipe }) ? dariVideo(blob) : dariGambar(blob));
    await kirimMini(id, await kemas(c));
  } catch (e) {
    console.warn('gambar kecil', id, e.message);
  }
}

/** Untuk berkas yang baru diunggah: langsung, tanpa menunggu antrean susulan. */
export function buatMini(id, tipe, ambilBlob) {
  dicoba.add(id);
  return buat(id, tipe, ambilBlob);
}

/** Susulan: satu per satu; tiap berkas hanya dicoba sekali selama halaman terbuka. */
export function antreMini(id, tipe, ambilBlob) {
  if (dicoba.has(id)) return antrean;
  dicoba.add(id);
  antrean = antrean.then(() => buat(id, tipe, ambilBlob));
  return antrean;
}

const semuaBerkas = (d) => [
  ...d.konten.flatMap((c) => [...(c.berkas ?? []), ...Object.values(c.tayang).flatMap((t) => t.berkas ?? [])]),
  ...d.story.flatMap((s) => s.berkas ?? []),
  ...d.iklan.flatMap((a) => Object.values(a.berkas ?? {}).filter(Boolean)),
];

/** Berkas yang baru muncul setelah satu unggahan. */
export function berkasBaru(sebelum, sesudah, nama) {
  const lama = new Set(semuaBerkas(sebelum).map((b) => b.id));
  const baru = semuaBerkas(sesudah).filter((b) => !lama.has(b.id));
  return baru.find((b) => b.nama === nama) ?? baru[0];
}

export const ambilAsli = (b) => async () => {
  const jawab = await fetch(b.url, { credentials: 'same-origin' });
  if (!jawab.ok) throw new Error(`berkas asli tidak terambil (${jawab.status})`);
  return jawab.blob();
};
