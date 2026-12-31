// Potongan yang dipakai kalender, daftar, dan dialog isi satu hari di halaman Jadwal.
import { BENTUK, HARI, STATUS, TAYANG, esc, hariKe, judulRingkas, pendek } from './util.js';
import { data, ui } from './keadaan.js';
import { platformKonten, statusKonten, storyHari, keadaanStory, urutJadwal } from './model.js';
import { capL, logos, pil, tombol } from './komponen.js';
import { bukaDialog } from './dialog.js';

export const kontenTersaring = () => {
  const { filter } = ui();
  return urutJadwal(data().konten.filter((c) => filter === 'semua' || platformKonten(c).includes(filter)));
};
export const pakaiStory = () => ['semua', 'ig'].includes(ui().filter);
export const storyTgl = (tgl) => {
  const s = storyHari(data(), tgl);
  return { s, keadaan: keadaanStory(data(), s) };
};

const KELAS_STATUS = { [STATUS[0]]: 'draf', [STATUS[1]]: 'terjadwal', [TAYANG]: 'tayang' };
/** "N dari M tayang" tidak punya kelas sendiri di STATUS, jadi disebut "sebagian". */
export const kelasStatus = (status) => KELAS_STATUS[status] ?? 'sebagian';
export const titik = (status) => `<i class="titik ${kelasStatus(status)}" role="img" aria-label="${esc(status)}"></i>`;
const LABEL_TAMPIL = ['Winning', 'Tidak winning'];

/** Satu konten sebagai baris; "kode" hanya ditulis di daftar tanpa tanggal. */
export function barisAcara(c, denganKode = false) {
  const status = statusKonten(c);
  const sebagian = kelasStatus(status) === 'sebagian' ? pil('Draf', esc(status)) : '';
  const label = LABEL_TAMPIL.includes(c.label) ? capL(c.label) : '';
  const kode = denganKode && c.kode ? `<small>${esc(c.kode)}</small>` : '';
  return `<button type="button" class="baris-acara" data-aksi="buka-konten" data-v="${esc(c.id)}">
    ${titik(status)}<time>${c.tgl ? esc(c.jam) : ''}</time><span><b>${esc(judulRingkas(c.judul))}</b>${kode}</span>
    <span class="ujung">${sebagian}${label}<span class="bentuk ${esc(c.bentuk)}">${BENTUK[c.bentuk] ?? ''}</span>${logos(c)}</span></button>`;
}

const KET_STORY = { siap: 'Aset siap', kosong: 'Kosong', libur: 'Libur' };
export function barisStoryHari(tgl) {
  const { s, keadaan } = storyTgl(tgl);
  const ket = s.status === TAYANG ? esc(TAYANG) : KET_STORY[keadaan] ?? pil('kurang', 'Perlu aset');
  return `<button type="button" class="baris-acara" data-aksi="buka-story" data-v="${tgl}">
    <i class="cincin ${keadaan}"></i><time>${esc(s.jam)}</time><span><b>Story: ${esc(s.tema)}</b></span><span class="ujung">${ket}</span></button>`;
}

function dialogDaftar(judul, ket, isi) {
  bukaDialog(`<div class="kepala rapat"><div><h2 id="djudul">${judul}</h2><small>${ket}</small></div>
    ${tombol({ aksi: 'dialog-tutup', isi: 'Tutup', kelas: 'tombol salin' })}</div><div class="isi-hari">${isi}</div>`);
}

function bukaHari(el) {
  const tgl = el.dataset.v;
  const isi = kontenTersaring().filter((c) => c.tgl === tgl);
  const tayang = isi.filter((c) => statusKonten(c) === TAYANG).length;
  const ket = isi.length ? `${isi.length} konten, ${tayang} sudah tayang` : 'Belum ada konten';
  dialogDaftar(`${HARI[hariKe(tgl)]}, ${pendek(tgl)}`, ket,
    isi.map((c) => barisAcara(c)).join('') + (pakaiStory() ? barisStoryHari(tgl) : ''));
}

function bukaTanpaTanggal() {
  const isi = kontenTersaring().filter((c) => !c.tgl);
  dialogDaftar('Belum bertanggal', 'Buka kontennya, lalu tekan Ubah jadwal', isi.map((c) => barisAcara(c, true)).join(''));
}

export const aksi = { 'buka-hari': bukaHari, 'buka-tanpa-tanggal': bukaTanpaTanggal };
