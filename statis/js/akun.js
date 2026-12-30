// Pengaturan > Tim: kelola akun (bagian ini hanya tampil untuk Pemilik). Sandi tidak pernah disimpan di keadaan aplikasi.
import { esc, panjang, iso } from './util.js';
import { data, baca, setAkun, gambar } from './keadaan.js';
import { minta } from './api.js';
import { $, jalankan, salin, toast, galat } from './aksi.js';
import { bukaDialog, konfirmasi, grupPilihan, terpilih } from './dialog.js';
import { kolom, pil, tombol } from './komponen.js';

const SANDI_MIN = 10;
const PANJANG_ACAK = 16;
const HURUF = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789';
const PERAN = [['tim', 'Tim'], ['pemilik', 'Pemilik']];
const namaPeran = (p) => (p === 'pemilik' ? 'Pemilik' : 'Tim');

/** Sandi acak tanpa bias: nilai di luar kelipatan panjang alfabet dibuang. */
export function sandiAcak() {
  const batas = 256 - (256 % HURUF.length);
  let hasil = '';
  while (hasil.length < PANJANG_ACAK) {
    const byte = crypto.getRandomValues(new Uint8Array(PANJANG_ACAK));
    hasil += [...byte].filter((b) => b < batas).map((b) => HURUF[b % HURUF.length]).join('');
  }
  return hasil.slice(0, PANJANG_ACAK);
}

let sedangMemuat = false;
async function muatAkun() {
  if (sedangMemuat) return;
  sedangMemuat = true;
  try {
    setAkun((await minta('GET', '/api/akun')).akun);
  } catch (e) {
    console.error('akun', e);
    setAkun({ galat: e.message });
  } finally {
    sedangMemuat = false;
    gambar();
  }
}

function waktuMasuk(t) {
  if (!t) return 'belum pernah masuk';
  const d = new Date(typeof t === 'number' ? t * 1000 : t);
  return Number.isNaN(d.getTime()) ? `terakhir masuk ${esc(t)}` : `terakhir masuk ${panjang(iso(d))}`;
}

const barisAkun = (a) =>
  `<div><span><b>${esc(a.nama)}</b><small>${namaPeran(a.peran)}, ${waktuMasuk(a.terakhir_masuk)}</small></span>
    <span class="pilih tengah">${a.aktif ? pil('Sudah', 'Aktif') : pil('kurang', 'Nonaktif')}
    ${tombol({ aksi: 'kelola-akun', isi: 'Kelola', data: { v: a.id } })}</span></div>`;

export function tampilTim() {
  const judul = '<h2>Akun tim</h2><small>Hanya Pemilik yang bisa menambah atau menonaktifkan akun</small>';
  const { akun } = baca();
  if (akun === null) { muatAkun(); return `${judul}<p class="mt12">Memuat...</p>`; }
  if (akun.galat) return `${judul}<p class="pesan-galat mt12">${esc(akun.galat)}</p>${tombol({ aksi: 'muat-akun', isi: 'Coba lagi' })}`;
  return `<div class="kepala mb10"><div>${judul}</div>${tombol({ aksi: 'akun-baru', isi: 'Tambah akun' })}</div>
    <div class="atr">${akun.map(barisAkun).join('')}</div>`;
}

const isianSandi = () =>
  `<div class="mt12">${kolom({ label: `Sandi baru (${SANDI_MIN} karakter atau lebih)`, name: 'sandi', jenis: 'password', autocomplete: 'new-password', maxlength: 200 })}</div>
  <div class="pilih mt8">${tombol({ aksi: 'sandi-acak', isi: 'Buat acak', kelas: 'tombol salin' })}
  ${tombol({ aksi: 'sandi-lihat', isi: 'Lihat', kelas: 'tombol salin' })}${tombol({ aksi: 'sandi-salin', isi: 'Salin', kelas: 'tombol salin' })}</div>`;

/** Tampilkan sandi yang baru dibuat satu kali; dialog hanya tertutup lewat tombol Selesai. */
function tampilkanSandi(nama, sandi) {
  bukaDialog(`<h2 id="djudul">Sandi untuk ${esc(nama)}</h2>
    <p class="mt12">Sandi ini hanya ditampilkan sekali. Salin dan berikan kepada pemiliknya.</p>
    <output class="sandi-baru">${esc(sandi)}</output>
    <div class="aksi">${tombol({ aksi: 'salin-sekali', isi: 'Salin', kelas: 'tombol utama' })}
    ${tombol({ aksi: 'dialog-tutup', isi: 'Selesai' })}</div>`);
  $('#dlg').dataset.tetap = '1';
  return 'tetap';
}

const sandiSah = (sandi) => sandi.length >= SANDI_MIN && sandi.length <= 200;

function akunBaru() {
  bukaDialog(`<form data-form="akun-baru"><h2 id="djudul">Tambah akun</h2>
    <div class="mt12">${kolom({ label: 'Nama', name: 'nama', autocomplete: 'off', required: true })}</div>
    <h3>Peran</h3>${grupPilihan('peran', PERAN, 'tim')}${isianSandi()}
    <div class="aksi"><button class="tombol utama">Tambah akun</button>${tombol({ aksi: 'dialog-tutup', isi: 'Batal' })}</div></form>`);
}

