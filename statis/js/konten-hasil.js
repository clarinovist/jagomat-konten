// Hasil konten: label dan angka dari server, alasan, dan jejak pakai ulang.
import { PF, desimal, esc, pendek } from './util.js';
import { data } from './keadaan.js';
import { cariKonten, platformKonten } from './model.js';
import { areaTeks, capL, tombol } from './komponen.js';
import { tulisNilai, ukuranAktif } from './ukuran.js';

export const drafAlasan = (id, k) => `alasan:${id}:${k}`;
const tautanAturan = '<a class="kembali" href="#aturan-evaluasi">Atur batas winning</a>';

function rincian(h, k) {
  const { evaluasi } = data().aturan;
  const kali = h.kali === null ? '' : `<p><b>${desimal(h.kali)} kali rata-rata</b> konten lain di ${PF[k]}.
    Disebut winning mulai ${desimal(evaluasi.kali)} kali.</p>`;
  const nilai = h.nilai === null ? '' : `${ukuranAktif(evaluasi, k).nama} ${tulisNilai(evaluasi, k, h.nilai)}, `;
  const sedikit = h.pembanding < evaluasi.min_konten ? ' Pembandingnya masih sedikit, jadi ini baru petunjuk.' : '';
  return `${kali}<small>${nilai}dibandingkan dengan ${h.pembanding} konten.${sedikit}</small>`;
}

function isianAlasan(c, k) {
  const isian = areaTeks({
    label: 'Kenapa hasilnya begini?', draf: drafAlasan(c.id, k), nilai: c.tayang[k].alasan,
    rows: 3, maxlength: 2000, placeholder: 'Misalnya: soalnya langsung terlihat di awal',
  });
  return `<label class="mt14">Kenapa hasilnya begini?${isian}</label>`;
}

/** Kosong untuk platform yang belum tayang (server tidak memberi hasil). */
export function kartuHasil(c, k) {
  const h = c.tayang[k].hasil;
  if (!h) return '';
  const belum = h.label === 'Belum dinilai';
  const badan = belum ? `<p>${esc(h.sebab)}</p>` : rincian(h, k) + isianAlasan(c, k);
  const simpan = belum ? ''
    : tombol({ aksi: 'simpan-alasan', isi: 'Simpan alasan', kelas: 'tombol utama', data: { id: c.id, pf: k } });
  return `<section class="kartu hasilk"><header class="kepala mb10"><h2>Hasil di ${PF[k]}</h2>${capL(h.label)}</header>
    ${badan}<div class="aksi">${simpan}${tautanAturan}</div></section>`;
}

/** Angka terbaik konten asal atau turunannya, bila ada di jendela data. */
function angkaTerbaik(id) {
  const c = cariKonten(data(), id);
  if (!c) return '';
  const [terbaik] = platformKonten(c)
    .filter((k) => c.tayang[k].hasil && c.tayang[k].hasil.nilai !== null)
    .sort((a, b) => (c.tayang[b].hasil.kali ?? 0) - (c.tayang[a].hasil.kali ?? 0));
  return terbaik ? ` (${PF[terbaik]} ${tulisNilai(data().aturan.evaluasi, terbaik, c.tayang[terbaik].hasil.nilai)})` : '';
}

const tautanKonten = (x) =>
  `<a href="#konten-${esc(x.id)}">${esc([x.kode, x.tgl ? pendek(x.tgl) : ''].filter(Boolean).join(', '))}</a>${angkaTerbaik(x.id)}`;

export function jejak(c) {
  const asal = c.dari ? `<p class="kecil jejak">Dipakai ulang dari ${tautanKonten(c.dari)}</p>` : '';
  const turunan = c.ulang?.length
    ? `<p class="kecil jejak">Dipakai ulang jadi ${c.ulang.map(tautanKonten).join(', ')}</p>` : '';
  return asal + turunan;
}
