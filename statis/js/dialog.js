// Satu dialog untuk konfirmasi dan formulir kecil.
import { $, jalankan } from './aksi.js';
import { esc } from './util.js';

let lanjut = null;

export function bukaDialog(html) {
  const el = $('#dlg');
  delete el.dataset.tetap; // pemanggil menandai dialog yang tidak boleh tertutup tanpa sengaja
  el.innerHTML = `${html}<p class="pesan-galat" role="alert"></p>`;
  if (!el.open) el.showModal();
}

export function tutupDialog() {
  const el = $('#dlg');
  lanjut = null;
  if (el.open) el.close();
  el.innerHTML = '';
}

export const tombolDialog = (ya, kelas = 'utama') =>
  `<div class="aksi"><button type="button" class="tombol ${kelas}" data-aksi="dialog-ya">${ya}</button>
  <button type="button" class="tombol" data-aksi="dialog-tutup">Batal</button></div>`;

/** judul dan pesan sudah harus aman (di-escape). saatYa boleh mengembalikan 'tetap' agar dialog tidak ditutup. */
export function konfirmasi({ judul, pesan, ya, saatYa, kelas }) {
  bukaDialog(`<h2 id="djudul">${judul}</h2><p class="mt12">${pesan}</p>${tombolDialog(ya, kelas)}`);
  lanjut = saatYa;
}

/** Nilai tombol pilihan yang sedang ditekan di dalam satu grup dialog. */
export const terpilih = (akar, grup) => $(`[data-grup="${grup}"] [aria-pressed="true"]`, akar)?.dataset.v;

export const grupPilihan = (grup, pilihan, dipilih) =>
  `<div class="pilih" data-grup="${grup}">${pilihan
    .map(([v, isi]) => `<button type="button" data-aksi="pilih-satu" data-v="${esc(v)}" aria-pressed="${String(v) === String(dipilih)}">${isi}</button>`)
    .join('')}</div>`;

export const aksi = {
  'dialog-tutup': () => tutupDialog(),
  'dialog-ya': (el) =>
    jalankan(el, async () => {
      if ((await lanjut?.()) !== 'tetap') tutupDialog();
    }),
  'pilih-satu': (el) => {
    el.parentElement.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b === el)));
  },
};
