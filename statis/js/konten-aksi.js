// Aksi di halaman detail konten.
import { PF, TAYANG, esc, bolehLink, pendek } from './util.js';
import { data, baca, ui, gambar, setUI, ubahUI, setPustaka, hapusDraf, nilaiDraf } from './keadaan.js';
import { kirim } from './api.js';
import { $, jalankan, salin, toast, galat } from './aksi.js';
import { konfirmasi } from './dialog.js';
import { cariKonten, platformKonten, teksPlatform } from './model.js';
import { drafTeks } from './konten.js';
import { drafAlasan } from './konten-hasil.js';
import { ubahStory } from './simpan-story.js';

const jalurTayang = (id, pf) => `/api/konten/${id}/tayang/${pf}`;

/** Simpan untuk semua: tulis ke konten lalu kosongkan versi khusus yang ada. */
async function simpanSemua(id, bidang, teks) {
  await kirim('PATCH', `/api/konten/${id}`, { [bidang]: teks });
  if (bidang !== 'caption' && bidang !== 'pin') return;
  const c = cariKonten(data(), id);
  for (const k of platformKonten(c).filter((x) => c.tayang[x][bidang])) {
    await kirim('PUT', jalurTayang(id, k), { [bidang]: '' });
  }
}

function simpanTeks(el) {
  const { v, id, pf, bidang } = el.dataset;
  const draf = drafTeks(id, pf, bidang);
  const teks = $('#teks-ubah').value.trim();
  if (bidang === 'judul' && !teks) { galat('Judul tidak boleh kosong.'); return; }
  jalankan(el, async () => {
    if (v === 'satu') await kirim('PUT', jalurTayang(id, pf), { [bidang]: teks });
    else await simpanSemua(id, bidang, teks);
    hapusDraf(draf);
    setUI({ ubah: null });
    toast('Tersimpan');
  });
}

const ubahTayang = (el, id, pf, isi, pesan) =>
  jalankan(el, async () => {
    await kirim('PUT', jalurTayang(id, pf), isi);
    gambar();
    toast(pesan);
  });

async function simpanLink(el) {
  const { id, pf, ref } = el.dataset;
  const link = el.value.trim();
  if (link && !bolehLink(link)) { galat('Link harus diawali http:// atau https://'); return; }
  const draf = el.dataset.draf;
  await jalankan(el, async () => {
    if (ref) await ubahStory(ref, { link });
    else await kirim('PUT', jalurTayang(id, pf), { link });
    if (nilaiDraf(draf, '').trim() === link) hapusDraf(draf);
    gambar();
    toast('Link tersimpan');
  });
}

function simpanAlasan(el) {
  const { id, pf } = el.dataset;
  const draf = drafAlasan(id, pf);
  const alasan = nilaiDraf(draf, cariKonten(data(), id).tayang[pf].alasan).trim();
  jalankan(el, async () => {
    await kirim('PUT', jalurTayang(id, pf), { alasan });
    if (nilaiDraf(draf, '').trim() === alasan) hapusDraf(draf);
    gambar();
    toast('Alasan tersimpan');
  });
}

function arsipkan(el) {
  const c = cariKonten(data(), el.dataset.v);
  konfirmasi({
    judul: 'Arsipkan konten?',
    pesan: `<b>${esc(c.judul)}</b> akan hilang dari jadwal dan daftar. Bisa dikembalikan dari Bank, Pustaka.`,
    ya: 'Ya, arsipkan',
    kelas: 'bahaya',
    saatYa: async () => {
      await kirim('DELETE', `/api/konten/${c.id}`);
      ubahUI({ ubah: null });
      location.hash = 'jadwal';
      toast('Diarsipkan. Bisa dikembalikan dari Bank, Pustaka');
    },
  });
}

/** Keluarkan dari arsip; saringan Pustaka kembali ke Semua supaya kontennya terlihat. */
function kembalikan(el) {
  const id = el.dataset.v;
  const tgl = baca().pustaka.hasil?.butir.find((b) => String(b.id) === id)?.tgl ?? baca().luar[id]?.tgl;
  jalankan(el, async () => {
    await kirim('POST', `/api/konten/${encodeURIComponent(id)}/kembalikan`);
    const { saring } = baca().pustaka;
    setPustaka({ saring: { ...saring, st: 'semua' } });
    gambar();
    toast(tgl ? `Kembali ke jadwal, ${pendek(tgl)}` : 'Konten dikembalikan');
  });
}

function lepas(el) {
  const { v, id } = el.dataset;
  konfirmasi({
    judul: `Lepas dari ${PF[v]}?`,
    pesan: `Status, link, dan teks khusus untuk ${PF[v]} di konten ini ikut hilang.`,
    ya: 'Ya, lepas',
    kelas: 'bahaya',
    saatYa: async () => {
      await kirim('DELETE', jalurTayang(id, v));
      setUI({ pf: null, ubah: null });
      toast(`Dilepas dari ${PF[v]}`);
    },
  });
}

export const ganti = { 'link-konten': simpanLink, 'link-story': simpanLink };

export const aksi = {
  'tab-pf': (el) => setUI({ pf: el.dataset.v, ubah: null }),
  'tambah-pf': (el) => {
    const { v, id } = el.dataset;
    jalankan(el, async () => {
      await kirim('PUT', jalurTayang(id, v), { status: 'Draf' });
      setUI({ pf: v, ubah: null });
      toast(`Ditambahkan ke ${PF[v]}`);
    });
  },
  'berkas-khusus': (el) => {
    const kunci = el.dataset.v;
    setUI({ khusus: { ...ui().khusus, [kunci]: !ui().khusus[kunci] } });
  },
  status: (el) => {
    const { v, id, pf } = el.dataset;
    if (cariKonten(data(), id).tayang[pf].status !== v) ubahTayang(el, id, pf, { status: v }, `Status: ${v}`);
  },
  'lepas-pf': lepas,
  'semua-tayang': (el) => {
    const c = cariKonten(data(), el.dataset.id);
    const tanpaLink = platformKonten(c).some((x) => c.tayang[x].status !== TAYANG && !c.tayang[x].link);
    if (data().aturan.jadwal.syarat.link && tanpaLink) { galat('Masih ada platform yang belum punya link tayang.'); return; }
    jalankan(el, async () => {
      for (const k of platformKonten(c).filter((x) => c.tayang[x].status !== TAYANG)) {
        await kirim('PUT', jalurTayang(c.id, k), { status: TAYANG });
      }
      gambar();
      toast('Semua platform ditandai sudah tayang');
    });
  },
  ubah: (el) => {
    setUI({ ubah: el.dataset.v });
    $('#teks-ubah')?.focus();
  },
  'batal-ubah': (el) => {
    hapusDraf(el.dataset.v);
    setUI({ ubah: null });
  },
  'simpan-teks': simpanTeks,
  'salin-konten': (el) => {
    const { id, pf, bidang } = el.dataset;
    const c = cariKonten(data(), id);
    const teks = bidang === 'tags' ? c.tags : teksPlatform(c, pf, bidang);
    salin(teks, el.closest('.blok').querySelector('p'));
  },
  'simpan-alasan': simpanAlasan,
  arsip: arsipkan,
  kembalikan,
};
