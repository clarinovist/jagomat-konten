// Kartu "Cek otomatis" di detail konten: syarat dan pengingat dari Aturan jadwal.
import { esc } from './util.js';
import { data } from './keadaan.js';
import { periksa } from './syarat.js';

export function kartuCek(c, k) {
  const aturan = data().aturan.jadwal;
  const syarat = periksa(aturan, c, k).map((x) => `<li class="${x.ok ? '' : 'x'}">${esc(x.teks)}</li>`);
  const ingat = aturan.pengingat.map((t) => `<li class="d">${esc(t)}</li>`);
  return `<section class="kartu"><h2>Cek otomatis</h2><ul class="cek">${[...syarat, ...ingat].join('')}</ul></section>`;
}
