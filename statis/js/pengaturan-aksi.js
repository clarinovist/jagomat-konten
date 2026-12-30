// Ganti sandi sendiri dan pindah bagian di Pengaturan.
import { setUI } from './keadaan.js';
import { kirim } from './api.js';
import { jalankan, toast, galat } from './aksi.js';

const SANDI_MIN = 10;

function gantiSandi(form, tombolKirim) {
  const lama = form.elements.namedItem('lama').value;
  const baru = form.elements.namedItem('baru').value;
  if (baru.length < SANDI_MIN) { galat(`Sandi baru minimal ${SANDI_MIN} karakter.`); return; }
  jalankan(tombolKirim, async () => {
    await kirim('POST', '/api/sandi', { lama, baru });
    form.reset();
    toast('Sandi diganti');
  });
}

export const formulir = { sandi: gantiSandi };
export const aksi = { 'tab-atur': (el) => setUI({ tabAtur: el.dataset.v }) };
