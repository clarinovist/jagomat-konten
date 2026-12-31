// Galeri berkas, area unggah dengan kemajuan, unduh, dan hapus.
import { kirim, unggahKeServer } from './api.js';
import { $, galat, hapusGalat, toast } from './aksi.js';
import { baca, data, gambar, setUnggahan } from './keadaan.js';
import { buatMini, berkasBaru } from './mini.js';
import { konfirmasi } from './dialog.js';
import { media, tombol } from './komponen.js';
import { pastikanStory } from './simpan-story.js';
import { esc } from './util.js';

const MB = 1024 * 1024;
const JEDA_UNDUH_MS = 600;
const EKSTENSI = /\.(png|jpe?g|webp|mp4|mov)$/i;
const EKSTENSI_VIDEO = /\.(mp4|mov)$/i;
const SARAN = {
  video: ['Video', 'Ekspor ulang di CapCut: 1080p, 30 fps, bitrate rendah.'],
  gambar: ['Gambar', 'Simpan ulang sebagai JPG.'],
};
export const TERIMA = 'image/png,image/jpeg,image/webp,video/mp4,video/quicktime';

const tombolHapus = (b) =>
  tombol({ aksi: 'hapus-berkas', isi: 'Hapus', kelas: 'tombol hapus-kecil', data: { v: b.id, nama: b.nama } });

export function galeri(berkas, alt) {
  const slide = berkas
    .map((b, i) => `<figure>${media(b, `${alt}, berkas ${i + 1} dari ${berkas.length}`)}
      <figcaption><span class="nama" title="${esc(b.nama)}">${esc(b.nama)}</span>${tombolHapus(b)}</figcaption></figure>`)
    .join('');
  const geser = berkas.length > 1
    ? `<div class="pilih tengah">${tombol({ aksi: 'geser', isi: 'Sebelumnya', data: { v: -1 } })}
       ${tombol({ aksi: 'geser', isi: 'Berikutnya', data: { v: 1 } })}<small>${berkas.length} berkas</small></div>`
    : '';
  return `<div class="geser" tabindex="0" aria-label="Pratinjau, geser ke samping">${slide}</div>${geser}`;
}

export const tombolUnduh = (berkas) =>
  (berkas.length
    ? `<div class="aksi">${tombol({ aksi: 'unduh', isi: berkas.length > 1 ? 'Unduh semua' : 'Unduh', kelas: 'tombol', data: { v: berkas.map((b) => b.id).join(',') } })}</div>`
    : '');

export function isiKemajuan(u) {
  if (!u) return '';
  const teks = u.nama ? `Mengunggah ${u.ke} dari ${u.dari}: ${esc(u.nama)} (${u.persen}%)` : 'Menyiapkan...';
  return `<span>${teks}</span><progress max="100" value="${u.persen ?? 0}"></progress>`;
}

/** tujuan: {jenis, ref, pf?, slot?}. Slot iklan hanya satu berkas. */
export function areaUnggah({ tujuan, label, ket = '' }) {
  const kunci = [tujuan.jenis, tujuan.ref, tujuan.slot].filter(Boolean).join(':');
  const u = baca().unggahan[kunci];
  return `<label class="unggah${u ? ' sibuk' : ''}"><input type="file" data-ganti="unggah" data-kunci="${esc(kunci)}"
      data-jenis="${tujuan.jenis}" data-ref="${esc(tujuan.ref)}" data-pf="${tujuan.pf ?? ''}" data-slot="${tujuan.slot ?? ''}"
      accept="${TERIMA}"${tujuan.slot ? '' : ' multiple'}${u ? ' disabled' : ''}>
    <span>${label}${ket ? `<br><small>${ket}</small>` : ''}<br><small>${ketBatas()}</small></span></label>
    <div class="kemajuan" data-progres="${esc(kunci)}" role="status">${isiKemajuan(u)}</div>`;
}

/** Dibulatkan ke atas, supaya 50 MB lebih sedikit tidak tertulis "50 MB". */
const tulisMB = (byte) => `${(Math.ceil((byte / MB) * 10) / 10).toLocaleString('id-ID')} MB`;

