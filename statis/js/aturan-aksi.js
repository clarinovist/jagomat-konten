// Mengubah, menyimpan, dan mengembalikan aturan.
import { data, gambar, ui, ubahUI, simpanDraf, hapusDraf } from './keadaan.js';
import { kirim } from './api.js';
import { $, jalankan, toast, galat, hapusGalat } from './aksi.js';
import { konfirmasi } from './dialog.js';
import { SKEMA } from './aturan-skema.js';
import { ambil, pasang } from './aturan-nilai.js';
import {
  awalanDraf, isianJalur, jumlahUbah, kepingLengkap, kini, kunciDraf, kunciTambah, susunUbahan,
} from './aturan-draf.js';
import { teksUbahan } from './aturan.js';

const fiturDari = (el) => el.closest('form').dataset.fitur;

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

const isianTerbuka = () => $('.butir-isi input, .butir-isi textarea');

function buka(el) {
  const { jalur } = el.dataset;
  ubahUI({ bukaAturan: ui().bukaAturan === jalur ? '' : jalur });
  gambar();
  isianTerbuka()?.focus({ preventScroll: true });
}

const kolomTambah = (jalur) => $(`[data-enter][data-jalur="${jalur}"]`);

function tambahKeping(fitur, jalur) {
  simpanDraf(kunciDraf(fitur, jalur), kepingLengkap(fitur, jalur));
  simpanDraf(kunciTambah(fitur, jalur), '');
  gambar();
  kolomTambah(jalur).focus({ preventScroll: true });
}

function hapusKeping(el) {
  const { jalur } = el.dataset;
  catat(el, (fitur) => kini(fitur, jalur).filter((k) => k !== el.dataset.v));
  kolomTambah(jalur).focus({ preventScroll: true });
}

function lupakan(fitur) {
  hapusDraf(awalanDraf(fitur));
  ubahUI({ bukaAturan: '' });
  hapusGalat();
  gambar();
}

function selesai(fitur, pesan) {
  if (fitur === 'home') ubahUI({ rentang: null });
  lupakan(fitur);
  toast(pesan);
}

/** Buka baris yang salah isi supaya langsung bisa dibetulkan. */
function tunjukkan(x, sebab) {
  if (x.jenis !== 'tema') ubahUI({ bukaAturan: x.jalur });
  gambar();
  galat(sebab);
}

async function simpan(form, tombolKirim) {
  const { fitur } = form.dataset;
  if (!jumlahUbah(fitur)) return;
  const { isi, galat: sebab, x } = susunUbahan(fitur, pasang);
  if (sebab) { tunjukkan(x, sebab); return; }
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

/** Selagi mengetik halaman tidak digambar ulang, jadi bilah simpannya diperbarui sendiri. */
function perbaruiBilah(el) {
  const n = jumlahUbah(fiturDari(el));
  const bilah = $('.bilah-simpan');
  bilah.hidden = !n;
  $('span', bilah).textContent = teksUbahan(n);
}

export const formulir = { aturan: simpan };
export const ketik = { aturan: perbaruiBilah };
export const aksi = {
  'aturan-buka': buka,
  'aturan-pilih': pilihSatu,
  'aturan-banyak': pilihBanyak,
  'aturan-saklar': (el) => catat(el, (fitur, jalur) => !kini(fitur, jalur)),
  'aturan-tambah': (el) => tambahKeping(fiturDari(el), el.dataset.jalur),
  'aturan-hapus': hapusKeping,
  'aturan-batal': (el) => lupakan(el.dataset.v),
  'aturan-bawaan': bawaan,
};
