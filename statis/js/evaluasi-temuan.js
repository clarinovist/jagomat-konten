// Kartu "Yang perlu diketahui" dan sebab belum dinilai. Semua dari angka yang ada; label tetap dari server.
import { angka, desimal, esc, geserHari } from './util.js';
import { data } from './keadaan.js';
import { dalamRentang } from './rentang.js';
import { tombol } from './komponen.js';
import { tulisNilai, ukuranAktif } from './ukuran.js';

const BELUM = 'Belum dinilai';
const aturan = () => data().aturan.evaluasi;

/** Judul tanpa tagar; judul yang isinya tagar semua dibiarkan. */
export const judulRapi = (c) => c.judul.replace(/(^|\s)#\S+/g, ' ').replace(/\s+/g, ' ').trim() || c.judul;

/** [{c, h, n}] konten yang tayang di platform k dalam rentang. n = angka insight. YouTube: hanya Video soal. */
export const tayangan = (k, waktu) => data().konten
  .filter((c) => dalamRentang(c.tgl, waktu) && c.tayang[k]?.hasil && (k !== 'yt' || c.bentuk === 'soal'))
  .map((c) => ({ c, h: c.tayang[k].hasil, n: c.tayang[k].insight ?? {} }));

function median(nilai) {
  const urut = [...nilai].sort((a, b) => a - b);
  const t = Math.floor(urut.length / 2);
  return urut.length % 2 ? urut[t] : (urut[t - 1] + urut[t]) / 2;
}

// -- sebab belum dinilai --
function sebabSingkat(k, sebab) {
  if (sebab.startsWith('Dinilai dari insight')) return `umurnya belum ${aturan().baca_hari} hari`;
  if (sebab.startsWith('Tayangannya belum')) return `tayangannya di bawah ${angka(aturan().min_tayangan)}`;
  if (sebab.startsWith('Angka insight')) return `angka "${ukuranAktif(aturan(), k).nama}" belum ada`;
  if (sebab.startsWith('Insight belum')) return 'insight belum diisi';
  return 'belum ada pembanding';
}

/** Rincian singkat yang belum dinilai, sebab terbanyak dulu. */
export function rincianSebab(k, waktu) {
  const sebab = tayangan(k, waktu).filter(({ h }) => h.label === BELUM).map(({ h }) => sebabSingkat(k, h.sebab));
  if (!sebab.length) return '';
  const baris = [...new Set(sebab)].map((s) => [s, sebab.filter((x) => x === s).length]).sort((a, b) => b[1] - a[1])
    .map(([s, n]) => `<li><b>${n}</b> ${esc(s)}</li>`).join('');
  return `<div class="sebab"><small>${sebab.length} konten belum dinilai:</small><ul>${baris}</ul></div>`;
}

// -- temuan --
const buka = (k, c, isi) => tombol({ aksi: 'buka-konten', isi, kelas: 'tombol salin', data: { v: c.id, pf: k } });

/** Hanya konten yang sudah cukup umur, supaya yang baru tayang tidak menurunkan angkanya. */
function bandingBentuk(waktu) {
  const batas = geserHari(data().hari_ini, -aturan().baca_hari);
  const cukup = tayangan('ig', waktu).filter(({ c, n }) => c.tgl <= batas && n.view !== undefined);
  const [reels, feed] = ['reels', 'feed'].map((b) => cukup.filter(({ c }) => c.bentuk === b).map(({ n }) => n.view));
  if (Math.min(reels.length, feed.length) < aturan().min_konten) return null;
  const [r, f] = [median(reels), median(feed)];
  const [unggul, lain, a, b] = r >= f ? ['Reels', 'Feed', r, f] : ['Feed', 'Reels', f, r];
  if (!b || a / b < aturan().kali) return null;
  return {
    besar: `${desimal(a / b)} kali`, judul: `${unggul} lebih banyak ditonton daripada ${lain}`,
    ket: `Di Instagram, ${unggul} biasanya ditonton ${angka(Math.round(a))} kali dan ${lain} ${angka(Math.round(b))} kali. Dihitung dari ${reels.length} Reels dan ${feed.length} Feed.`,
  };
}

/** Yang paling ramai ditonton tetapi nilainya di bawah rata-rata. */
function ramaiTapiLemah(k, nama, waktu) {
  const dinilai = tayangan(k, waktu).filter(({ h }) => h.kali !== null);
  if (dinilai.length < aturan().min_konten || ukuranAktif(aturan(), k).nama === 'Tayangan') return null;
  const { c, h, n } = dinilai.reduce((a, b) => (b.n.view > a.n.view ? b : a));
  if (h.kali >= 1) return null;
  return {
    besar: `${angka(n.view)} tayangan`, judul: 'Yang paling ramai belum tentu paling berhasil',
    ket: `"${judulRapi(c)}" paling banyak ditonton di ${nama}, tetapi ${ukuranAktif(aturan(), k).nama.toLowerCase()} hanya ${tulisNilai(aturan(), k, h.nilai)}, di bawah rata-rata.`,
    aksi: buka(k, c, 'Buka kontennya'),
  };
}

function belumAdaAngka(k, nama, waktu) {
  const semua = tayangan(k, waktu);
  const kurang = semua.filter(({ h }) => h.sebab.startsWith('Angka insight'));
  if (!kurang.length || semua.some(({ h }) => h.label !== BELUM)) return null;
  const { c } = kurang.reduce((a, b) => ((b.n.view ?? 0) > (a.n.view ?? 0) ? b : a));
  return {
    besar: `${kurang.length} konten`, judul: `${nama} tinggal menunggu satu angka`,
    ket: `Isi "${ukuranAktif(aturan(), k).nama}" di halaman kontennya. Mulai dari yang paling banyak ditonton.`,
    aksi: buka(k, c, 'Isi sekarang'),
  };
}

const kartu = ({ besar, judul, ket, aksi = '' }) =>
  `<article class="temuan"><b class="angka-temuan">${besar}</b><h3>${judul}</h3><p>${esc(ket)}</p>${aksi}</article>`;

export function kartuTemuan(kelompok, waktu) {
  const isi = [
    bandingBentuk(waktu),
    ...kelompok.map(({ k, nama }) => ramaiTapiLemah(k, nama, waktu)),
    ...kelompok.map(({ k, nama }) => belumAdaAngka(k, nama, waktu)),
  ].filter(Boolean);
  if (!isi.length) return '';
  return `<section class="mb14 temuan-kartu"><h2 class="mb14">Yang perlu diketahui</h2><div class="temuan-isi">${isi.map(kartu).join('')}</div></section>`;
}
