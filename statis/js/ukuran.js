// Ukuran winning per platform. Angka yang belum diisi menghasilkan null, bukan 0.
import { persen, angka } from './util.js';

const ada = (v) => (v === undefined || v === null || v === '' ? null : Number(v));
const per = (a, b) => (a !== null && b > 0 ? (a / b) * 100 : null);
const simpanBagi = (i) => (ada(i.simpan) === null && ada(i.bagi) === null ? null : (ada(i.simpan) ?? 0) + (ada(i.bagi) ?? 0));

const tayangan = { nama: 'Tayangan', hitung: (i) => ada(i.view), persen: false };
const berbasis = (dasar, kata) => ({
  bagi: { nama: `Simpan + bagikan per ${kata}`, hitung: (i) => per(simpanBagi(i), Number(i[dasar])), persen: true },
  like: { nama: `Suka per ${kata}`, hitung: (i) => per(ada(i.like), Number(i[dasar])), persen: true },
  view: tayangan,
});

export const UKURAN = {
  ig: berbasis('reach', 'jangkauan'),
  tt: berbasis('view', 'tayangan'),
  yt: {
    tonton: { nama: 'Rata-rata video ditonton', hitung: (i) => ada(i.tonton), persen: true },
    subs: { nama: 'Subscriber baru', hitung: (i) => ada(i.subs), persen: false },
    view: tayangan,
  },
};

export const ukuranAktif = (aturan, k) => UKURAN[k][aturan.ukuran[k]] ?? Object.values(UKURAN[k])[0];
export const skor = (aturan, k, insight) => (insight ? ukuranAktif(aturan, k).hitung(insight) : null);
export const tulisNilai = (aturan, k, n) => (ukuranAktif(aturan, k).persen ? persen(n) : angka(n));
