// Tambah, ubah, hapus, dan pindahkan isi bank.
import { esc, bolehLink } from './util.js';
import { data, ui, setUI, ubahUI, gambar, hapusDraf, nilaiDraf } from './keadaan.js';
import { kirim } from './api.js';
import { $, jalankan, toast, galat } from './aksi.js';
import { bukaDialog, tutupDialog, konfirmasi, grupPilihan, terpilih } from './dialog.js';
import { kolom } from './komponen.js';
import { drafBank, kelompokDipilih, PER_BANK } from './bank.js';

const cari = (id) => data().bank.find((b) => String(b.id) === String(id));
const baca = (form, nama) => form.elements.namedItem(nama)?.value.trim() ?? '';
const linkSalah = (link) => Boolean(link) && !bolehLink(link);
const PESAN_LINK = 'Link harus diawali http:// atau https://';

function periksaIsi(jenis, { judul, link, catatan }) {
  const aturan = data().aturan.bank;
  if (!judul) return 'Isi judulnya dulu.';
  if (linkSalah(link)) return PESAN_LINK;
  if (jenis === 'ref' && aturan.ref_wajib_link && !link) return 'Referensi wajib punya link.';
  if (jenis === 'ide' && aturan.ide_wajib_catatan && !catatan) return 'Ide wajib punya catatan.';
  return null;
}

async function simpan(form, tombolKirim) {
  const { jenis } = form.dataset;
  const [judul, link, catatan] = ['judul', 'link', 'catatan'].map((n) => baca(form, n));
  const sebab = periksaIsi(jenis, { judul, link, catatan });
  if (sebab) { galat(sebab); return; }
  const kelompok = kelompokDipilih();
  await jalankan(tombolKirim, async () => {
    await kirim('POST', '/api/bank', {
      jenis, judul, asal: 'Tim', ...(link && { link }), ...(catatan && { catatan }), ...(kelompok && { kelompok }),
    });
    if (nilaiDraf(drafBank(jenis, 'judul'), '').trim() === judul) hapusDraf(drafBank(jenis, ''));
    gambar();
    toast('Masuk ke bank konten');
  });
}

function pilihanKelompok(b) {
  const daftar = [...new Set(['', ...data().aturan.bank.kelompok, b.kelompok ?? ''])];
  return `<h3>Kelompok</h3>${grupPilihan('kelompok', daftar.map((k) => [k, k ? esc(k) : 'Tanpa kelompok']), b.kelompok ?? '')}`;
}

function dialogUbah(el) {
  const b = cari(el.dataset.v);
  const ide = b.jenis === 'ide';
  const isian = (name, label, lain) => `<div class="mt12">${kolom({ label, name, nilai: b[name], ...lain })}</div>`;
  bukaDialog(`<form data-form="bank-ubah" data-id="${esc(b.id)}" novalidate><h2 id="djudul">${ide ? 'Ubah ide' : 'Ubah referensi'}</h2>
    ${isian('judul', 'Judul', { required: true })}${ide ? '' : isian('link', 'Link konten', { jenis: 'url' })}
    ${isian('catatan', ide ? 'Catatan' : 'Yang mau ditiru')}${ide ? pilihanKelompok(b) : ''}
    <div class="aksi"><button class="tombol utama">Simpan</button>
    <button type="button" class="tombol" data-aksi="dialog-tutup">Batal</button></div></form>`);
}

async function simpanUbah(form, tombolKirim) {
  const b = cari(form.dataset.id);
  if (!b) { galat('Isi bank ini sudah dihapus.'); return; }
  const ide = b.jenis === 'ide';
  const isi = { judul: baca(form, 'judul'), catatan: baca(form, 'catatan'), ...(!ide && { link: baca(form, 'link') }) };
  const sebab = !isi.judul ? 'Isi judulnya dulu.' : linkSalah(isi.link) ? PESAN_LINK : null;
  if (sebab) { galat(sebab); return; }
  await jalankan(tombolKirim, async () => {
    await kirim('PATCH', `/api/bank/${b.id}`, { ...isi, ...(ide && { kelompok: terpilih(form, 'kelompok') ?? '' }) });
    tutupDialog();
    gambar();
    toast('Tersimpan');
  });
}

function hapus(el) {
  const b = cari(el.dataset.v);
  konfirmasi({
    judul: b.jenis === 'ide' ? 'Hapus ide?' : 'Hapus referensi?',
    pesan: `<b>${esc(b.judul)}</b> akan dihapus dari bank.`,
    ya: 'Ya, hapus',
    kelas: 'bahaya',
    saatYa: async () => {
      await kirim('DELETE', `/api/bank/${b.id}`);
      gambar();
      toast('Dihapus dari bank');
    },
  });
}

function tampilkanLagi() {
  const lama = ui().nBank;
  setUI({ nBank: lama + PER_BANK });
  document.querySelectorAll('.ide article')[lama]?.querySelector('button')?.focus({ preventScroll: true });
}

function keAtas() {
  scrollTo(0, 0);
  ($('#pcari') ?? $('.kepala a.tombol'))?.focus({ preventScroll: true });
}

export const formulir = { bank: simpan, 'bank-ubah': simpanUbah };
export const aksi = {
  'tab-bank': (el) => setUI({ tabBank: el.dataset.v, nBank: PER_BANK }),
  kelompok: (el) => setUI({ kel: ui().kel === el.dataset.v ? '' : el.dataset.v, nBank: PER_BANK }),
  'bank-lagi': tampilkanLagi,
  'ke-atas': keAtas,
  'bank-ubah': dialogUbah,
  'bank-hapus': hapus,
  'jadi-ide': (el) =>
    jalankan(el, async () => {
      await kirim('PATCH', `/api/bank/${el.dataset.v}`, { jenis: 'ide' });
      ubahUI({ tabBank: 'ide', kel: '', nBank: PER_BANK });
      gambar();
      toast('Dipindah ke ide konten');
    }),
};
