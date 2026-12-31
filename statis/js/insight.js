// Formulir insight untuk konten (per platform) dan story.
import { kirim } from './api.js';
import { jalankan, toast, galat } from './aksi.js';
import { gambar, hapusDraf } from './keadaan.js';
import { kolom } from './komponen.js';
import { esc, pendek } from './util.js';
import { pastikanStory } from './simpan-story.js';

export const ISIAN = {
  ig: [['reach', 'Jangkauan'], ['view', 'Tayangan'], ['like', 'Suka'], ['komen', 'Komentar'], ['simpan', 'Disimpan'], ['bagi', 'Dibagikan']],
  tt: [['view', 'Tayangan'], ['like', 'Suka'], ['komen', 'Komentar'], ['simpan', 'Disimpan'], ['bagi', 'Dibagikan']],
  yt: [['view', 'Tayangan'], ['like', 'Suka'], ['komen', 'Komentar'], ['tonton', 'Rata-rata ditonton (%)'], ['subs', 'Subscriber baru']],
  story: [['view', 'Tayangan'], ['balas', 'Balasan'], ['ketuk', 'Ketukan tautan']],
};

const SUMBER = { ig: 'Instagram', yt: 'YouTube', tt: 'TikTok', story: 'Instagram' };
const angka = (n) => Number(n).toLocaleString('id-ID');

/** Angka yang hanya ditampilkan; yang belum ada tidak ikut. */
export function daftarAngka(kunciPf, nilai) {
  const isi = ISIAN[kunciPf].filter(([x]) => nilai?.[x] !== undefined)
    .map(([x, label]) => `<div><dt>${label}</dt><dd>${angka(nilai[x])}</dd></div>`).join('');
  return isi ? `<dl class="angka-api">${isi}</dl>` : '';
}

function bagianOtomatis(kunciPf, nilai, otomatis) {
  const terkunci = Object.fromEntries(Object.entries(nilai ?? {}).filter(([x]) => x in otomatis));
  if (!Object.keys(terkunci).length) return '';
  const terbaru = Object.values(otomatis).sort().at(-1);
  return `${daftarAngka(kunciPf, terkunci)}<small class="blokir">Otomatis dari ${SUMBER[kunciPf]}, diperbarui ${esc(pendek(terbaru))}. Tidak bisa diubah.</small>`;
}

/** jenis: 'konten' (dengan pf) atau 'story'. otomatis: {kolom dari API: tanggal ambil}, hanya ditampilkan. */
export function formInsight({ jenis, ref, pf, nilai, otomatis = {}, judul, ket = '', tambahan = '' }) {
  const kunciPf = jenis === 'story' ? 'story' : pf;
  const kepala = `<h2>${judul}</h2>${ket ? `<small class="blokir mt8">${ket}</small>` : ''}${bagianOtomatis(kunciPf, nilai, otomatis)}`;
  const manual = ISIAN[kunciPf].filter(([x]) => !(x in otomatis));
  if (!manual.length) return `<section class="kartu">${kepala}${tambahan}</section>`;
  const isian = manual
    .map(([x, label]) => kolom({
      label, jenis: 'number', name: x, min: 0, max: x === 'tonton' ? 100 : null,
      step: x === 'tonton' ? 'any' : 1, inputmode: x === 'tonton' ? 'decimal' : 'numeric',
      draf: `ins:${jenis}:${ref}:${kunciPf}:${x}`, nilai: nilai?.[x],
    }))
    .join('');
  return `<form class="kartu" data-form="insight" data-jenis="${jenis}" data-ref="${ref}" data-pf="${pf ?? ''}">
    ${kepala}<div class="isian">${isian}</div>${tambahan}
    <button class="tombol utama">Simpan insight</button></form>`;
}

async function simpan(form, tombolKirim) {
  const { jenis, ref, pf } = form.dataset;
  const kunciPf = jenis === 'story' ? 'story' : pf;
  const nilai = Object.fromEntries(
    ISIAN[kunciPf].map(([x]) => [x, form.elements[x]?.value ?? '']).filter(([, v]) => v !== '').map(([x, v]) => [x, Number(v)]));
  const adaOtomatis = ISIAN[kunciPf].some(([x]) => !form.elements[x]);
  if (!Object.keys(nilai).length && !adaOtomatis) { galat('Isi minimal satu angka dulu.'); return; }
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
