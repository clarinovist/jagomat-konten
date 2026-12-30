// Tab Pustaka di Bank: cari, saringan, dan daftar semua konten kita.
import { PF, SEMUA_PF, BENTUK, STATUS, esc, namaBulan } from './util.js';
import { data, baca, PER_PUSTAKA } from './keadaan.js';
import { lg, kosong, kakiDaftar, pilihan, tombol } from './komponen.js';
import { kunciSaring, pastikanPustaka } from './pustaka-data.js';
import { daftarPustaka } from './pustaka-butir.js';

const ARSIP = 'Diarsipkan';
const SEMUA_STATUS = [...STATUS, ARSIP];
const HASIL = [['semua', 'Semua'], ['winning', 'Winning'], ['Tidak winning', 'Tidak winning'], ['Belum dinilai', 'Belum dinilai']];

/** Tombol pilihan; "bidang" adalah kunci saringan (atau urut/lihat). */
const grup = (nama, bidang, opsi, nilai) => {
  const isi = opsi.map(([v, teks]) => pilihan({ aksi: 'pst', v, isi: teks, on: nilai === v, data: { bidang } })).join('');
  return `<div class="pilih" role="group" aria-label="${nama}">${isi}</div>`;
};
const berjudul = (nama, bidang, opsi, nilai) => `<h3>${nama}</h3>${grup(nama, bidang, [['', 'Semua'], ...opsi], nilai)}`;

function barisCari({ saring, buka }) {
  const n = [saring.bentuk, saring.pf, saring.kel, saring.th, SEMUA_STATUS.includes(saring.st)].filter(Boolean).length;
  return `<div class="cari"><label>Cari konten<input type="search" id="pcari" data-kunci="pcari" data-ketik="pustaka-cari"
      maxlength="200" placeholder="Judul, kode, atau isi caption" value="${esc(saring.cari)}"></label>
    <button type="button" class="tombol" data-aksi="pst-buka" aria-expanded="${buka}">Saring${n ? ` (${n})` : ''}</button></div>`;
}

/** Jumlah per bulan dari server tidak ikut saringan bulan, jadi bisa dipakai untuk pilihan bulan. */
function grupWaktu({ saring, hasil }) {
  const tahun = [...new Set([...(hasil?.tahun ?? []), saring.th])].filter(Boolean).sort().reverse();
  const adaBulan = Object.keys(hasil?.bulan ?? {}).filter((b) => b.startsWith(saring.th));
  const bulan = [...new Set([...adaBulan, saring.bl])].filter(Boolean).sort();
  return berjudul('Tahun tayang', 'th', tahun.map((t) => [t, esc(t)]), saring.th)
    + (saring.th ? berjudul('Bulan', 'bl', bulan.map((b) => [b, namaBulan(b, true)]), saring.bl) : '');
}

function panel(p) {
  const { saring, hasil } = p;
  const status = [['semua', 'Semua'], ...SEMUA_STATUS.map((s) => [s, s])];
  const isi = hasil && p.kunci === kunciSaring(p) ? `Lihat ${hasil.jumlah} konten` : 'Lihat konten';
  return `<section class="kartu saring"><h3>Status</h3>${grup('Status', 'st', status, saring.st)}
    ${berjudul('Bentuk', 'bentuk', Object.entries(BENTUK), saring.bentuk)}
    ${berjudul('Platform', 'pf', SEMUA_PF.map((k) => [k, lg(k) + PF[k]]), saring.pf)}
    ${berjudul('Kelompok', 'kel', data().aturan.bank.kelompok.map((k) => [k, esc(k)]), saring.kel)}
    ${grupWaktu(p)}<div class="aksi mt18">${tombol({ aksi: 'pst-buka', isi, kelas: 'tombol utama' })}</div></section>`;
}

const alat = ({ saring, urut, lihat }) => `<div class="alat">${grup('Hasil', 'st', HASIL, saring.st)}
  ${grup('Urutkan', 'urut', [['baru', 'Terbaru'], ['hasil', 'Hasil terbaik']], urut)}
  ${grup('Tampilan', 'lihat', [['kartu', 'Kartu'], ['daftar', 'Daftar']], lihat)}</div>`;

const adaSaringan = ({ st, cari, bentuk, pf, kel, th }) => Boolean(cari || bentuk || pf || kel || th || st !== 'semua');

const galatMuat = (pesan) => `<div class="peringatan mb14" role="alert">Gagal memuat Pustaka. ${esc(pesan)}
  <div class="aksi">${tombol({ aksi: 'pustaka-coba', isi: 'Coba lagi' })}</div></div>`;

function kepalaJumlah(p, usang) {
  const teks = usang ? 'Memuat...' : `${p.hasil.jumlah} konten`;
  const hapus = adaSaringan(p.saring) ? tombol({ aksi: 'pst-hapus', isi: 'Hapus saringan' }) : '';
  return `<div class="jml"><p class="kecil" role="status">${teks}</p>${hapus}</div>`;
}

function isi(p) {
  const { hasil, status } = p;
  const galat = status === 'galat' ? galatMuat(p.pesan) : '';
  if (!hasil) return galat || '<p class="kecil" role="status">Memuat Pustaka...</p>';
  const usang = p.kunci !== kunciSaring(p);
  if (usang && galat) return galat;
  if (!usang && !hasil.jumlah) {
    return kepalaJumlah(p, usang) + galat + kosong('Tidak ada yang cocok', 'Ganti kata pencarian atau hapus saringannya');
  }
  const kaki = usang ? '' : kakiDaftar({
    tampil: hasil.butir.length, total: hasil.jumlah, per: PER_PUSTAKA, nama: 'konten', aksi: 'pustaka-lagi', mati: status === 'memuat',
  });
  return kepalaJumlah(p, usang) + galat + daftarPustaka(hasil, p) + kaki;
}

export function tampilPustaka() {
  pastikanPustaka();
  const p = baca().pustaka;
  return `${barisCari(p)}${p.buka ? panel(p) : ''}${alat(p)}<div id="pisi">${isi(p)}</div>`;
}
