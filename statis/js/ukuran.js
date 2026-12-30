// Nama dan format ukuran winning. Angkanya dan label hasil dihitung server.
import { persen, angka } from './util.js';

const tayangan = { nama: 'Tayangan', persen: false };
const berbasis = (kata) => ({
  bagi: { nama: `Simpan + bagikan per ${kata}`, persen: true },
  like: { nama: `Suka per ${kata}`, persen: true },
  view: tayangan,
});

export const UKURAN = {
  ig: berbasis('jangkauan'),
  tt: berbasis('tayangan'),
  yt: {
    tonton: { nama: 'Rata-rata video ditonton', persen: true },
    subs: { nama: 'Subscriber baru', persen: false },
    view: tayangan,
  },
};

export const ukuranAktif = (aturan, k) => UKURAN[k][aturan.ukuran[k]] ?? Object.values(UKURAN[k])[0];
export const tulisNilai = (aturan, k, n) => (ukuranAktif(aturan, k).persen ? persen(n) : angka(n));
