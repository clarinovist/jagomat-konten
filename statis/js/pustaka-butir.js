// Satu konten di Pustaka, sebagai kartu atau baris, dan pengelompokan per bulan.
import { BENTUK, PF, SEMUA_PF, desimal, esc, namaBulan, pendekTahun } from './util.js';
import { data } from './keadaan.js';
import { pernahTayang } from './model.js';
import { lg, pilBentuk, pilKeadaan, tombol, videoKah } from './komponen.js';
import { tulisNilai } from './ukuran.js';

function gambarButir(b) {
  const url = b.gambar && (b.gambar.mini || (videoKah(b.gambar) ? null : b.gambar.url));
  return url ? `<img class="gb" loading="lazy" src="${esc(url)}" alt="">`
    : `<span class="gb t ${esc(b.bentuk)}">${BENTUK[b.bentuk] ?? ''}</span>`;
}

/** Saat platform disaring, label yang tampil milik platform itu. */
const labelTampil = (b, pf) => (pf ? b.platform[pf]?.label ?? null : b.label);
const tanda = (b, pf) => pilBentuk(b.bentuk) + pilKeadaan({ ...b, label: labelTampil(b, pf) });

/** "alasan" dari server milik platform dengan kelipatan tertinggi. */
const alasanTampil = (b, pf) =>
  (labelTampil(b, pf) === 'Winning' && (!pf || dinilai(b)[0]?.k === pf) ? b.alasan : '');

function keterangan(b) {
  const isi = [b.kode, b.kelompok, b.tgl ? pendekTahun(b.tgl, data().hari_ini) : 'tanpa tanggal'].filter(Boolean);
  if (b.dari) isi.push(`dipakai ulang dari ${b.dari.kode}`);
  return esc(isi.join(', '));
}

/** Platform yang sudah diberi label, kelipatan tertinggi dulu. */
const dinilai = (b) => SEMUA_PF
  .filter((k) => b.platform[k] && b.platform[k].label !== 'Belum dinilai')
  .map((k) => ({ k, h: b.platform[k] }))
  .sort((x, y) => (y.h.kali ?? 0) - (x.h.kali ?? 0));

function hasilPf(b, ringkas) {
  const daftar = dinilai(b);
  if (!daftar.length) {
    const logo = SEMUA_PF.filter((k) => k in b.platform).map(lg).join('');
    return `<span><span class="logos">${logo}</span><small>Belum ada hasil</small></span>`;
  }
  return daftar.map(({ k, h }) => {
    const angka = h.kali === null
      ? tulisNilai(data().aturan.evaluasi, k, h.nilai)
      : `${desimal(h.kali)} kali${ringkas ? '' : ' rata-rata'}`;
    return `<span aria-label="${PF[k]} ${angka}">${lg(k)}<b>${angka}</b></span>`;
  }).join('');
}

const tombolButir = (b) => (b.arsip
  ? tombol({ aksi: 'kembalikan', isi: 'Kembalikan', data: { v: b.id } })
  : `<button type="button" class="tombol" data-aksi="buka-pustaka" data-v="${esc(b.id)}" aria-label="Buka ${esc(b.judul)}">Buka</button>`);

const tombolUlang = (b) => (b.arsip || pernahTayang(b.status)
  ? tombol({ aksi: 'pakai-ulang', isi: 'Pakai ulang', data: { v: b.id } }) : '');

function kartu(b, pf) {
  const teks = alasanTampil(b, pf);
  const alasan = teks ? `<p class="als">${esc(teks)}</p>` : '';
  return `<article class="kartu">${gambarButir(b)}<div><div class="pilih">${tanda(b, pf)}</div><h3>${esc(b.judul)}</h3>
    <small>${keterangan(b)}</small><div class="hs">${hasilPf(b)}</div>${alasan}
    <div class="aksi">${tombolButir(b)}${tombolUlang(b)}</div></div></article>`;
}

const baris = (b, pf) => `<article>${gambarButir(b)}<div class="jd"><h3>${esc(b.judul)}</h3><small>${keterangan(b)}</small></div>
  <div class="hs">${hasilPf(b, true)}</div><div class="pilih">${tanda(b, pf)}</div>${tombolButir(b)}</article>`;

const kumpulan = (butir, { lihat, pfHasil }) => (lihat === 'daftar'
  ? `<div class="dft kartu">${butir.map((b) => baris(b, pfHasil)).join('')}</div>`
  : `<div class="pst">${butir.map((b) => kartu(b, pfHasil)).join('')}</div>`);

const bulanDari = (b) => (b.tgl ? b.tgl.slice(0, 7) : '');

/** Jumlah per bulan dari server; sisanya konten tanpa tanggal. */
function judulBulan(hasil, bulan) {
  const tanpa = () => hasil.jumlah - Object.values(hasil.bulan).reduce((a, n) => a + n, 0);
  const jumlah = bulan ? hasil.bulan[bulan] : tanpa();
  const nama = bulan ? namaBulan(bulan) : 'Belum dijadwalkan';
  return `<h2 class="bln">${nama} <small>${jumlah} konten</small></h2>`;
}

export function daftarPustaka(hasil, tampilan) {
  if (tampilan.urut === 'hasil') return kumpulan(hasil.butir, tampilan);
  return [...new Set(hasil.butir.map(bulanDari))]
    .map((bulan) => judulBulan(hasil, bulan) + kumpulan(hasil.butir.filter((b) => bulanDari(b) === bulan), tampilan))
    .join('');
}
