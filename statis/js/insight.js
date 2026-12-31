// Formulir insight untuk konten (per platform) dan story.
import { kirim } from './api.js';
import { jalankan, toast, galat } from './aksi.js';
import { gambar, hapusDraf } from './keadaan.js';
import { kolom } from './komponen.js';
import { pastikanStory } from './simpan-story.js';

export const ISIAN = {
  ig: [['reach', 'Jangkauan'], ['view', 'Tayangan'], ['like', 'Suka'], ['komen', 'Komentar'], ['simpan', 'Disimpan'], ['bagi', 'Dibagikan']],
  tt: [['view', 'Tayangan'], ['like', 'Suka'], ['komen', 'Komentar'], ['simpan', 'Disimpan'], ['bagi', 'Dibagikan']],
  yt: [['view', 'Tayangan'], ['like', 'Suka'], ['komen', 'Komentar'], ['tonton', 'Rata-rata ditonton (%)'], ['subs', 'Subscriber baru']],
  story: [['view', 'Tayangan'], ['balas', 'Balasan'], ['ketuk', 'Ketukan tautan']],
};

/** jenis: 'konten' (dengan pf) atau 'story'. */
export function formInsight({ jenis, ref, pf, nilai, judul, ket = '', tambahan = '' }) {
  const kunciPf = jenis === 'story' ? 'story' : pf;
  const isian = ISIAN[kunciPf]
    .map(([x, label]) => kolom({
      label, jenis: 'number', name: x, min: 0, max: x === 'tonton' ? 100 : null,
      step: x === 'tonton' ? 'any' : 1, inputmode: x === 'tonton' ? 'decimal' : 'numeric',
      draf: `ins:${jenis}:${ref}:${kunciPf}:${x}`, nilai: nilai?.[x],
    }))
    .join('');
  return `<form class="kartu" data-form="insight" data-jenis="${jenis}" data-ref="${ref}" data-pf="${pf ?? ''}">
    <h2>${judul}</h2>${ket ? `<small class="blokir mt8">${ket}</small>` : ''}<div class="isian">${isian}</div>${tambahan}
    <button class="tombol utama">Simpan insight</button></form>`;
}

async function simpan(form, tombolKirim) {
  const { jenis, ref, pf } = form.dataset;
  const kunciPf = jenis === 'story' ? 'story' : pf;
  const nilai = Object.fromEntries(
    ISIAN[kunciPf].map(([x]) => [x, form.elements[x].value]).filter(([, v]) => v !== '').map(([x, v]) => [x, Number(v)]));
  if (!Object.keys(nilai).length) { galat('Isi minimal satu angka dulu.'); return; }
  await jalankan(tombolKirim, async () => {
    if (jenis === 'story') await pastikanStory(ref);
    const isi = jenis === 'story' ? { jenis, ref, nilai } : { jenis, ref: Number.isNaN(Number(ref)) ? ref : Number(ref), platform: pf, nilai };
    await kirim('PUT', '/api/insight', isi);
    hapusDraf(`ins:${jenis}:${ref}:${kunciPf}:`);
    gambar();
    toast('Insight tersimpan');
  });
}

export const formulir = { insight: simpan };
