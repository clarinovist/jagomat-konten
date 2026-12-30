// Aksi iklan dan persetujuan dana.
import { esc, rupiah, bacaRupiah, bolehLink } from './util.js';
import { data, gambar, setUI, ubahUI, hapusDraf } from './keadaan.js';
import { kirim } from './api.js';
import { jalankan, salin, toast, galat } from './aksi.js';
import { bukaDialog, tutupDialog, konfirmasi, grupPilihan, terpilih } from './dialog.js';
import { cariIklan, asetIklanLengkap } from './model.js';
import { kolom, areaTeks } from './komponen.js';
import { DISETUJUI } from './iklan.js';
import { catatanTayang } from './sambungan.js';

const ubahKampanye = (el, isi, pesan) =>
  jalankan(el, async () => {
    await kirim('PATCH', '/api/kampanye', isi);
    ubahUI({ danaLain: false });
    hapusDraf('dana:');
    gambar();
    toast(pesan);
  });

function simpanDanaLain(form, tombolKirim) {
  const dana = bacaRupiah(form.elements.dana.value);
  const { batas_harian: batas } = data().aturan.iklan;
  if (dana === null) { galat('Isi dana dengan angka rupiah, misalnya 150.000.'); return; }
  if (dana > batas) { galat(`Dana per hari paling banyak ${rupiah(batas)}.`); return; }
  ubahKampanye(tombolKirim, { dana_harian: dana }, 'Dana per hari disimpan');
}

/** Alasan persetujuan belum bisa diminta menurut aturan; server tetap memeriksa ulang. */
function halanganSetuju(lama) {
  const { lama_min: minimal, kreatif_min: kreatif } = data().aturan.iklan;
  const lengkap = data().iklan.filter(asetIklanLengkap).length;
  if (lama < minimal) return `Lama uji paling sebentar ${minimal} hari.`;
  return lengkap < kreatif ? `Baru ${lengkap} kreatif lengkap, paling sedikit ${kreatif}.` : null;
}

function setujui() {
  const { dana_harian: dana, lama_hari: lama } = data().kampanye;
  const halangan = halanganSetuju(lama);
  if (halangan) { galat(halangan); return; }
  konfirmasi({
    judul: 'Setujui dana iklan?',
    pesan: `Paling banyak <b>${rupiah(dana * lama)}</b> (${rupiah(dana)} per hari selama ${lama} hari).
      ${catatanTayang()}`,
    ya: 'Ya, setujui',
    saatYa: async () => {
      await kirim('PATCH', '/api/kampanye', { dana_harian: dana, lama_hari: lama, status: DISETUJUI });
      gambar();
      toast('Dana disetujui');
    },
  });
}

const FORMAT = ['Gambar', 'Video'];

function formIklan(a) {
  const pesan = data().kampanye.pesan?.length ? data().kampanye.pesan : ['Pesan 1', 'Pesan 2'];
  const isian = (name, label, lain) => `<div class="mt12">${kolom({ label, name, nilai: a?.[name], ...lain })}</div>`;
  const teks = a
    ? `<div class="mt12">${areaTeks({ label: 'Teks utama', name: 'teks', nilai: a.teks, placeholder: 'Teks utama' })}</div>
      ${isian('judul_iklan', 'Judul iklan')}${isian('tombol', 'Tombol')}${isian('link', 'Link tujuan', { jenis: 'url' })}`
    : '';
  bukaDialog(`<form data-form="iklan" data-id="${a ? esc(a.id) : ''}"><h2 id="djudul">${a ? 'Ubah iklan' : 'Tambah iklan'}</h2>
    ${isian('judul', 'Judul', { required: true })}
    <h3>Pesan</h3>${grupPilihan('pesan', pesan.map((p, i) => [i + 1, esc(p)]), a?.pesan_ke ?? 1)}
    <h3>Format</h3>${grupPilihan('format', FORMAT.map((f) => [f, f]), a?.format ?? FORMAT[0])}${teks}
    <div class="aksi"><button class="tombol utama">Simpan</button>
    <button type="button" class="tombol" data-aksi="dialog-tutup">Batal</button></div></form>`);
}

