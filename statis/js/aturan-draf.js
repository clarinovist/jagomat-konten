// Nilai aturan yang sedang diubah: draf, bedanya dengan yang tersimpan, dan isi yang dikirim.
import { angka, rupiah } from './util.js';
import { data, baca } from './keadaan.js';
import { SKEMA } from './aturan-skema.js';
import { ambil, daftarIsian, keKolom, pecah, urai } from './aturan-nilai.js';

const DIKETIK = ['teks', 'angka', 'baris'];
const KUNCI_TEMA = ['tema', 'catatan'];

export const awalanDraf = (fitur) => `aturan:${fitur}:`;
export const kunciDraf = (fitur, jalur) => awalanDraf(fitur) + jalur;
/** Draf untuk teks di kolom "Tambah" yang belum menjadi keping. */
export const kunciTambah = (fitur, jalur) => kunciDraf(fitur, `+${jalur}`);
export const isianJalur = (fitur, jalur) => daftarIsian(SKEMA[fitur].bagian).find((x) => x.jalur === jalur);
const tersimpan = (fitur, jalur) => ambil(data().aturan[fitur], jalur);

/** Nilai yang sedang tampil: draf bila sudah disentuh, kalau tidak yang tersimpan. */
export function kini(fitur, jalur) {
  const kunci = kunciDraf(fitur, jalur);
  const { draf } = baca();
  return kunci in draf ? draf[kunci] : tersimpan(fitur, jalur);
}

export const teksKolom = (fitur, x) => {
  const kunci = kunciDraf(fitur, x.jalur);
  const { draf } = baca();
  return String(kunci in draf ? draf[kunci] : keKolom(x, tersimpan(fitur, x.jalur)));
};

/** Daftar keping ditambah teks yang masih ada di kolom "Tambah", tanpa kembar. */
export function kepingLengkap(fitur, jalur) {
  const menunggu = pecah(String(baca().draf[kunciTambah(fitur, jalur)] ?? ''), /[,\n]/);
  return [...new Set([...kini(fitur, jalur), ...menunggu])];
}

function nilaiTema(fitur, x) {
  const tema = tersimpan(fitur, x.jalur).map((t, i) =>
    Object.fromEntries(KUNCI_TEMA.map((k) => [k, String(kini(fitur, `${x.jalur}.${i}.${k}`) ?? t[k]).trim()])));
  return tema.some((t) => !t.tema) ? { galat: 'Tema setiap hari harus diisi.', nilai: tema } : { nilai: tema };
}

function nilaiIsian(fitur, x) {
  if (x.jenis === 'tema') return nilaiTema(fitur, x);
  if (x.jenis === 'keping') return { nilai: kepingLengkap(fitur, x.jalur) };
  return DIKETIK.includes(x.jenis) ? urai(x, teksKolom(fitur, x)) : { nilai: kini(fitur, x.jalur) };
}

const samaIsi = (a, b) => JSON.stringify(a) === JSON.stringify(b);

const disentuh = (fitur, { jenis, jalur }) => {
  const kunci = [kunciDraf(fitur, jalur), kunciTambah(fitur, jalur)];
  return Object.keys(baca().draf).some((k) => kunci.includes(k) || (jenis === 'tema' && k.startsWith(`${kunci[0]}.`)));
};

/** Banyaknya perubahan di satu isian; tema dihitung per kolom yang berubah. */
export function banyakBeda(fitur, x) {
  if (!disentuh(fitur, x)) return 0;
  const asli = tersimpan(fitur, x.jalur);
  const { nilai, galat } = nilaiIsian(fitur, x);
  if (x.jenis === 'tema') return nilai.flatMap((t, i) => KUNCI_TEMA.filter((k) => t[k] !== asli[i][k])).length;
  return Number(Boolean(galat) || !samaIsi(nilai, asli));
}

/** Bagian khusus Pemilik tidak ikut bila yang membuka bukan Pemilik. */
const isianMilik = (fitur) =>
  daftarIsian(SKEMA[fitur].bagian.filter((b) => !b.pemilik || data().saya.peran === 'pemilik'));
export const jumlahUbah = (fitur) => isianMilik(fitur).reduce((n, x) => n + banyakBeda(fitur, x), 0);

/** Isian yang berubah saja, supaya perubahan orang lain di isian lain tidak tertimpa. Mengembalikan {isi} atau {galat, x}. */
export function susunUbahan(fitur, pasang) {
  let isi = {};
  for (const x of isianMilik(fitur).filter((y) => banyakBeda(fitur, y))) {
    const hasil = nilaiIsian(fitur, x);
    if (hasil.galat) return { galat: hasil.galat, x };
    isi = pasang(isi, x.jalur, hasil.nilai);
  }
  return { isi };
}

/** Nilai satu baris dalam kata-kata; kosong berarti belum diisi. */
export function tertulis(fitur, x) {
  if (x.jenis === 'pilih') {
    const v = kini(fitur, x.jalur);
    return x.opsi.find(([o]) => String(o) === String(v))?.[1] ?? x.sebut(v);
  }
  const { nilai, galat } = nilaiIsian(fitur, x);
  if (galat) return teksKolom(fitur, x);
  if (x.jenis === 'baris') return nilai.length ? `${nilai.length} ${x.satuan}` : '';
  if (x.jenis === 'angka') return nilai === null ? '' : (x.rupiah ? rupiah : angka)(nilai);
  return nilai;
}
