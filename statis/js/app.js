// Titik masuk: muat data, rute hash, gambar halaman, dan sebarkan peristiwa.
import { data, baca, gambar, aturPenggambar, terapkan, ubahUI, setAkun, setSambungan, setPustaka, ui, simpanDraf } from './keadaan.js';
import { ambilSemua, aturSaatSesiHabis } from './api.js';
import { $, hapusGalat, galat, tandaElemen } from './aksi.js';
import { aksi as aksiDialog, tutupDialog } from './dialog.js';
import { kosong, tombol } from './komponen.js';
import * as masuk from './masuk.js';
import * as home from './home.js';
import * as jadwal from './jadwal.js';
import * as jadwalButir from './jadwal-butir.js';
import * as dialogJadwal from './dialog-jadwal.js';
import * as kontenAksi from './konten-aksi.js';
import * as story from './story.js';
import * as berkas from './berkas.js';
import * as insight from './insight.js';
import * as evaluasi from './evaluasi.js';
import * as bank from './bank.js';
import * as iklanAksi from './iklan-aksi.js';
import * as pengaturanAksi from './pengaturan-aksi.js';
import * as aturanAksi from './aturan-aksi.js';
import * as bankAksi from './bank-aksi.js';
import * as rentang from './rentang.js';
import { tampilAturan } from './aturan.js';
import { SKEMA } from './aturan-skema.js';
import { pasangPenyegar } from './segar.js';
import { periksaJendela, sedangMundur } from './jendela.js';
import * as pustakaAksi from './pustaka-aksi.js';
import * as evaluasiKelompok from './evaluasi-kelompok.js';
import * as akun from './akun.js';
import * as sambungan from './sambungan.js';
import { tampilKonten } from './konten.js';
import { tampilIklan } from './iklan.js';
import { tampilPengaturan } from './pengaturan.js';

const HALAMAN = {
  home: home.tampilHome, jadwal: jadwal.tampilJadwal, iklan: tampilIklan, evaluasi: evaluasi.tampilEvaluasi,
  bank: bank.tampilBank, pengaturan: tampilPengaturan, konten: tampilKonten, story: story.tampilStory, aturan: tampilAturan,
};
/** Halaman yang hanya bisa dibuka dengan tambahan di hash, mis. #konten-12 atau #aturan-jadwal. */
const BERINDUK = { konten: 'jadwal', story: 'jadwal', aturan: 'home' };
let galatMuat = '';
let perluMasuk = false;

const buka = (hash) => { if (location.hash === `#${hash}`) gambar(); else location.hash = hash; };
const navigasi = {
  'buka-konten': (el) => {
    const { filter } = ui();
    ubahUI({ pf: el.dataset.pf || (filter === 'semua' ? 'ig' : filter), ubah: null });
    buka(`konten-${el.dataset.v}`);
  },
  'buka-story': (el) => buka(`story-${el.dataset.v}`),
  'buka-iklan': (el) => buka(`iklan-${el.dataset.v}`),
  'tutup-galat': hapusGalat,
  'muat-ulang': () => muat(),
};

const gabung = (kunci) => Object.assign({}, ...[
  masuk, home, rentang, jadwal, jadwalButir, dialogJadwal, kontenAksi, story, berkas, insight, evaluasi, bankAksi, iklanAksi,
  aturanAksi, pengaturanAksi, akun, sambungan, pustakaAksi, evaluasiKelompok,
].map((m) => m[kunci] ?? {}));
const AKSI = { ...gabung('aksi'), ...aksiDialog, ...navigasi };
const FORMULIR = gabung('formulir');
const GANTI = gabung('ganti');
const KETIK = gabung('ketik');

function rute() {
  const h = location.hash.slice(1);
  for (const r of ['konten', 'story', 'iklan', 'aturan']) {
    if (!h.startsWith(`${r}-`)) continue;
    const id = h.slice(r.length + 1);
    return r === 'aturan' && !Object.hasOwn(SKEMA, id) ? ['home'] : [r, id];
  }
  if (h === 'akun') return ['pengaturan'];
  return [Object.hasOwn(HALAMAN, h) && !BERINDUK[h] ? h : 'home'];
}

function tandaiMenu([halaman, id]) {
  const induk = halaman === 'aturan' ? SKEMA[id].balik : BERINDUK[halaman] ?? halaman;
  document.querySelectorAll('nav a').forEach((a) => {
    if (a.hash === `#${induk}` && !a.classList.contains('pengguna')) a.setAttribute('aria-current', 'page');
    else a.removeAttribute('aria-current');
  });
  $('#pengguna').textContent = data()?.saya.nama ?? '';
}

function isiLayar() {
  if (perluMasuk) return masuk.halamanMasuk();
  if (!data()) {
    return galatMuat
      ? kosong('Gagal memuat data', `<p class="mb12">${galatMuat}</p>${tombol({ aksi: 'muat-ulang', isi: 'Coba lagi' })}`)
      : '<p class="kecil">Memuat...</p>';
  }
  const [halaman, id] = rute();
  try {
    periksaJendela([halaman, id]);
    const tunggu = sedangMundur() ? '<p class="kecil" role="status">Mengambil data yang lebih lama...</p>' : '';
    return tunggu + HALAMAN[halaman](id);
  } catch (e) {
    console.error('gambar', halaman, e);
    return kosong('Halaman gagal ditampilkan', 'Muat ulang halaman ini.');
  }
}

