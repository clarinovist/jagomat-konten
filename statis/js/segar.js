// Menyegarkan data berkala tanpa mengganggu yang sedang dikerjakan.
import { data, baca, gambar } from './keadaan.js';
import { segarkan } from './api.js';
import { segarkanPustaka } from './pustaka-data.js';

const JEDA_MS = 60000;

/** Ada isian di layar yang belum disimpan. */
function adaDraf() {
  const { draf } = baca();
  // Draf kosong tidak dihitung; penggambaran ulang pun tetap memakai nilai drafnya.
  const kunci = Object.keys(draf).filter((k) => draf[k] !== '');
  const diIsian = [...document.querySelectorAll('[data-draf]')].some((el) => kunci.includes(el.dataset.draf));
  return diIsian || [...document.querySelectorAll('[data-awalan-draf]')]
    .some((form) => kunci.some((k) => k.startsWith(form.dataset.awalanDraf)));
}

function sedangDipakai() {
  const fokus = document.activeElement;
  return Boolean(document.querySelector('dialog[open]'))
    || Object.keys(baca().unggahan).length > 0
    || Boolean(fokus?.matches('input, textarea, select'))
    || [...document.querySelectorAll('video')].some((v) => !v.paused)
    || adaDraf();
}

const boleh = () => Boolean(data()) && document.visibilityState === 'visible' && !sedangDipakai();

async function coba() {
  if (!boleh()) return;
  try {
    if (await segarkan(data, boleh)) gambar();
    else await segarkanPustaka(boleh);
  } catch (e) {
    // Sesi habis sudah ditangani api.js; gangguan sambungan dicoba lagi pada giliran berikutnya.
    console.error('segarkan', e.message);
  }
}

export function pasangPenyegar() {
  document.addEventListener('visibilitychange', coba);
  setInterval(coba, JEDA_MS);
}
