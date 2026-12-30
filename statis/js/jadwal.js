// Halaman Jadwal: kalender, daftar, dan story, rentang 5 minggu.
import { PF, SEMUA_PF, BENTUK, HARI, TAYANG, esc, deretMinggu, senin, geserHari, pendek, namaPendek, rentang } from './util.js';
import { data, ui, setUI } from './keadaan.js';
import { platformKonten, statusKonten, storyHari, storyDipakai, siap, labelStory, urutJadwal } from './model.js';
import { baris, capL, kepala, lg, logos, mediaKecil, pil, pilPf, pilihan, tombol, tombolAturan, kosong } from './komponen.js';

export const JUMLAH_MINGGU = 5;
export const layarSempit = () => matchMedia('(max-width:820px)').matches;

export const mingguJadwal = () => {
  const awal = geserHari(senin(data().hari_ini), ui().geserJadwal * JUMLAH_MINGGU * 7);
  return deretMinggu(awal, JUMLAH_MINGGU);
};

const storyAtas = (s) => (siap(s) ? mediaKecil(s.berkas[0], `Pratinjau story ${s.tema}`) : '');
const seniStory = (s) =>
  (siap(s) ? `<span class="st">${storyAtas(s)}</span>` : `<span class="st kosongan">${esc(labelStory(data(), s))}</span>`);

function kartuStoryMinggu(hari) {
  const daftar = hari.map((tgl) => storyHari(data(), tgl)).filter((s) => storyDipakai(data(), s));
  if (!daftar.length) return '';
  const kurang = daftar.filter((s) => labelStory(data(), s) === 'Perlu aset').length;
  const lengkap = daftar.every(siap) ? pil('Sudah', 'Aset lengkap') : '';
  const tanda = kurang ? pil('kurang', `${kurang} story perlu aset`) : lengkap;
  const sel = daftar
    .map((s) => `<button type="button" data-aksi="buka-story" data-v="${s.tgl}"><b>${namaPendek(s.tgl)}</b>${seniStory(s)}
      <span>${esc(s.tema)}</span><small>${esc(labelStory(data(), s))}</small></button>`)
    .join('');
  return `<section class="kartu minggu"><div class="kepala rapat"><div><h2>${rentang(hari[0], hari[6])}</h2></div>${tanda}</div>
    <div class="mg">${sel}</div></section>`;
}

function daftarMinggu(minggu, konten) {
  const bagian = minggu
    .map((hari) => {
      const isi = konten.filter((c) => hari.includes(c.tgl));
      return isi.length
        ? `<section class="kartu minggu"><h2>${rentang(hari[0], hari[6])}</h2><div class="daftar">${isi.map((c) => baris(c)).join('')}</div></section>`
        : '';
    })
    .join('');
  return bagian || kosong('Belum ada jadwal', 'Tidak ada konten pada rentang ini.');
}

/** Label hasil di kalender; "N dari M tayang" selalu tetap ditulis. */
function kakiAcara(c) {
  const status = statusKonten(c);
  const winning = c.label === 'Winning';
  const teks = c.label === 'Tidak winning' && status === TAYANG ? c.label : status;
  const ket = winning && status === TAYANG ? '' : `<span>${esc(teks)}</span>`;
  return `<span class="kaki">${logos(c)}${winning ? capL('Winning') : ''}${ket}</span>`;
}

const acaraKalender = (c) =>
  `<button type="button" class="ev ${esc(c.bentuk)}" data-aksi="buka-konten" data-v="${esc(c.id)}">
    <span class="jn">${BENTUK[c.bentuk] ?? ''}, ${esc(c.jam)}</span>${esc(c.judul)}
    ${kakiAcara(c)}</button>`;

function storyKalender(tgl) {
  const s = storyHari(data(), tgl);
  if (!storyDipakai(data(), s)) return '';
  const label = labelStory(data(), s);
  const teks = siap(s) || s.status === TAYANG ? `Story: ${esc(s.tema)}` : label === 'Kosong' ? 'Story kosong' : 'Story perlu aset';
  const kelas = label === 'Perlu aset' ? ' kurang' : label === 'Kosong' ? ' lalu' : '';
  return `<button type="button" class="sb${kelas}" data-aksi="buka-story" data-v="${tgl}">${teks}</button>`;
}

