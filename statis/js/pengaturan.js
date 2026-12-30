// Halaman Pengaturan: akun sendiri; Tim dan Sambungan hanya untuk Pemilik.
import { esc, angka, ukuran } from './util.js';
import { data, ui } from './keadaan.js';
import { kepala, kolom, pil, tombol } from './komponen.js';
import { tampilTim } from './akun.js';

const BAGIAN = [['saya', 'Akun saya'], ['tim', 'Tim'], ['sambung', 'Sambungan']];
export const pemilik = () => data().saya.peran === 'pemilik';
const judul = (h, ket) => `<h2>${h}</h2><small>${ket}</small>`;

function akunSaya() {
  const { nama, peran } = data().saya;
  const sandi = (name, label, autocomplete) =>
    kolom({ label, name, jenis: 'password', autocomplete, required: true, minlength: name === 'baru' ? 10 : null, maxlength: 200 });
  return `${judul('Akun saya', `Masuk sebagai ${esc(nama)} (${peran === 'pemilik' ? 'Pemilik' : 'Tim'})`)}
    <form data-form="sandi"><input type="text" autocomplete="username" value="${esc(nama)}" hidden readonly>
    <div class="isian">${sandi('lama', 'Sandi lama', 'current-password')}${sandi('baru', 'Sandi baru (10 karakter atau lebih)', 'new-password')}</div>
    <div class="aksi"><button class="tombol utama">Ganti sandi</button>${tombol({ aksi: 'keluar', isi: 'Keluar' })}</div></form>`;
}

/** [pekerjaan, apakah peran Tim bisa]; Pemilik selalu bisa. */
const HAK = [
  ['Jadwal, berkas, caption, insight, bank', true],
  ['Aturan Home, jadwal, story, evaluasi, bank, iklan', true],
  ['Batas dana, menyetujui dan menjeda iklan', false],
  ['Akun tim dan sambungan API', false],
];

function hakAkses() {
  const baris = HAK.map(([kerja, tim]) =>
    `<tr><td>${kerja}</td><td data-l="Tim">${tim ? 'Bisa' : 'Tidak'}</td><td data-l="Pemilik">Bisa</td></tr>`).join('');
  return `<h3 class="mt22">Hak akses</h3><table class="hak"><thead><tr><th>Yang dikerjakan</th><th>Tim</th><th>Pemilik</th></tr></thead>
    <tbody>${baris}</tbody></table>`;
}

const LAYANAN = [
  ['r2', 'Cloudflare R2', 'Menyimpan gambar dan video'], ['instagram', 'Instagram', 'Mengambil insight dan followers'],
  ['tiktok', 'TikTok', 'Mengambil tayangan video'], ['youtube', 'YouTube', 'Mengambil insight video soal'],
  ['meta', 'Meta Ads', 'Menyiapkan kampanye dan mengambil hasil iklan'],
];

function sambungan() {
  const status = data().sambungan ?? {};
  const baris = LAYANAN.map(([k, nama, guna]) => `<div><span><b>${nama}</b><small>${guna}</small></span>
    ${status[k] ? pil('Sudah', 'Tersambung') : pil('', 'Belum tersambung')}</div>`).join('');
  const simpan = data().penyimpanan;
  const pakai = simpan ? `<p class="mt18"><b>${angka(simpan.jumlah)} berkas</b>, ruang terpakai ${ukuran(simpan.terpakai_byte)}.</p>` : '';
  return `${judul('Sambungan', 'Kunci dimasukkan oleh Pemilik setelah masing-masing siap disambungkan')}<div class="atr">${baris}</div>${pakai}`;
}

const isiBagian = { saya: akunSaya, tim: () => tampilTim() + hakAkses(), sambung: sambungan };

export function tampilPengaturan() {
  const boleh = BAGIAN.filter(([v]) => v === 'saya' || pemilik());
  const t = boleh.some(([v]) => v === ui().tabAtur) ? ui().tabAtur : 'saya';
  const tab = boleh.map(([v, isi]) => tombol({ aksi: 'tab-atur', isi, kelas: '', data: { v }, tekan: t === v })).join('');
  return `${kepala('Pengaturan', 'Aturan kerja ada di tombol Aturan pada tiap halaman')}
    <div class="tabs" role="group" aria-label="Bagian pengaturan">${tab}</div><section class="kartu lebar860">${isiBagian[t]()}</section>`;
}
