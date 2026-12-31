// Halaman satu story harian (Instagram).
import { JAM, POLA_JAM, STATUS, esc, panjang, tanggalSah, bolehLink } from './util.js';
import { data, ui, setUI, gambar, hapusDraf, nilaiDraf } from './keadaan.js';
import { jalankan, toast, galat } from './aksi.js';
import { storyHari, siap, labelStory } from './model.js';
import { areaTeks, kolom, kosong, pilPf, pilStatus, pilihan, tautanKembali, tombol } from './komponen.js';
import { galeri, tombolUnduh, areaUnggah } from './berkas.js';
import { formInsight } from './insight.js';
import { ubahStory } from './simpan-story.js';
import { tampilJadwal } from './jadwal.js';

const kunciUbah = (s) => `story:${s.tgl}`;

function kartuAset(s) {
  const isi = siap(s) ? galeri(s.berkas, `Story ${s.tema}`) : kosong(esc(labelStory(data(), s)), 'Aset tegak 9:16');
  return `<section class="kartu"><h2 class="mb14">Aset 9:16</h2><div class="satu">${isi}</div>${tombolUnduh(s.berkas)}
    ${areaUnggah({ tujuan: { jenis: 'story', ref: s.tgl }, label: 'Unggah gambar atau video' })}</section>`;
}

function kartuStatus(s) {
  const status = STATUS.map((v) => pilihan({ aksi: 'status-story', v, isi: v, on: v === s.status, data: { ref: s.tgl } })).join('');
  const draf = `link:story:${s.tgl}`;
  const tautan = bolehLink(s.link) && nilaiDraf(draf, s.link) === s.link
    ? `<a class="kembali" href="${esc(s.link)}" target="_blank" rel="noopener noreferrer">Buka postingan</a>` : '';
  return `<section class="kartu"><h2>Status</h2><div class="pilih mt14 mb14" data-grup="status">${status}</div>
    ${kolom({ label: 'Link tayang', jenis: 'url', draf, nilai: s.link, placeholder: 'Tempel link setelah diposting', 'data-ganti': 'link-story', 'data-ref': s.tgl })}${tautan}</section>`;
}

function formCatatan(s) {
  const jam = [...new Set([...JAM, s.jam])].sort().join(', ');
  return `<form data-form="story" data-ref="${s.tgl}" class="mt12">
    ${kolom({ label: 'Tema', name: 'tema', draf: `story:${s.tgl}:tema`, nilai: s.tema, required: true })}
    <div class="mt12">${kolom({ label: `Jam (contoh ${jam})`, name: 'jam', draf: `story:${s.tgl}:jam`, nilai: s.jam, pattern: POLA_JAM, required: true })}</div>
    <div class="mt12">${areaTeks({ label: 'Stiker dan catatan', draf: `story:${s.tgl}:catatan`, nilai: s.catatan, name: 'catatan' })}</div>
    <div class="aksi"><button class="tombol utama">Simpan</button>
    ${tombol({ aksi: 'batal-ubah', isi: 'Batal', data: { v: `story:${s.tgl}:` } })}</div></form>`;
}

function kartuCatatan(s) {
  const edit = ui().ubah === kunciUbah(s);
  const ubah = edit ? '' : tombol({ aksi: 'ubah', isi: 'Ubah', kelas: 'tombol salin', data: { v: kunciUbah(s) } });
  return `<section class="kartu"><header class="kepala rapat"><h2>Stiker dan catatan</h2>${ubah}</header>
    ${edit ? formCatatan(s) : `<p class="mt8 catatan-teks">${esc(s.catatan || 'Belum ada catatan.')}</p>`}</section>`;
}

export function tampilStory(tgl) {
  if (!tanggalSah(tgl)) return tampilJadwal();
  const s = storyHari(data(), tgl);
  return `${tautanKembali('jadwal', 'Kembali ke jadwal')}
    <div class="kepala mt12"><div><h1>Story: ${esc(s.tema)}</h1><p>${panjang(tgl)} pukul ${esc(s.jam)}</p></div>
    <div class="pilih tengah">${pilPf('ig')}${pilStatus(labelStory(data(), s))}</div></div>
    <div class="detail">${kartuAset(s)}<div class="stack-kiri">${kartuStatus(s)}${kartuCatatan(s)}
    ${formInsight({ jenis: 'story', ref: s.tgl, nilai: s.insight, otomatis: s.insight_api, judul: 'Insight story' })}</div></div>`;
}

async function simpanCatatan(form, tombolKirim) {
  const { ref } = form.dataset;
  const [tema, jam, catatan] = ['tema', 'jam', 'catatan'].map((n) => form.elements[n].value.trim());
  if (!tema) { galat('Tema tidak boleh kosong.'); return; }
  await jalankan(tombolKirim, async () => {
    await ubahStory(ref, { tema, jam, catatan });
    hapusDraf(`story:${ref}:`);
    setUI({ ubah: null });
    toast('Story tersimpan');
  });
}

export const formulir = { story: simpanCatatan };
export const aksi = {
  'status-story': (el) => {
    const { v, ref } = el.dataset;
    if (storyHari(data(), ref).status === v) return;
    jalankan(el, async () => {
      await ubahStory(ref, { status: v });
      gambar();
      toast(`Status: ${v}`);
    });
  },
};