function ketBatas() {
  const { gambar: maksGambar, video } = data().batas_unggah;
  return `Gambar maks ${tulisMB(maksGambar)}, video maks ${tulisMB(video)}.`;
}

/** Pemeriksaan awal supaya tidak menunggu unggahan yang pasti ditolak; server tetap penentunya. */
function tolak(berkas) {
  if (!EKSTENSI.test(berkas.name)) return 'Jenisnya tidak didukung (png, jpg, webp, mp4, mov).';
  const jenis = EKSTENSI_VIDEO.test(berkas.name) ? 'video' : 'gambar';
  const batas = data().batas_unggah[jenis];
  if (berkas.size <= batas) return null;
  const [nama, saran] = SARAN[jenis];
  return `${nama} ini ${tulisMB(berkas.size)}. Batasnya ${tulisMB(batas)}. ${saran}`;
}

function tampilkanKemajuan(kunci, info) {
  setUnggahan(kunci, info);
  const u = baca().unggahan[kunci];
  document.querySelectorAll(`[data-progres="${CSS.escape(kunci)}"]`).forEach((el) => { el.innerHTML = isiKemajuan(u); });
}

/** Unggah berurutan; kembalikan daftar kegagalan. */
async function unggahSemua(kunci, param, berkas) {
  const gagal = [];
  for (const [i, f] of berkas.entries()) {
    const sebab = tolak(f);
    if (sebab) { gagal.push(`${f.name}: ${sebab}`); continue; }
    const info = { nama: f.name, ke: i + 1, dari: berkas.length, persen: 0 };
    tampilkanKemajuan(kunci, info);
    try {
      const sebelum = data();
      const hasil = await unggahKeServer(param, f, (persen) => tampilkanKemajuan(kunci, { persen }));
      const baru = berkasBaru(sebelum, hasil, f.name);
      if (baru) await buatMini(baru.id, f.type || f.name, async () => f);
      gambar();
    } catch (e) {
      gagal.push(`${f.name}: ${e.message}`);
      if (e.kode === 401) break;
    }
  }
  return gagal;
}

async function prosesUnggah(el) {
  const berkas = [...el.files];
  el.value = '';
  const { kunci, jenis, ref, pf, slot } = el.dataset;
  if (!berkas.length || baca().unggahan[kunci]) return;
  const param = { jenis, ref, ...(pf && { platform: pf }), ...(slot && { slot }) };
  hapusGalat();
  setUnggahan(kunci, { persen: 0 });
  gambar();
  let gagal = [];
  try {
    if (jenis === 'story') await pastikanStory(ref);
    gagal = await unggahSemua(kunci, param, berkas);
  } catch (e) {
    console.error('unggah', e);
    gagal = [e.message];
  } finally {
    setUnggahan(kunci, null);
    gambar();
  }
  if (gagal.length) galat(`Gagal diunggah. ${gagal.join(' ')}`);
  else toast(`${berkas.length} berkas terunggah`);
}

async function unduh(el) {
  el.disabled = true;
  for (const id of el.dataset.v.split(',')) {
    const a = document.createElement('a');
    a.href = `/berkas/${encodeURIComponent(id)}?unduh=1`;
    a.download = '';
    document.body.append(a);
    a.click();
    a.remove();
    await new Promise((lanjut) => { setTimeout(lanjut, JEDA_UNDUH_MS); });
  }
  el.disabled = false;
}

export const ganti = { unggah: prosesUnggah };
export const aksi = {
  unduh,
  geser: (el) => {
    const g = $('.geser', el.closest('section'));
    const halus = matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth';
    g.scrollBy({ left: Number(el.dataset.v) * (g.clientWidth + 10), behavior: halus });
  },
  'hapus-berkas': (el) =>
    konfirmasi({
      judul: 'Hapus berkas?',
      pesan: `Berkas <b>${esc(el.dataset.nama)}</b> akan dilepas dari sini.`,
      ya: 'Ya, hapus',
      kelas: 'bahaya',
      saatYa: async () => {
        await kirim('DELETE', `/api/berkas/${encodeURIComponent(el.dataset.v)}`);
        gambar();
        toast('Berkas dihapus');
      },
    }),
};