function simpanBaru(form) {
  const nama = form.elements.namedItem('nama').value.trim();
  const sandi = form.elements.namedItem('sandi').value;
  const peran = terpilih(form, 'peran');
  if (!nama) { galat('Isi namanya dulu.'); return; }
  if (!sandiSah(sandi)) { galat(`Sandi harus ${SANDI_MIN} sampai 200 karakter.`); return; }
  konfirmasi({
    judul: 'Tambah akun?',
    pesan: `Akun <b>${esc(nama)}</b> dibuat sebagai <b>${namaPeran(peran)}</b>.`,
    ya: 'Ya, tambah',
    saatYa: async () => {
      setAkun((await minta('POST', '/api/akun', { nama, peran, sandi })).akun);
      gambar();
      return tampilkanSandi(nama, sandi);
    },
  });
}

const cariAkun = (id) => baca().akun.find((a) => String(a.id) === String(id));

function kelola(el) {
  const a = cariAkun(el.dataset.v);
  bukaDialog(`<form data-form="akun-sandi" data-id="${esc(a.id)}"><h2 id="djudul">Kelola ${esc(a.nama)}</h2>
    <h3>Peran</h3>${grupPilihan('peran', PERAN, a.peran)}
    <div class="pilih mt8">${tombol({ aksi: 'akun-peran', isi: 'Ubah peran', kelas: 'tombol salin', data: { v: a.id } })}</div>
    <h3>Buat sandi baru</h3>${isianSandi()}<div class="pilih mt8"><button class="tombol salin">Simpan sandi baru</button></div>
    <h3>Status</h3><div class="pilih">${tombol({
    aksi: 'akun-aktif', isi: a.aktif ? 'Nonaktifkan' : 'Aktifkan', kelas: `tombol salin${a.aktif ? ' bahaya' : ''}`, data: { v: a.id },
  })}</div><div class="aksi">${tombol({ aksi: 'dialog-tutup', isi: 'Tutup' })}</div></form>`);
}

const akunSendiri = (a) => a.nama.toLowerCase() === data().saya.nama.toLowerCase();

/** Konfirmasi lalu PATCH akun. "sesudah" boleh menampilkan hal lain di dialog. */
function ubahAkun(a, { judul, pesan, isi, kelas, sesudah }) {
  const catatan = akunSendiri(a) ? ' Ini akun Anda sendiri: Anda perlu masuk lagi.' : ' Semua sesi akun itu dicabut.';
  konfirmasi({
    judul, pesan: pesan + (isi.aktif === true ? '' : catatan), ya: 'Ya, lanjutkan', kelas,
    saatYa: async () => {
      setAkun((await minta('PATCH', `/api/akun/${a.id}`, isi)).akun);
      gambar();
      toast('Akun diperbarui');
      if (sesudah) return sesudah();
      if (akunSendiri(a)) minta('GET', '/api/semua').catch((e) => console.error('periksa sesi', e));
      return undefined;
    },
  });
}

function ubahPeran(el) {
  const a = cariAkun(el.dataset.v);
  const peran = terpilih($('#dlg'), 'peran');
  if (peran === a.peran) { galat(`Peran ${a.nama} sudah ${namaPeran(peran)}.`); return; }
  ubahAkun(a, { judul: 'Ubah peran?', pesan: `Peran <b>${esc(a.nama)}</b> menjadi <b>${namaPeran(peran)}</b>.`, isi: { peran } });
}

function ubahAktif(el) {
  const a = cariAkun(el.dataset.v);
  const aktif = !a.aktif;
  ubahAkun(a, {
    judul: aktif ? 'Aktifkan akun?' : 'Nonaktifkan akun?',
    pesan: `Akun <b>${esc(a.nama)}</b> ${aktif ? 'bisa masuk lagi.' : 'tidak bisa masuk lagi.'}`,
    isi: { aktif }, kelas: aktif ? 'utama' : 'bahaya',
  });
}

function simpanSandi(form) {
  const a = cariAkun(form.dataset.id);
  const sandi = form.elements.namedItem('sandi').value;
  if (!sandiSah(sandi)) { galat(`Sandi harus ${SANDI_MIN} sampai 200 karakter.`); return; }
  ubahAkun(a, {
    judul: 'Ganti sandi akun?', pesan: `Sandi <b>${esc(a.nama)}</b> diganti.`, isi: { sandi },
    sesudah: () => tampilkanSandi(a.nama, sandi),
  });
}

const kolomSandi = (el) => el.closest('form').elements.namedItem('sandi');

export const formulir = { 'akun-baru': simpanBaru, 'akun-sandi': simpanSandi };
export const aksi = {
  'muat-akun': (el) => jalankan(el, async () => { setAkun(null); gambar(); }),
  'akun-baru': akunBaru,
  'kelola-akun': kelola,
  'akun-peran': ubahPeran,
  'akun-aktif': ubahAktif,
  'sandi-acak': (el) => {
    const input = kolomSandi(el);
    input.value = sandiAcak();
    input.type = 'text';
  },
  'sandi-lihat': (el) => {
    const input = kolomSandi(el);
    input.type = input.type === 'password' ? 'text' : 'password';
  },
  'sandi-salin': (el) => salin(kolomSandi(el).value),
  'salin-sekali': () => { const el = $('#dlg output'); salin(el.textContent, el); },
};
