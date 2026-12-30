// Aksi tab Pustaka: cari, saring, muat lagi, dan buka dengan posisi gulir yang diingat.
import { baca, setPustaka, ubahUI, ui, gambar, SARING_AWAL, PER_PUSTAKA } from './keadaan.js';
import { $ } from './aksi.js';
import { pastikanPustaka } from './pustaka-data.js';

const JEDA_KETIK_MS = 250;
let jeda = 0;

function ubahSaring(tambalan) {
  const { saring } = baca().pustaka;
  setPustaka({ saring: { ...saring, ...tambalan }, n: PER_PUSTAKA });
}

function ketikCari(el) {
  ubahSaring({ cari: el.value });
  clearTimeout(jeda);
  jeda = setTimeout(gambar, JEDA_KETIK_MS);
}

function pilih(el) {
  const { bidang, v } = el.dataset;
  if (bidang === 'lihat') setPustaka({ lihat: v });
  else if (bidang === 'urut') setPustaka({ urut: v, n: PER_PUSTAKA });
  else ubahSaring({ [bidang]: v, ...(bidang === 'th' && { bl: '' }) });
  gambar();
}

function bukaTutup() {
  const { buka } = baca().pustaka;
  setPustaka({ buka: !buka });
  gambar();
  const cari = $('.cari');
  if (buka && cari.getBoundingClientRect().top < 0) cari.scrollIntoView();
}

/** Tambah satu halaman lalu pindahkan fokus ke butir baru yang pertama. */
async function muatLagi() {
  const { n, hasil } = baca().pustaka;
  const lama = hasil.butir.length;
  setPustaka({ n: n + PER_PUSTAKA });
  const selesai = pastikanPustaka();
  gambar();
  await selesai;
  document.querySelectorAll('#pisi article')[lama]?.querySelector('button')?.focus({ preventScroll: true });
}

function buka(el) {
  setPustaka({ asal: true, gulir: scrollY });
  const { filter } = ui();
  ubahUI({ pf: filter === 'semua' ? 'ig' : filter, ubah: null });
  location.hash = `konten-${el.dataset.v}`;
}

export const ketik = { 'pustaka-cari': ketikCari };
export const aksi = {
  pst: pilih,
  'pst-buka': bukaTutup,
  'pst-hapus': () => {
    ubahSaring(SARING_AWAL);
    gambar();
    $('#pcari')?.focus({ preventScroll: true });
  },
  'pustaka-lagi': muatLagi,
  'pustaka-coba': () => {
    setPustaka({ diminta: null });
    gambar();
  },
  'buka-pustaka': buka,
};
