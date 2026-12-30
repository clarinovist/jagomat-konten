// Halaman masuk, dialog masuk lagi saat sesi habis, dan Keluar.
import { minta } from './api.js';
import { $, jalankan, toast } from './aksi.js';
import { kosongkan } from './keadaan.js';
import { tutupDialog } from './dialog.js';

let setelahMasuk = () => {};
let setelahKeluar = () => {};
export const aturPindah = ({ masuk, keluar }) => { setelahMasuk = masuk; setelahKeluar = keluar; };

const PESAN_GALAT = {
  401: 'Nama atau sandi salah.',
  429: 'Terlalu banyak percobaan gagal. Coba lagi dalam 15 menit.',
};

function formMasuk({ judul, ket }) {
  return `<form class="kartu" data-form="masuk"><div>
    <svg class="lj" viewBox="0 0 249 52" role="img" aria-label="Jagomat"><use href="#lg-j"/></svg>
    <h1 class="mt8">${judul}</h1><p class="kecil mt8">${ket}</p></div>
    <label>Nama<input name="nama" autocomplete="username" autocapitalize="none" spellcheck="false" required></label>
    <div class="sandi"><label>Sandi<input name="sandi" type="password" autocomplete="current-password" required></label>
    <button type="button" class="tombol" data-aksi="lihat-sandi" aria-pressed="false">Lihat</button></div>
    <p class="pesan-galat" role="alert"></p>
    <button class="tombol utama">Masuk</button>
    <small>Lupa sandi? Minta Pemilik membuatkan yang baru.</small></form>`;
}

const maskot = () =>
  `<img class="mas" src="${new URL('../maskot.png', import.meta.url).pathname}" alt="Maskot Jagomat melambai" width="132" height="132">`;

export const halamanMasuk = () =>
  `<div class="pintu">${maskot()}${formMasuk({ judul: 'Konten Jagomat', ket: 'Masuk untuk membuka jadwal dan berkas konten.' })}</div>`;

/** Sesi habis di tengah kerja: form di dialog supaya ketikan di halaman tidak hilang. */
export function bukaMasukUlang() {
  const el = $('#dlg-masuk');
  if (el.open) return;
  el.innerHTML = formMasuk({ judul: 'Masuk lagi', ket: 'Sesi habis. Ketikan Anda di halaman tetap ada.' });
  el.showModal();
}

function tutupMasukUlang() {
  const el = $('#dlg-masuk');
  if (el.open) el.close();
  el.innerHTML = '';
}

async function kirimMasuk(form, tombolKirim) {
  const nama = form.elements.namedItem('nama').value.trim();
  const sandi = form.elements.namedItem('sandi').value;
  const tempatGalat = $('.pesan-galat', form);
  tempatGalat.textContent = '';
  tombolKirim.disabled = true;
  try {
    await minta('POST', '/api/masuk', { nama, sandi }, { pantauSesi: false });
    form.reset();
    tutupMasukUlang();
    await setelahMasuk();
  } catch (e) {
    console.error('masuk', e.message);
    tempatGalat.textContent = PESAN_GALAT[e.kode] ?? e.message;
  } finally {
    tombolKirim.disabled = false;
  }
}

function keluar(el) {
  jalankan(el, async () => {
    try {
      await minta('POST', '/api/keluar', undefined, { pantauSesi: false });
    } catch (e) {
      if (e.kode !== 401) throw e; // sesi yang sudah habis sama dengan sudah keluar
    }
    kosongkan();
    tutupDialog();
    setelahKeluar();
    toast('Anda sudah keluar');
  });
}

export const formulir = { masuk: kirimMasuk };
export const aksi = {
  keluar,
  'lihat-sandi': (el) => {
    const input = el.closest('form').elements.namedItem('sandi');
    const tampak = input.type === 'password';
    input.type = tampak ? 'text' : 'password';
    el.textContent = tampak ? 'Sembunyikan' : 'Lihat';
    el.setAttribute('aria-pressed', String(tampak));
  },
};
