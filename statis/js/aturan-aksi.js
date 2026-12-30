// Menyimpan dan mengembalikan aturan.
import { data, gambar, ubahUI, simpanDraf, hapusDraf, baca } from './keadaan.js';
import { kirim } from './api.js';
import { jalankan, toast, galat } from './aksi.js';
import { konfirmasi } from './dialog.js';
import { SKEMA } from './aturan-skema.js';
import { ambil, pasang, urai, keKolom, daftarIsian } from './aturan-nilai.js';
import { kini, kunciDraf, awalanDraf } from './aturan.js';

const fiturDari = (el) => el.closest('form').dataset.fitur;
const isianJalur = (fitur, jalur) => daftarIsian(SKEMA[fitur].bagian).find((x) => x.jalur === jalur);

function catat(el, nilaiBaru) {
  const fitur = fiturDari(el);
  const { jalur } = el.dataset;
  simpanDraf(kunciDraf(fitur, jalur), nilaiBaru(fitur, jalur));
  gambar();
}

function pilihSatu(el) {
  catat(el, (fitur, jalur) => {
    const opsi = isianJalur(fitur, jalur).opsi.map(([v]) => v);
    const semua = [...opsi, ambil(data().aturan[fitur], jalur)];
    return semua.find((v) => String(v) === el.dataset.v);
  });
}

function pilihBanyak(el) {
  catat(el, (fitur, jalur) => {
    const v = Number(el.dataset.v);
    const lama = kini(fitur, jalur);
    return lama.includes(v) ? lama.filter((x) => x !== v) : [...lama, v].sort((a, b) => a - b);
  });
}

/** Isian yang diketik: ambil drafnya, atau nilai tersimpan bila belum disentuh. */
function nilaiKetik(fitur, x) {
  const kunci = kunciDraf(fitur, x.jalur);
  const { draf } = baca();
  return urai(x, kunci in draf ? draf[kunci] : String(keKolom(x, ambil(data().aturan[fitur], x.jalur))));
}

function nilaiTema(fitur, x) {
  const tema = data().aturan[fitur][x.jalur].map((t, i) =>
    Object.fromEntries(['tema', 'catatan'].map((k) => [k, String(kini(fitur, `${x.jalur}.${i}.${k}`) ?? t[k]).trim()])));
  return tema.some((t) => !t.tema) ? { galat: 'Tema setiap hari harus diisi.' } : { nilai: tema };
}

function nilaiIsian(fitur, x) {
  if (x.jenis === 'tema') return nilaiTema(fitur, x);
  if (['pilih', 'banyak', 'saklar'].includes(x.jenis)) return { nilai: kini(fitur, x.jalur) };
  return nilaiKetik(fitur, x);
}

/** Ada draf untuk isian ini (tema menyimpan draf per hari, mis. "tema.0.tema"). */
function disentuh(fitur, x) {
  const kunci = kunciDraf(fitur, x.jalur);
  return Object.keys(baca().draf).some((k) => k === kunci || k.startsWith(`${kunci}.`));
}

/**
 * Susun isi PATCH dari isian yang disentuh saja, supaya perubahan orang lain di isian lain tidak tertimpa.
 * Bagian khusus Pemilik tidak ikut bila yang menyimpan bukan Pemilik.
 */
function susun(fitur) {
  const pemilik = data().saya.peran === 'pemilik';
  const isian = daftarIsian(SKEMA[fitur].bagian.filter((b) => !b.pemilik || pemilik)).filter((x) => disentuh(fitur, x));
  let isi = {};
  for (const x of isian) {
    const hasil = nilaiIsian(fitur, x);
    if (hasil.galat) return hasil;
    isi = pasang(isi, x.jalur, hasil.nilai);
  }
  return { isi };
}

function selesai(fitur, pesan) {
  hapusDraf(awalanDraf(fitur));
  if (fitur === 'home') ubahUI({ rentang: null });
  gambar();
  toast(pesan);
}

async function simpan(form, tombolKirim) {
  const { fitur } = form.dataset;
  const { isi, galat: sebab } = susun(fitur);
  if (sebab) { galat(sebab); return; }
  await jalankan(tombolKirim, async () => {
    await kirim('PATCH', `/api/aturan/${fitur}`, isi);
    selesai(fitur, 'Aturan tersimpan');
    location.hash = SKEMA[fitur].balik;
  });
}

function bawaan(el) {
  const fitur = el.dataset.v;
  konfirmasi({
    judul: 'Kembalikan bawaan?',
    pesan: `${SKEMA[fitur].judul} kembali ke isi bawaan. Isian yang belum disimpan ikut hilang.`,
    ya: 'Ya, kembalikan',
    saatYa: async () => {
      await kirim('DELETE', `/api/aturan/${fitur}`);
      selesai(fitur, 'Aturan kembali ke bawaan');
    },
  });
}

export const formulir = { aturan: simpan };
export const aksi = {
  'aturan-pilih': pilihSatu,
  'aturan-banyak': pilihBanyak,
  'aturan-saklar': (el) => catat(el, (fitur, jalur) => !kini(fitur, jalur)),
  'aturan-bawaan': bawaan,
};
