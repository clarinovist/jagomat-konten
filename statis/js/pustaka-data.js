// Permintaan /api/pustaka: saringan, potongan halaman, dan penjaga jawaban lama.
import { data, baca, ui, setPustaka, gambar } from './keadaan.js';
import { minta } from './api.js';
import { antreMini, ambilAsli } from './mini.js';
import { videoKah } from './komponen.js';

const HASIL = { winning: 'winning', 'Tidak winning': 'tidak', 'Belum dinilai': 'belum' };
const BATAS_SEKALI = 100;
let nomor = 0; // hanya jawaban permintaan terakhir yang dipakai
let berjalan = Promise.resolve();

export function paramPustaka({ saring, urut }) {
  const { cari, st, bentuk, pf, kel, th, bl } = saring;
  const pilih = HASIL[st] ? { hasil: HASIL[st] } : { status: st === 'semua' ? '' : st };
  const semua = { cari: cari.trim(), ...pilih, bentuk, platform: pf, kelompok: kel, tahun: th, bulan: bl, urut };
  return Object.fromEntries(Object.entries(semua).filter(([, v]) => v));
}
export const kunciSaring = (p) => new URLSearchParams(paramPustaka(p)).toString();

/** Butir ke "dari" sampai sebelum "sampai", dalam potongan paling banyak 100. */
async function ambil(param, dari, sampai) {
  let terakhir = null;
  let butir = [];
  for (let lewat = dari; !terakhir || lewat < Math.min(sampai, terakhir.jumlah); lewat += BATAS_SEKALI) {
    const batas = Math.max(1, Math.min(BATAS_SEKALI, sampai - lewat));
    terakhir = await minta('GET', `/api/pustaka?${new URLSearchParams({ ...param, lewat, batas })}`);
    butir = [...butir, ...terakhir.butir];
  }
  return { ...terakhir, butir };
}

const lengkapiMini = (butir) => butir
  .filter((b) => b.gambar && !b.gambar.mini && !videoKah(b.gambar))
  .forEach((b) => antreMini(b.gambar.id, b.gambar.tipe, ambilAsli(b.gambar)));

/** Halaman berikutnya ditaruh setelah yang lama; yang sudah ada tidak diulang. */
function gabung(lama, baru) {
  const ada = new Set(lama.map((b) => b.id));
  return { ...baru, butir: [...lama, ...baru.butir.filter((b) => !ada.has(b.id))] };
}

/** Benar bila hasilnya dipakai (bukan jawaban lama). */
async function muat(kunci, versi) {
  const p = baca().pustaka;
  const sambung = p.kunci === kunci && p.versi === versi && p.hasil && p.hasil.butir.length < p.n;
  nomor += 1;
  const ini = nomor;
  setPustaka({ status: 'memuat', pesan: '' });
  try {
    const jawab = await ambil(paramPustaka(p), sambung ? p.hasil.butir.length : 0, p.n);
    if (ini !== nomor || !data()) return false;
    const hasil = sambung ? gabung(p.hasil.butir, jawab) : jawab;
    setPustaka({ status: 'siap', kunci, versi, hasil, pfHasil: p.saring.pf });
    lengkapiMini(hasil.butir);
  } catch (e) {
    if (ini !== nomor || !data()) return false;
    console.error('pustaka', e.message);
    setPustaka({ status: 'galat', pesan: e.message });
  }
  return true;
}

/** Muat bila saringan, data, atau jumlah yang diminta berubah; menggambar ulang setelah jawaban datang. */
export function pastikanPustaka() {
  const p = baca().pustaka;
  const { versi } = baca();
  const kunci = kunciSaring(p);
  const diminta = `${versi} ${p.n} ${kunci}`;
  if (p.diminta !== diminta) {
    setPustaka({ diminta });
    berjalan = muat(kunci, versi).then((pakai) => { if (pakai) gambar(); });
  }
  return berjalan;
}

/** Penyegaran berkala: ambil ulang yang sedang tampil, gambar ulang hanya bila berbeda. */
export async function segarkanPustaka(boleh) {
  const p = baca().pustaka;
  if (location.hash !== '#bank' || ui().tabBank !== 'pustaka' || p.status !== 'siap') return;
  const ini = nomor;
  const hasil = await ambil(paramPustaka(p), 0, p.n);
  if (ini !== nomor || !boleh() || JSON.stringify(hasil) === JSON.stringify(p.hasil)) return;
  setPustaka({ hasil });
  gambar();
}
