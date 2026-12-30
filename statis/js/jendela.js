// Jendela data: server hanya mengirim konten baru-baru ini, jadi tampilan mundur sendiri bila perlu.
import { data, baca, gambar, setLuar } from './keadaan.js';
import { minta, mundurkan, muatUlang } from './api.js';
import { galat } from './aksi.js';
import { cariKonten } from './model.js';
import { rentangAktif } from './rentang.js';
import { mingguJadwal } from './jadwal.js';
import { tanggalSah } from './util.js';

let berjalan = null;
let mentok = null; // tanggal yang gagal dicapai, supaya tidak diminta terus-menerus
const dimuatUlang = new Set();

export const sedangMundur = () => berjalan !== null;

/** Ada di jendela menurut tanggalnya tetapi belum ada di data: buatan orang lain yang baru saja masuk. */
const baruMasuk = (id, k) => !k.arsip && (!k.tgl || k.tgl >= data().sejak) && !dimuatUlang.has(id);

/** Cari tahu keadaan konten yang tidak ada di data. */
async function periksaLuar(id) {
  setLuar(id, { status: 'memuat' });
  try {
    const k = await minta('GET', `/api/konten/${encodeURIComponent(id)}`);
    if (baruMasuk(id, k)) {
      dimuatUlang.add(id);
      await muatUlang();
    } else {
      setLuar(id, { status: k.arsip ? 'arsip' : 'ada', tgl: k.tgl });
    }
  } catch (e) {
    console.error('konten', e.message);
    setLuar(id, { status: 'tak-ada' });
    if (e.kode !== 404) galat(e.message);
  }
  gambar();
}

/** Tanggal paling awal yang dibutuhkan halaman yang sedang dibuka; null bila tidak ada. */
function kebutuhan([halaman, id]) {
  if (halaman === 'home' || halaman === 'evaluasi') return rentangAktif().sebelum.dari;
  if (halaman === 'jadwal') return mingguJadwal()[0][0];
  if (halaman === 'story') return tanggalSah(id) ? id : null;
  if (halaman !== 'konten' || cariKonten(data(), id)) return null;
  const luar = baca().luar[id];
  if (!luar) periksaLuar(id);
  return luar?.status === 'ada' ? luar.tgl : null;
}

async function ambil(tgl) {
  berjalan = tgl;
  try {
    await mundurkan(tgl);
    if (data().sejak > tgl) mentok = tgl;
  } catch (e) {
    console.error('mundurkan', e.message);
    mentok = tgl;
    galat('Data yang lebih lama gagal diambil.');
  } finally {
    berjalan = null;
    gambar();
  }
}

/** Dipanggil sebelum menggambar halaman; permintaannya berjalan di belakang. */
export function periksaJendela(rute) {
  const tgl = kebutuhan(rute);
  const { sejak } = data();
  if (tgl && sejak && tgl < sejak && tgl !== mentok && !berjalan) ambil(tgl);
}
