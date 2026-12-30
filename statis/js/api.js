// Pemanggilan API. Galat dilempar sebagai GalatApi dengan pesan untuk pengguna.
import { terapkan, baca, setSejak } from './keadaan.js';

export class GalatApi extends Error {
  constructor(pesan, kode) {
    super(pesan);
    this.name = 'GalatApi';
    this.kode = kode;
  }
}

const PESAN = {
  401: 'Sesi sudah habis. Masuk lagi.',
  403: 'Akun Anda tidak berhak melakukan ini.',
  404: 'Data tidak ditemukan. Muat ulang halaman.',
  413: 'Berkas terlalu besar.',
  429: 'Terlalu banyak percobaan. Coba lagi beberapa menit.',
};

let saatSesiHabis = () => {};
export const aturSaatSesiHabis = (f) => { saatSesiHabis = f; };

const galatDari = (status, hasil) =>
  new GalatApi(hasil?.galat || PESAN[status] || `Server sedang bermasalah (${status}). Coba lagi.`, status);

export async function minta(metode, jalur, isi, { pantauSesi = true } = {}) {
  const opsi = { method: metode, headers: {}, credentials: 'same-origin' };
  if (metode !== 'GET') opsi.headers['X-Konten'] = '1';
  if (isi !== undefined) {
    opsi.headers['Content-Type'] = 'application/json';
    opsi.body = JSON.stringify(isi);
  }
  const jawab = await fetch(jalur, opsi).catch((sebab) => {
    console.error(metode, jalur, sebab);
    throw new GalatApi('Tidak bisa menghubungi server. Periksa sambungan.', 0);
  });
  const hasil = await jawab.json().catch(() => null);
  if (jawab.status === 401 && pantauSesi) saatSesiHabis();
  if (!jawab.ok) throw galatDari(jawab.status, hasil);
  if (hasil === null) throw new GalatApi('Jawaban server tidak terbaca.', jawab.status);
  return hasil;
}

// Perubahan dikirim satu per satu supaya jawaban lama tidak menimpa yang baru.
let antrean = Promise.resolve();
const berurutan = (tugas) => {
  const hasil = antrean.then(tugas);
  antrean = hasil.then(() => {}, () => {}); // galatnya sampai ke pemanggil lewat "hasil"
  return hasil;
};

/** Jalur yang mengembalikan bentuk penuh selalu membawa batas jendela yang sedang dipakai. */
export const denganSejak = (jalur) => {
  const { sejak } = baca();
  return sejak ? `${jalur}${jalur.includes('?') ? '&' : '?'}sejak=${sejak}` : jalur;
};
export const ambilSemua = () => minta('GET', denganSejak('/api/semua'));

export const muatUlang = () => berurutan(async () => terapkan(await ambilSemua()));
/** Mundurkan jendela data sampai tanggal itu. */
export const mundurkan = (tgl) => {
  setSejak(tgl);
  return muatUlang();
};

/**
 * Ambil keadaan terbaru lewat antrean yang sama, supaya tidak mendahului perubahan yang sedang dikirim.
 * "boleh" ditanya lagi setelah jawaban datang; bila tidak boleh atau datanya sama, tidak dipakai.
 */
export const segarkan = (lama, boleh) =>
  berurutan(async () => {
    const hasil = await ambilSemua();
    if (!boleh() || JSON.stringify(hasil) === JSON.stringify(lama())) return false;
    terapkan(hasil);
    return true;
  });

/** Kirim perubahan lalu pakai keadaan terbaru dari server. */
export const kirim = (metode, jalur, isi) =>
  berurutan(async () => {
    const hasil = await minta(metode, denganSejak(jalur), isi);
    terapkan(hasil);
    return hasil;
  });

/** Unggah satu berkas sebagai badan mentah, dengan kemajuan dalam persen. */
export function unggahKeServer(param, berkas, saatMaju) {
  return new Promise((selesai, gagal) => {
    const x = new XMLHttpRequest();
    x.open('POST', denganSejak(`/api/berkas?${new URLSearchParams({ ...param, nama: berkas.name })}`));
    x.setRequestHeader('X-Konten', '1');
    x.setRequestHeader('Content-Type', berkas.type || 'application/octet-stream');
    x.upload.onprogress = (e) => { if (e.lengthComputable) saatMaju(Math.round((e.loaded / e.total) * 100)); };
    x.onload = () => {
      let hasil = null;
      try { hasil = JSON.parse(x.responseText); } catch (sebab) { console.error('jawaban unggah', sebab); }
      if (x.status === 401) saatSesiHabis();
      if (x.status < 200 || x.status > 299 || !hasil) return gagal(galatDari(x.status, hasil));
      terapkan(hasil);
      return selesai(hasil);
    };
    x.onerror = () => gagal(new GalatApi('Unggahan terputus. Periksa sambungan.', 0));
    x.onabort = x.onerror;
    x.send(berkas);
  });
}

/** Simpan gambar kecil buatan peramban untuk satu berkas. */
export async function kirimMini(id, blob) {
  const jawab = await fetch(`/api/berkas/${encodeURIComponent(id)}/mini`, {
    method: 'POST', credentials: 'same-origin', body: blob,
    headers: { 'X-Konten': '1', 'Content-Type': blob.type },
  });
  if (!jawab.ok) throw galatDari(jawab.status, await jawab.json().catch(() => null));
}