function selHari(tgl, awal, konten, pakaiStory) {
  const kini = tgl === data().hari_ini;
  const nomor = kini ? 'Hari ini' : tgl.endsWith('-01') || tgl === awal ? pendek(tgl) : Number(tgl.slice(8));
  return `<div class="${kini ? 'ini' : ''}"><span><span class="n">${nomor}</span></span>
    ${konten.filter((c) => c.tgl === tgl).map(acaraKalender).join('')}${pakaiStory ? storyKalender(tgl) : ''}</div>`;
}

function kalender(minggu, konten, pakaiStory) {
  const judul = HARI.map((h) => `<div class="hari">${h}</div>`).join('');
  const sel = minggu.flat().map((tgl) => selHari(tgl, minggu[0][0], konten, pakaiStory)).join('');
  return `<div class="kal">${judul}${sel}</div>`;
}

function alat(mode) {
  const { filter } = ui();
  const saring = mode === 'story'
    ? pilPf('ig', 'Story hanya di Instagram')
    : pilihan({ aksi: 'filter', v: 'semua', isi: 'Semua', on: filter === 'semua' })
      + SEMUA_PF.map((k) => pilihan({ aksi: 'filter', v: k, isi: lg(k) + PF[k], on: filter === k })).join('');
  const tampilan = [['kalender', 'Kalender'], ['daftar', 'Daftar'], ['story', 'Story']]
    .map(([v, isi]) => pilihan({ aksi: 'tampil', v, isi, on: mode === v }))
    .join('');
  const geser = [[-1, 'Sebelumnya'], [0, 'Minggu ini'], [1, 'Berikutnya']]
    .map(([v, isi]) => tombol({ aksi: 'geser-jadwal', isi, kelas: 'tombol salin', data: { v } }))
    .join('');
  return `<div class="alat"><div class="pilih">${saring}</div><div class="pilih tampilan">${tampilan}</div></div>
    <div class="alat"><div class="pilih">${geser}</div></div>`;
}

function belumDijadwalkan(konten) {
  const isi = konten.filter((c) => !c.tgl);
  return isi.length
    ? `<section class="kartu minggu"><h2>Belum dijadwalkan</h2><div class="daftar">${isi.map((c) => baris(c)).join('')}</div></section>`
    : '';
}

export function tampilJadwal() {
  const { filter, tampil } = ui();
  const mode = layarSempit() && tampil === 'kalender' ? 'daftar' : tampil;
  const minggu = mingguJadwal();
  const konten = urutJadwal(data().konten.filter((c) => filter === 'semua' || platformKonten(c).includes(filter)));
  const pakaiStory = filter === 'semua' || filter === 'ig';
  const badan = {
    story: () => minggu.map(kartuStoryMinggu).join(''),
    daftar: () => belumDijadwalkan(konten) + daftarMinggu(minggu, konten),
    kalender: () => belumDijadwalkan(konten) + kalender(minggu, konten, pakaiStory),
  }[mode]();
  const tambah = tombol({ aksi: 'jadwal-baru', isi: 'Tambah konten', kelas: 'tombol utama' });
  const aksiKepala = `<div class="pilih">${tombolAturan(mode === 'story' ? 'story' : 'jadwal')}${tambah}</div>`;
  return kepala('Jadwal posting', rentang(minggu[0][0], minggu[minggu.length - 1][6]), aksiKepala) + alat(mode) + badan;
}

export const aksi = {
  filter: (el) => setUI({ filter: el.dataset.v }),
  tampil: (el) => setUI({ tampil: el.dataset.v }),
  'geser-jadwal': (el) => {
    const n = Number(el.dataset.v);
    setUI({ geserJadwal: n ? ui().geserJadwal + n : 0 });
  },
};
