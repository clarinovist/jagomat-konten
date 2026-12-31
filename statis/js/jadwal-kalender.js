// Kalender lima minggu yang ringkas: beberapa konten per hari, sisanya lewat dialog isi satu hari.
import { BENTUK, HARI, TAYANG, esc, judulRingkas, pendek } from './util.js';
import { data } from './keadaan.js';
import { statusKonten } from './model.js';
import { capL, logos, tombol } from './komponen.js';
import { kelasStatus, kontenTersaring, pakaiStory, storyTgl, titik } from './jadwal-butir.js';

const MAKS_PER_SEL = 3;
const BENTUK_SINGKAT = { ...BENTUK, soal: 'Soal' };

/** Yang belum tayang didahulukan. Satu konten berlebih tetap ditulis: tempatnya sama dengan tombol "1 lagi". */
export function pilihTampil(isi) {
  if (isi.length <= MAKS_PER_SEL + 1) return isi;
  const sudah = (c) => statusKonten(c) === TAYANG;
  const dipilih = [...isi.filter((c) => !sudah(c)), ...isi.filter(sudah)].slice(0, MAKS_PER_SEL);
  return isi.filter((c) => dipilih.includes(c));
}

function acara(c) {
  const status = statusKonten(c);
  const kelas = kelasStatus(status);
  const judul = esc(judulRingkas(c.judul));
  const ket = [
    kelas === 'sebagian' ? `<span>${esc(status)}</span>` : '', c.label === 'Winning' ? capL('Winning') : '',
  ].join('');
  const sebut = [status, c.label, `${BENTUK[c.bentuk] ?? ''} pukul ${c.jam}`].filter(Boolean).map(esc).join(', ');
  return `<button type="button" class="acara ${kelas}" data-aksi="buka-konten" data-v="${esc(c.id)}" title="${judul}" aria-label="${sebut}, ${judul}">
    <span class="meta">${titik(status)}<span>${esc(c.jam)}</span><span class="bentuk ${esc(c.bentuk)}">${BENTUK_SINGKAT[c.bentuk] ?? ''}</span>${logos(c)}</span>
    <span class="judul-acara">${judul}</span>${ket ? `<span class="ket-acara">${ket}</span>` : ''}</button>`;
}

const SEBUT_STORY = { siap: 'aset siap', dekat: 'perlu aset', perlu: 'perlu aset' };
function tandaStory(tgl) {
  const { s, keadaan } = storyTgl(tgl);
  if (!pakaiStory() || !SEBUT_STORY[keadaan]) return '';
  const sebut = esc(`Story ${pendek(tgl)}: ${s.tema}, ${SEBUT_STORY[keadaan]}`);
  return `<button type="button" class="tanda-story ${keadaan}" data-aksi="buka-story" data-v="${tgl}" title="${sebut}" aria-label="${sebut}"><i class="cincin ${keadaan}"></i>Story</button>`;
}

function sel(tgl, awal, konten) {
  const kini = data().hari_ini;
  const isi = konten.filter((c) => c.tgl === tgl);
  const tampil = pilihTampil(isi);
  const nomor = tgl === kini ? 'Hari ini' : tgl.endsWith('-01') || tgl === awal ? pendek(tgl) : Number(tgl.slice(8));
  const waktu = tgl === kini ? ' kini' : tgl < kini ? ' lewat' : '';
  const sisa = isi.length - tampil.length;
  return `<div class="sel-hari${waktu}"><header><button type="button" class="tgl-hari" data-aksi="buka-hari" data-v="${tgl}" aria-label="Isi ${pendek(tgl)}">${nomor}</button>${tandaStory(tgl)}</header>
    ${tampil.map(acara).join('')}${sisa ? tombol({ aksi: 'buka-hari', isi: `${sisa} lagi`, kelas: 'lagi', data: { v: tgl } }) : ''}</div>`;
}

export function kalender(minggu) {
  const konten = kontenTersaring();
  const judul = HARI.map((h) => `<div class="nama-hari">${h}</div>`).join('');
  return `<div class="kalender">${judul}${minggu.flat().map((tgl) => sel(tgl, minggu[0][0], konten)).join('')}</div>`;
}