/** Gambar ulang tanpa kehilangan fokus dan posisi kursor. */
function gambarLayar() {
  const isi = $('#isi');
  document.body.classList.toggle('masuk', perluMasuk);
  if (perluMasuk && isi.querySelector('[data-form="masuk"]')) return;
  const aktif = isi.contains(document.activeElement) ? document.activeElement : null;
  const tanda = aktif ? tandaElemen(aktif) : '';
  const kursor = aktif?.selectionStart;
  isi.innerHTML = isiLayar();
  isi.querySelectorAll('[data-lebar]').forEach((el) => { el.style.width = `${el.dataset.lebar}%`; });
  tandaiMenu(perluMasuk ? [''] : rute());
  const baru = tanda ? isi.querySelector(tanda) : null;
  if (!baru) return;
  baru.focus({ preventScroll: true });
  if (typeof kursor === 'number') baru.setSelectionRange(kursor, kursor);
}

async function muat() {
  galatMuat = '';
  try {
    terapkan(await ambilSemua());
    perluMasuk = false;
  } catch (e) {
    if (e.kode !== 401) {
      console.error('muat', e.message);
      galatMuat = 'Tidak bisa mengambil data dari server.';
      if (data()) galat(e.message);
    }
  }
  gambar();
}

async function sesudahMasuk() {
  perluMasuk = false;
  setAkun(null);
  setSambungan(null);
  if (location.hash === '#masuk') history.replaceState(null, '', location.pathname);
  if (!data()) $('#isi').innerHTML = '';
  await muat();
}

function sesudahKeluar() {
  perluMasuk = true;
  history.replaceState(null, '', location.pathname);
  hapusGalat();
  gambar();
}

function sesiHabis() {
  if (data() && !perluMasuk) { masuk.bukaMasukUlang(); return; }
  perluMasuk = true;
  gambar();
}

function pasangPeristiwa() {
  document.addEventListener('click', (e) => {
    const el = e.target.closest('[data-aksi]');
    if (el && !el.disabled) AKSI[el.dataset.aksi]?.(el, e);
  });
  document.addEventListener('submit', (e) => {
    const form = e.target.closest('form[data-form]');
    if (!form) return;
    e.preventDefault();
    FORMULIR[form.dataset.form]?.(form, e.submitter ?? form.querySelector('button:not([type="button"])'));
  });
  // Enter di isian bertanda data-enter menjalankan aksinya, bukan mengirim formulir.
  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Enter' || e.isComposing || !e.target.dataset?.enter) return;
    e.preventDefault();
    AKSI[e.target.dataset.enter]?.(e.target, e);
  });
  document.addEventListener('change', (e) => {
    const el = e.target.closest('[data-ganti]');
    if (el) GANTI[el.dataset.ganti]?.(el);
  });
  document.addEventListener('input', (e) => {
    if (e.target.dataset.draf) simpanDraf(e.target.dataset.draf, e.target.value);
    if (e.target.dataset.ketik) KETIK[e.target.dataset.ketik]?.(e.target);
  });
}

function pasangDialog() {
  const dlg = $('#dlg');
  dlg.addEventListener('cancel', (e) => {
    e.preventDefault();
    if (!dlg.dataset.tetap) tutupDialog();
  });
  // Klik di luar kotak menutup dialog; dialog berisi formulir dibiarkan supaya ketikan tidak hilang.
  dlg.addEventListener('mousedown', (e) => {
    const k = dlg.getBoundingClientRect();
    const luar = e.target === dlg && (e.clientX < k.left || e.clientX > k.right || e.clientY < k.top || e.clientY > k.bottom);
    if (luar && !dlg.dataset.tetap && !dlg.querySelector('form')) tutupDialog();
  });
  $('#dlg-masuk').addEventListener('cancel', (e) => e.preventDefault());
}

aturPenggambar(gambarLayar);
aturSaatSesiHabis(sesiHabis);
masuk.aturPindah({ masuk: sesudahMasuk, keluar: sesudahKeluar });
pasangPeristiwa();
pasangDialog();
pasangPenyegar();
/** Balik ke Pustaka: posisi gulirnya dikembalikan; pindah ke halaman lain: dilupakan. */
function gulirSetelahPindah() {
  const [halaman] = rute();
  const { gulir } = baca().pustaka;
  const kembali = halaman === 'bank' && ui().tabBank === 'pustaka';
  if (halaman !== 'konten') setPustaka({ asal: false, gulir: null });
  gambar();
  scrollTo(0, kembali ? gulir ?? 0 : 0);
}

history.scrollRestoration = 'manual';
addEventListener('hashchange', () => {
  ubahUI({ ubah: null, danaLain: false, bukaAturan: '' });
  hapusGalat();
  tutupDialog();
  gulirSetelahPindah();
});
for (const lebar of ['(max-width:820px)', jadwal.LAYAR_DAFTAR]) matchMedia(lebar).addEventListener('change', () => gambar());
muat();
