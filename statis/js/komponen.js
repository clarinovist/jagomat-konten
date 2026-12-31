// Potongan HTML yang dipakai di banyak halaman. Semua teks dari data di-escape.
import { PF, BENTUK, TAYANG, esc, pendek } from './util.js';
import { nilaiDraf, data } from './keadaan.js';
import { platformKonten, statusKonten, siap, labelStory } from './model.js';

export const lg = (k) => `<svg class="lg" role="img" aria-label="${PF[k]}"><use href="#lg-${k}"/></svg>`;
export const pil = (kelas, isi) => `<span class="pil ${kelas}">${isi}</span>`;
export const pilPf = (k, teks) => pil(k, lg(k) + (teks ?? PF[k]));
export const pilBentuk = (j) => pil(esc(j), BENTUK[j] ?? esc(j));
export function pilStatus(s) {
  if (s === 'Perlu aset') return pil('kurang', s);
  return pil(/ dari /.test(s) ? 'Draf' : esc(s.split(' ')[0]), esc(s));
}
const KELAS_LABEL = { Winning: 'win', 'Tidak winning': 'tdk' };
export const capL = (label) => pil(KELAS_LABEL[label] ?? 'blm', esc(label));
/** Status dan label hasil. Status "Sudah tayang" diwakili labelnya; "N dari M tayang" tetap ditulis. */
export function pilKeadaan({ status, label, arsip }) {
  if (arsip) return pil('', 'Diarsipkan');
  if (!label) return pilStatus(status);
  return (status === TAYANG ? '' : pilStatus(status)) + capL(label);
}
export const pilKonten = (c) => pilKeadaan({ status: statusKonten(c), label: c.label });

export const logos = (c) => `<span class="logos">${platformKonten(c).map(lg).join('')}</span>`;

const atribut = (kamus) =>
  Object.entries(kamus)
    .filter(([, v]) => v !== undefined && v !== null && v !== false)
    .map(([n, v]) => (v === true ? ` ${n}` : ` ${n}="${esc(v)}"`))
    .join('');

/** Tombol beraksi; "data" menjadi atribut data-*. */
export function tombol({ aksi, isi, data: isian = {}, kelas = 'tombol', mati = false, tekan }) {
  const datanya = Object.fromEntries(Object.entries(isian).map(([n, v]) => [`data-${n}`, v]));
  const semua = { type: 'button', class: kelas, 'data-aksi': aksi, ...datanya, disabled: mati };
  const ditekan = tekan === undefined ? '' : ` aria-pressed="${Boolean(tekan)}"`;
  return `<button${atribut(semua)}${ditekan}>${isi}</button>`;
}
/** Tombol pilihan (pil). */
export const pilihan = ({ aksi, v, isi, on, mati, data: isian = {} }) =>
  tombol({ aksi, isi, data: { v, ...isian }, kelas: '', mati, tekan: on });

export function kolom({ label, draf, nilai, jenis = 'text', ...lain }) {
  const isi = draf ? nilaiDraf(draf, nilai) : nilai ?? '';
  return `<label>${label}<input${atribut({ type: jenis, 'data-draf': draf, ...lain })} value="${esc(isi)}"></label>`;
}
export function areaTeks({ label, draf, nilai, ...lain }) {
  const isi = draf ? nilaiDraf(draf, nilai) : nilai ?? '';
  return `<textarea${atribut({ 'aria-label': label, 'data-draf': draf, ...lain })}>${esc(isi)}</textarea>`;
}

const IKON_ATUR = '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/></svg>';
export const tombolAturan = (fitur) => `<a class="tombol" href="#aturan-${fitur}">${IKON_ATUR}Aturan</a>`;

export const kosong = (judul, teks) => `<div class="kosong"><b>${judul}</b>${teks}</div>`;
export const kepala = (judul, sub, aksi = '') =>
  `<div class="kepala"><div><h1>${judul}</h1>${sub ? `<p>${sub}</p>` : ''}</div>${aksi}</div>`;
export const tautanKembali = (hash, teks) => `<a class="kembali" href="#${hash}">${teks}</a>`;

export const videoKah = (b) => /^video|mp4|mov|quicktime/i.test(b.tipe ?? '');
/** Pratinjau berkas; "diam" untuk gambar mini di dalam tombol. */
export function media(b, alt, diam = false) {
  if (!videoKah(b)) return `<img src="${esc(b.url)}" alt="${esc(alt)}" loading="lazy">`;
  const mode = diam ? 'muted' : 'controls';
  const sampul = b.mini ? ` poster="${esc(b.mini)}"` : '';
  return `<video src="${esc(b.url)}"${sampul} ${mode} preload="metadata" playsinline aria-label="${esc(alt)}"></video>`;
}

/** Gambar kecil bila sudah ada; kalau belum, pratinjau dari berkas aslinya. */
export const mediaKecil = (b, alt) =>
  (b.mini ? `<img src="${esc(b.mini)}" alt="${esc(alt)}" loading="lazy">` : media(b, alt, true));

/** Kaki daftar panjang: jumlah, kemajuan, "Tampilkan N lagi", dan "Kembali ke atas". */
export function kakiDaftar({ tampil, total, per, nama, aksi, mati }) {
  const maju = tampil < total
    ? `<div class="maju" aria-hidden="true"><i data-lebar="${Math.round((tampil / total) * 100)}"></i></div>` : '';
  const lagi = tampil < total
    ? tombol({ aksi, isi: `Tampilkan ${Math.min(per, total - tampil)} lagi`, kelas: 'tombol utama', mati }) : '';
  const atas = total > 6 ? tombol({ aksi: 'ke-atas', isi: 'Kembali ke atas' }) : '';
  return `<div class="bawah"><p class="kecil">Menampilkan ${tampil} dari ${total} ${nama}</p>${maju}<div class="aksi">${lagi}${atas}</div></div>`;
}

const barisDasar = ({ aksi, id, pf, tgl, jam, judul, ket, kanan }) =>
  `<button type="button" class="baris" data-aksi="${aksi}" data-v="${esc(id)}"${pf ? ` data-pf="${pf}"` : ''}>
    <span class="tgl"><b>${tgl ? pendek(tgl) : 'Tanpa'}</b>${tgl ? esc(jam) : 'tanggal'}</span>
    <span><b>${esc(judul)}</b><small>${esc(ket)}</small></span>
    <span class="kanan">${kanan}</span></button>`;

export const baris = (c, ket, pf) =>
  barisDasar({
    aksi: 'buka-konten', id: c.id, pf, tgl: c.tgl, jam: c.jam, judul: c.judul,
    ket: ket || [c.kode, BENTUK[c.bentuk]].filter(Boolean).join(', '),
    kanan: logos(c) + pilKonten(c),
  });

export function barisStory(s, ket) {
  const label = labelStory(data(), s);
  return barisDasar({
    aksi: 'buka-story', id: s.tgl, tgl: s.tgl, jam: s.jam, judul: `Story: ${s.tema}`,
    ket: ket || (siap(s) ? s.catatan : s.status === TAYANG ? '' : 'Belum ada aset'),
    kanan: `<span class="logos">${lg('ig')}</span>${pilStatus(label)}`,
  });
}