async function simpanIklan(form, tombolKirim) {
  const { id } = form.dataset;
  const teks = Object.fromEntries(['judul', 'teks', 'judul_iklan', 'tombol', 'link']
    .filter((n) => form.elements.namedItem(n)).map((n) => [n, form.elements.namedItem(n).value.trim()]));
  if (!teks.judul) { galat('Isi judulnya dulu.'); return; }
  if (teks.link && !bolehLink(teks.link)) { galat('Link harus diawali http:// atau https://'); return; }
  const isi = { ...teks, pesan_ke: Number(terpilih(form, 'pesan')), format: terpilih(form, 'format') };
  await jalankan(tombolKirim, async () => {
    await kirim(id ? 'PATCH' : 'POST', id ? `/api/iklan/${id}` : '/api/iklan', isi);
    tutupDialog();
    gambar();
    toast('Iklan tersimpan');
  });
}

function hapusIklan(el) {
  const a = cariIklan(data(), el.dataset.v);
  konfirmasi({
    judul: 'Hapus iklan?',
    pesan: `Iklan <b>${esc(a.judul)}</b> akan dihapus dari daftar.`,
    ya: 'Ya, hapus',
    kelas: 'bahaya',
    saatYa: async () => {
      await kirim('DELETE', `/api/iklan/${a.id}`);
      location.hash = 'iklan';
      toast('Iklan dihapus');
    },
  });
}

/** Dari halaman Evaluasi: buat iklan baru dari caption konten. */
function jadiIklan(el) {
  const c = data().konten.find((x) => String(x.id) === el.dataset.v);
  if (data().iklan.some((a) => a.judul === c.judul)) { toast('Konten ini sudah ada di Iklan'); return; }
  jalankan(el, async () => {
    await kirim('POST', '/api/iklan', {
      judul: c.judul, pesan_ke: 1, format: c.bentuk === 'feed' ? FORMAT[0] : FORMAT[1], teks: c.caption ?? '',
    });
    gambar();
    toast('Masuk ke halaman Iklan, unggah asetnya di sana');
  });
}

function formKampanye() {
  const k = data().kampanye;
  bukaDialog(`<form data-form="kampanye"><h2 id="djudul">Ubah kampanye</h2>
    <div class="mt12">${kolom({ label: 'Nama', name: 'nama', nilai: k.nama, maxlength: 200 })}</div>
    <h3>Tujuan</h3>${areaTeks({ label: 'Tujuan', name: 'tujuan', nilai: k.tujuan, class: 'sedang' })}
    <h3>Pesan yang diuji</h3>${areaTeks({ label: 'Pesan yang diuji', name: 'pesan', nilai: (k.pesan ?? []).join('\n'), class: 'sedang' })}
    <small>Satu baris satu pesan, paling banyak 10.</small>
    <div class="aksi"><button class="tombol utama">Simpan</button>
    <button type="button" class="tombol" data-aksi="dialog-tutup">Batal</button></div></form>`);
}

async function simpanKampanye(form, tombolKirim) {
  const [nama, tujuan, teksPesan] = ['nama', 'tujuan', 'pesan'].map((n) => form.elements.namedItem(n).value.trim());
  const pesan = teksPesan.split('\n').map((s) => s.trim()).filter(Boolean);
  if (pesan.length > 10) { galat('Pesan paling banyak 10.'); return; }
  await jalankan(tombolKirim, async () => {
    await kirim('PATCH', '/api/kampanye', { nama, tujuan, pesan });
    tutupDialog();
    gambar();
    toast('Kampanye tersimpan');
  });
}

export const formulir = { dana: simpanDanaLain, iklan: simpanIklan, kampanye: simpanKampanye };
export const aksi = {
  dana: (el) => ubahKampanye(el, { dana_harian: Number(el.dataset.v) }, 'Dana per hari disimpan'),
  'dana-lain': () => setUI({ danaLain: true }),
  lama: (el) => ubahKampanye(el, { lama_hari: Number(el.dataset.v) }, 'Lama uji disimpan'),
  'setujui-dana': setujui,
  'batalkan-dana': (el) => ubahKampanye(el, { status: 'Menunggu dana' }, 'Persetujuan dibatalkan'),
  'iklan-baru': () => formIklan(null),
  'ubah-iklan': (el) => formIklan(cariIklan(data(), el.dataset.v)),
  'hapus-iklan': hapusIklan,
  'jadi-iklan': jadiIklan,
  'kampanye-ubah': formKampanye,
  'salin-iklan': (el) => salin(cariIklan(data(), el.dataset.id)[el.dataset.v], el.closest('.blok').querySelector('p')),
};
