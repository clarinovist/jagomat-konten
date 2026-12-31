// Halaman Jadwal: kalender, daftar, dan story, rentang 5 minggu.
import { HARI, PF, SEMUA_PF, TAYANG, esc, deretMinggu, senin, geserHari, hariKe, namaPendek, pendek, rentang } from './util.js';
import { data, ui, setUI } from './keadaan.js';
import { statusKonten, storyHari, storyDipakai, siap, labelStory } from './model.js';
import { kepala, kosong, lg, mediaKecil, pil, pilPf, pilihan, tombol, tombolAturan } from './komponen.js';
import { barisAcara, barisStoryHari, kontenTersaring, pakaiStory, storyTgl, titik } from './jadwal-butir.js';
import { kalender } from './jadwal-kalender.js';

export const JUMLAH_MINGGU = 5;
/** Di bawah lebar ini tujuh kolom tidak terbaca, jadi kalender diganti daftar. Sama dengan batas di jadwal.css. */
export const LAYAR_DAFTAR = '(max-width:1120px)';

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

/** Story hanya ditulis di daftar bila sudah ada asetnya atau sudah waktunya disiapkan. */
const storyDitulis = (tgl) => pakaiStory() && ['siap', 'dekat'].includes(storyTgl(tgl).keadaan);

function hariDaftar({ tgl, isi }) {
  const nama = HARI[hariKe(tgl)];
  const [judul, ket] = tgl === data().hari_ini ? ['Hari ini', `${nama}, ${pendek(tgl)}`] : [pendek(tgl), nama];
  return `<section><h3>${judul}<small>${ket}</small></h3>
    <div>${isi.map((c) => barisAcara(c)).join('')}${storyDitulis(tgl) ? barisStoryHari(tgl) : ''}</div></section>`;
}

/** Hari lewat yang semua kontennya sudah tayang dilipat; yang masih tertinggal tetap terlihat. */
function daftar(minggu) {
  const konten = kontenTersaring();
  const kini = data().hari_ini;
  const hari = minggu.flat().map((tgl) => ({ tgl, isi: konten.filter((c) => c.tgl === tgl) }))
    .filter(({ tgl, isi }) => isi.length || storyDitulis(tgl));
  if (!hari.length) return kosong('Belum ada jadwal', 'Tidak ada konten pada rentang ini.');
  const rentangLewat = minggu.flat().at(-1) < kini;
  const beres = ({ tgl, isi }) => !rentangLewat && tgl < kini && isi.every((c) => statusKonten(c) === TAYANG);
  const lalu = hari.filter(beres);
  const { laluBuka } = ui();
  const jumlah = lalu.reduce((n, h) => n + h.isi.length, 0);
  const lipatan = lalu.length
    ? `<div class="lipatan"><button type="button" data-aksi="buka-lalu" aria-expanded="${laluBuka}">Hari yang sudah lewat, ${jumlah} konten tayang</button></div>
      ${laluBuka ? lalu.map(hariDaftar).join('') : ''}` : '';
  return `<div class="daftar-hari">${lipatan}${hari.filter((h) => !beres(h)).map(hariDaftar).join('')}</div>`;
}

const panah = (jalur) => `<svg class="panah" viewBox="0 0 24 24" aria-hidden="true"><path d="${jalur}"/></svg>`;

function alat(mode) {
  const { filter } = ui();
  const geser = [[-1, panah('M15 5l-7 7 7 7'), 'Sebelumnya'], [0, 'Minggu ini', 'Minggu ini'], [1, panah('M9 5l7 7-7 7'), 'Berikutnya']]
    .map(([v, isi, sebut]) => `<button type="button" data-aksi="geser-jadwal" data-v="${v}" aria-label="${sebut}">${isi}</button>`).join('');
  const saring = mode === 'story'
    ? pilPf('ig', 'Story hanya di Instagram')
    : pilihan({ aksi: 'filter', v: 'semua', isi: 'Semua', on: filter === 'semua' })
      + SEMUA_PF.map((k) => pilihan({ aksi: 'filter', v: k, isi: `${lg(k)}<span>${PF[k]}</span>`, on: filter === k })).join('');
  const tampilan = [['kalender', 'Kalender'], ['daftar', 'Daftar'], ['story', 'Story']]
    .map(([v, isi]) => pilihan({ aksi: 'tampil', v, isi, on: mode === v }))
    .join('');
  return `<div class="bilah"><div class="grup geser-waktu">${geser}</div><div class="grup saring-platform">${saring}</div><div class="grup tampilan">${tampilan}</div></div>`;
}

/** Baris kecil di atas kalender: yang belum bertanggal, story yang ditagih, dan arti tandanya. */
function info(minggu) {
  const tanpa = kontenTersaring().filter((c) => !c.tgl).length;
  const story = pakaiStory() ? minggu.flat().map((tgl) => storyTgl(tgl).keadaan) : [];
  const dekat = story.filter((k) => k === 'dekat').length;
  const perlu = story.filter((k) => k === 'perlu').length;
  const { ingat_aset: ingat } = data().aturan.story;
  const waktu = ingat ? `dalam ${ingat} hari` : 'hari ini';
  const kiri = [
    tanpa ? tombol({ aksi: 'buka-tanpa-tanggal', isi: `${tanpa} konten belum bertanggal`, kelas: '' }) : '',
    dekat ? tombol({ aksi: 'tampil', isi: `${dekat} story perlu aset ${waktu}`, kelas: 'dekat', data: { v: 'story' } }) : '',
    perlu ? `<span>${perlu} story berikutnya belum ada aset</span>` : '',
  ].join('');
  const kunci = ['Draf', 'Terjadwal', TAYANG].map((s) => `<span>${titik(s)}<span aria-hidden="true">${s}</span></span>`).join('');
  return `<div class="info-jadwal"><div>${kiri}</div><div class="arti">${kunci}</div></div>`;
}

export function tampilJadwal() {
  const { tampil } = ui();
  const mode = matchMedia(LAYAR_DAFTAR).matches && tampil === 'kalender' ? 'daftar' : tampil;
  const minggu = mingguJadwal();
  const badan = {
    story: () => minggu.map(kartuStoryMinggu).join(''),
    daftar: () => info(minggu) + daftar(minggu),
    kalender: () => info(minggu) + kalender(minggu),
  }[mode]();
  const tambah = tombol({ aksi: 'jadwal-baru', isi: 'Tambah konten', kelas: 'tombol utama' });
  const aksiKepala = `<div class="pilih">${tombolAturan(mode === 'story' ? 'story' : 'jadwal')}${tambah}</div>`;
  return `<div class="jadwal">${kepala('Jadwal posting', rentang(minggu[0][0], minggu[minggu.length - 1][6]), aksiKepala)}${alat(mode)}${badan}</div>`;
}

export const aksi = {
  filter: (el) => setUI({ filter: el.dataset.v }),
  tampil: (el) => setUI({ tampil: el.dataset.v }),
  'buka-lalu': () => setUI({ laluBuka: !ui().laluBuka }),
  'geser-jadwal': (el) => {
    const n = Number(el.dataset.v);
    setUI({ geserJadwal: n ? ui().geserJadwal + n : 0 });
  },
};
