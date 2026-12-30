// Halaman Bank konten: ide, referensi, dan Pustaka.
import { PF, esc, bolehLink, selisih } from './util.js';
import { data, ui } from './keadaan.js';
import { kakiDaftar, kepala, kolom, kosong, pil, pilBentuk, pilPf, pilihan, tombol, tombolAturan } from './komponen.js';
import { tampilPustaka } from './pustaka.js';

export const PER_BANK = 12;

export const drafBank = (jenis, nama) => `bank:${jenis}:${nama}`;
/** Kelompok yang sedang dipilih; kosong bila tidak ada atau sudah dihapus dari aturan. */
export const kelompokDipilih = () =>
  (ui().tabBank === 'ide' && data().aturan.bank.kelompok.includes(ui().kel) ? ui().kel : '');

function formTambah(jenis) {
  const ide = jenis === 'ide';
  const aturan = data().aturan.bank;
  const isian = (nama, label, lain) => kolom({ label, name: nama, draf: drafBank(jenis, nama), ...lain });
  const kel = kelompokDipilih();
  const ket = ide ? (kel ? `Masuk ke kelompok ${esc(kel)}` : 'Pilih kelompok di atas kalau mau dikelompokkan') : esc(aturan.pengingat);
  return `<form class="kartu" data-form="bank" data-jenis="${jenis}"><h2>${ide ? 'Tambah ide' : 'Tambah referensi'}</h2>
    <div class="isian">${isian('judul', 'Judul', { required: true })}
    ${ide ? '' : isian('link', 'Link konten', { jenis: 'url', placeholder: 'https://', required: aturan.ref_wajib_link })}
    ${isian('catatan', ide ? 'Catatan' : 'Yang mau ditiru', { required: ide && aturan.ide_wajib_catatan })}</div>
    <small>${ket}</small><div class="aksi"><button class="tombol utama">Simpan ke bank</button></div></form>`;
}

function tandaUmur(b) {
  if (b.jenis !== 'ide' || !b.dibuat) return '';
  const umur = selisih(b.dibuat, data().hari_ini);
  return umur >= data().aturan.bank.basi_hari ? pil('kurang', `Sudah ${umur} hari`) : '';
}

function tandaKartu(b) {
  return [
    PF[b.platform] ? pilPf(b.platform) : '', b.bentuk ? pilBentuk(b.bentuk) : '',
    b.kelompok ? pil('', esc(b.kelompok)) : '', pil('', `Dari ${esc(b.asal || 'Tim')}`), tandaUmur(b),
  ].join('');
}

function kartu(b) {
  const tautan = bolehLink(b.link)
    ? `<a class="kembali" href="${esc(b.link)}" target="_blank" rel="noopener noreferrer">Buka referensi</a>` : '';
  const lanjut = b.jenis === 'ide'
    ? tombol({ aksi: 'jadwalkan-ide', isi: 'Jadwalkan', data: { v: b.id } })
    : tombol({ aksi: 'jadi-ide', isi: 'Jadikan ide', data: { v: b.id } });
  const ubah = tombol({ aksi: 'bank-ubah', isi: 'Ubah', kelas: 'tombol salin', data: { v: b.id } });
  const hapus = tombol({ aksi: 'bank-hapus', isi: 'Hapus', kelas: 'tombol salin bahaya', data: { v: b.id } });
  return `<article class="kartu"><div class="pilih">${tandaKartu(b)}</div><h3>${esc(b.judul)}</h3><p class="kecil">${esc(b.catatan)}</p>
    ${tautan}<div class="aksi">${lanjut}${ubah}${hapus}</div></article>`;
}

function peringatanStok() {
  const sisa = data().bank.filter((b) => b.jenis === 'ide').length;
  const { stok } = data().aturan.bank;
  return ui().tabBank === 'ide' && sisa < stok
    ? `<p class="peringatan mb14">Tinggal ${sisa} ide. Stok paling sedikit ${stok}, jadi sudah waktunya menambah.</p>` : '';
}

const TAB = [['ide', 'Ide'], ['ref', 'Referensi'], ['pustaka', 'Pustaka']];

function alat(jenis) {
  const tab = TAB.map(([v, isi]) => pilihan({ aksi: 'tab-bank', v, isi, on: jenis === v })).join('');
  const kel = kelompokDipilih();
  const saring = jenis === 'ide' ? `<div class="pilih" role="group" aria-label="Kelompok">${data().aturan.bank.kelompok
    .map((x) => pilihan({ aksi: 'kelompok', v: x, isi: esc(x), on: kel === x })).join('')}</div>` : '';
  return `<div class="alat"><div class="pilih">${tab}</div>${saring}</div>`;
}

function daftar(jenis) {
  const kel = kelompokDipilih();
  const semua = data().bank.filter((b) => b.jenis === jenis && (!kel || b.kelompok === kel));
  const nama = jenis === 'ide' ? 'ide' : 'referensi';
  if (!semua.length) return kosong('Masih kosong', `Belum ada ${nama}.`);
  const tampil = semua.slice(0, ui().nBank);
  return `<div class="ide">${tampil.map(kartu).join('')}</div>${kakiDaftar({
    tampil: tampil.length, total: semua.length, per: PER_BANK, nama, aksi: 'bank-lagi',
  })}`;
}

export function tampilBank() {
  const jenis = ui().tabBank;
  const atas = (sub) => kepala('Bank konten', sub, tombolAturan('bank'));
  if (jenis === 'pustaka') {
    return `${atas('Semua konten kita, dari draf sampai yang sudah tayang')}${alat(jenis)}${tampilPustaka()}`;
  }
  return `${atas('Tempat menaruh ide dan contoh konten sebelum masuk jadwal')}
    ${peringatanStok()}${alat(jenis)}${formTambah(jenis)}${daftar(jenis)}`;
}
