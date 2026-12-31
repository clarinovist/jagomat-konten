// Kartu followers dan angka insight per platform untuk rentang yang dipilih.
import { PF, angka, persen, pendek, bolehLink, esc } from './util.js';
import { data } from './keadaan.js';
import { lg, kosong, tombol } from './komponen.js';
import { dalamRentang } from './rentang.js';

const RINCIAN = {
  ig: [['reach', 'Jangkauan'], ['view', 'Tayangan'], ['like', 'Suka']],
  tt: [['view', 'Tayangan'], ['like', 'Suka'], ['bagi', 'Dibagikan']],
  yt: [['view', 'Tayangan'], ['like', 'Suka'], ['subs', 'Dari video']],
};

/**
 * Titik akhir = catatan terakhir s.d. akhir rentang; titik awal = catatan terakhir sebelum rentang,
 * atau catatan pertama di dalamnya. awal null berarti belum ada pembanding.
 */
export function tumbuh(titik, { dari, sampai }) {
  const sampaiAkhir = titik.filter((t) => t.tgl <= sampai);
  const akhir = sampaiAkhir[sampaiAkhir.length - 1];
  if (!akhir) return null;
  const awal = sampaiAkhir.filter((t) => t.tgl < dari).pop() ?? sampaiAkhir[0];
  return { akhir, awal: awal === akhir ? null : awal };
}

const tanda = (n) => `${n > 0 ? '+' : ''}${angka(n)}`;

function naik(t) {
  if (!t?.awal) return '';
  const beda = t.akhir.jumlah - t.awal.jumlah;
  const bagian = t.awal.jumlah ? ` (${persen((beda / t.awal.jumlah) * 100)})` : '';
  return `<span class="naik">${tanda(beda)}${bagian}</span>`;
}

function grafik(titik) {
  const nilai = titik.map((t) => t.jumlah);
  const [bawah, atas] = [Math.min(...nilai), Math.max(...nilai)];
  const d = nilai
    .map((v, i) => [(i / (nilai.length - 1)) * 300, 50 - ((v - bawah) / (atas - bawah || 1)) * 44].map((n) => n.toFixed(1)).join(' '))
    .join('L');
  return `<svg viewBox="0 0 300 54" preserveAspectRatio="none" aria-hidden="true"><path class="isi-grafik" d="M${d}L300 54L0 54Z"/>
    <path class="garis-grafik" d="M${d}" vector-effect="non-scaling-stroke"/></svg>`;
}

const satuan = (k) => (k === 'yt' ? 'subscriber' : 'followers');

function angkaFollowers(k, titik, t, waktu) {
  if (!t) return kosong('Belum ada data', 'Catat jumlah followers untuk mulai melihat progres.');
  const garis = titik.filter((x) => x === t.awal || dalamRentang(x.tgl, waktu));
  const lama = t.akhir.tgl < waktu.dari ? `, catatan ${pendek(t.akhir.tgl)}` : '';
  return `<div class="besar">${angka(t.akhir.jumlah)}</div><small>${satuan(k)}${lama}</small>
    ${garis.length > 1 ? grafik(garis) : '<p class="kecil mb12">Grafik muncul setelah ada dua catatan.</p>'}`;
}

function barTarget(t, target) {
  if (!target) return '<small>Target belum diatur.</small>';
  if (!t) return `<small>Target ${angka(target)}.</small>`;
  const bagian = (t.akhir.jumlah / target) * 100;
  return `<div class="bar mt12"><i data-lebar="${Math.min(100, bagian).toFixed(1)}"></i></div><small>${persen(bagian)} dari target ${angka(target)}</small>`;
}

function sebelumnya(k, titik, waktu) {
  const lalu = tumbuh(titik, waktu.sebelum);
  return lalu?.awal ? `<br><small>Rentang sebelumnya ${tanda(lalu.akhir.jumlah - lalu.awal.jumlah)} ${satuan(k)}</small>` : '';
}

/** Jumlah satu angka insight dari konten bertanggal di dalam rentang; null bila belum ada isinya. */
function jumlah(k, x, waktu) {
  const nilai = data().konten
    .filter((c) => dalamRentang(c.tgl, waktu))
    .map((c) => c.tayang[k]?.insight?.[x])
    .filter((v) => v !== undefined && v !== null);
  return nilai.length ? nilai.reduce((a, b) => a + Number(b), 0) : null;
}

function banding(kini, lalu) {
  if (kini === null || !lalu) return '';
  const arah = kini >= lalu ? ['beda-naik', 'naik'] : ['beda-turun', 'turun'];
  return `<small class="${arah[0]}">${arah[1]} ${persen((Math.abs(kini - lalu) / lalu) * 100)}</small>`;
}

const rincian = (k, waktu) =>
  RINCIAN[k].map(([x, nama]) => {
    const kini = jumlah(k, x, waktu);
    return `<div><dt>${nama}</dt><dd>${kini === null ? '-' : angka(kini)}</dd>${banding(kini, jumlah(k, x, waktu.sebelum))}</div>`;
  }).join('');

export function kartuKpi(k, waktu) {
  const titik = [...(data().pengikut?.[k] ?? [])].sort((a, b) => a.tgl.localeCompare(b.tgl));
  const t = tumbuh(titik, waktu);
  const { target, profil } = data().aturan.home;
  const tautan = bolehLink(profil[k])
    ? `<a class="kembali" href="${esc(profil[k])}" target="_blank" rel="noopener noreferrer">Buka profil</a>` : '';
  const catat = tombol({ aksi: 'catat-followers', isi: 'Catat followers', kelas: 'tombol salin', data: { v: k } });
  return `<section class="kartu kpi w-${k}"><header><h2>${lg(k)}${PF[k]}</h2>${naik(t)}</header>
    ${angkaFollowers(k, titik, t, waktu)}${barTarget(t, target[k])}${sebelumnya(k, titik, waktu)}
    <dl>${rincian(k, waktu)}</dl><div class="aksi">${catat}</div>${tautan}</section>`;
}
