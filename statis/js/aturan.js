// Halaman Aturan satu fitur (#aturan-FITUR): satu aturan satu baris, pilihannya terbuka saat ditekan.
import { BENTUK, HARI, HARI_SINGKAT, esc, tanggalPenuh, tanggalDari } from './util.js';
import { data, ui, baca } from './keadaan.js';
import { bolehPlatform } from './model.js';
import { areaTeks, kepala, lg, pilihan, tautanKembali, tombol } from './komponen.js';
import { SKEMA } from './aturan-skema.js';
import {
  awalanDraf, kunciDraf, kunciTambah, kini, teksKolom, banyakBeda, jumlahUbah, isianJalur, tertulis,
} from './aturan-draf.js';

const keterangan = (t) => (t ? `<small>${t}</small>` : '');
const nama = (jalur) => jalur.replaceAll('.', '-');
const kelasUbah = (fitur, x) => (banyakBeda(fitur, x) ? ' class="diubah"' : '');
export const teksUbahan = (n) => `${n} perubahan belum disimpan`;

const ketik = ({ jalur, label, nilai, kunci, ph = '', lain = '' }) =>
  `<input type="text" name="${nama(jalur)}" aria-label="${label}" placeholder="${ph}" data-draf="${kunci}" data-ketik="aturan"${lain} value="${esc(nilai)}">`;
const kolomIsian = (fitur, x) => ketik({
  jalur: x.jalur, label: x.label, nilai: teksKolom(fitur, x), kunci: kunciDraf(fitur, x.jalur), ph: x.ph,
  lain: x.jenis === 'angka' ? ' inputmode="numeric"' : '',
});

/** Pilihan tombol; nilai tersimpan di luar pilihan tetap ditampilkan. */
function opsiLengkap(fitur, x) {
  const lain = [data().aturan[fitur][x.jalur], kini(fitur, x.jalur)]
    .filter((v) => v !== undefined && !x.opsi.some(([o]) => String(o) === String(v)));
  return [...x.opsi, ...[...new Set(lain)].map((v) => [v, esc(x.sebut(v))])];
}

function isiButir(fitur, x) {
  if (x.jenis === 'baris') {
    return areaTeks({ label: x.label, name: nama(x.jalur), draf: kunciDraf(fitur, x.jalur), nilai: teksKolom(fitur, x), 'data-ketik': 'aturan' });
  }
  if (x.jenis !== 'pilih') return kolomIsian(fitur, x);
  const nilai = String(kini(fitur, x.jalur));
  return `<div class="pilih" role="group" aria-label="${x.label}">${opsiLengkap(fitur, x).map(([v, isi]) =>
    pilihan({ aksi: 'aturan-pilih', v, isi, on: nilai === String(v), data: { jalur: x.jalur } })).join('')}</div>`;
}

const PANAH = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';

function butir(fitur, x, mati) {
  const nilai = tertulis(fitur, x);
  const isi = `<span${kelasUbah(fitur, x)}>${x.label}</span><span class="nilai${nilai === '' ? ' belum' : ''}">${nilai === '' ? 'Belum diisi' : esc(nilai)}</span>`;
  if (mati) return `<div class="butir"><div class="butir-kepala">${isi}</div></div>`;
  const buka = ui().bukaAturan === x.jalur;
  return `<div class="butir${buka ? ' buka' : ''}"><button type="button" class="butir-kepala" data-aksi="aturan-buka" data-jalur="${x.jalur}" aria-expanded="${buka}">${isi}${PANAH}</button>
    ${buka ? `<div class="butir-isi">${isiButir(fitur, x)}${keterangan(x.t)}</div>` : ''}</div>`;
}

const tombolSaklar = ({ aksi, jalur, v, label, nyala }) =>
  `<button type="button" class="saklar" role="switch" data-aksi="${aksi}" data-jalur="${jalur}"${v === undefined ? '' : ` data-v="${v}"`} aria-checked="${nyala}" aria-label="${label}"><i></i></button>`;

const saklar = (fitur, x) => `<div class="butir-saklar"><span${kelasUbah(fitur, x)}>${x.label}${keterangan(x.t)}</span>
  ${tombolSaklar({ aksi: 'aturan-saklar', jalur: x.jalur, label: x.label, nyala: Boolean(kini(fitur, x.jalur)) })}</div>`;

function keping(fitur, x) {
  const butirnya = kini(fitur, x.jalur).map((k) => `<span>${esc(k)}<button type="button" data-aksi="aturan-hapus" data-jalur="${x.jalur}" data-v="${esc(k)}" aria-label="Hapus ${esc(k)}">&times;</button></span>`);
  const kunci = kunciTambah(fitur, x.jalur);
  const isian = ketik({
    jalur: `${x.jalur}-baru`, label: x.ph, nilai: baca().draf[kunci] ?? '', kunci, ph: x.ph, lain: ` data-enter="aturan-tambah" data-jalur="${x.jalur}"`,
  });
  return `${x.t ? `<div class="label-keping"><span${kelasUbah(fitur, x)}>${x.label}</span>${keterangan(x.t)}</div>` : ''}
    <div class="keping" role="group" aria-label="${x.label}">${butirnya.join('')}<div>${isian}${tombol({ aksi: 'aturan-tambah', isi: 'Tambah', kelas: 'tambah', data: { jalur: x.jalur } })}</div></div>`;
}

function tabelBentuk(fitur) {
  const kolom = (jalur) => kolomIsian(fitur, isianJalur(fitur, jalur));
  const baris = Object.entries(BENTUK).map(([j, namaBentuk]) => {
    const jalur = `bentuk.${j}.hari`;
    const dipilih = kini(fitur, jalur);
    const hari = HARI_SINGKAT.map((h, i) => `<button type="button" data-aksi="aturan-banyak" data-jalur="${jalur}" data-v="${i}" aria-pressed="${dipilih.includes(i)}" aria-label="${HARI[i]}">${h}</button>`);
    const platform = j === 'soal' ? ['yt'] : bolehPlatform(j);
    return `<div class="tabel-bentuk"><b>${namaBentuk}<span class="logos">${platform.map(lg).join('')}</span></b>${kolom(`bentuk.${j}.jam`)}
      <div class="tujuh" role="group" aria-label="Hari tayang ${namaBentuk}">${hari.join('')}</div><div class="hashtag">${kolom(`bentuk.${j}.tags`)}</div></div>`;
  });
  return `<div class="tabel-bentuk judul-kolom" aria-hidden="true"><span></span><span>Jam</span><span>Hari</span><span>Hashtag</span></div>${baris.join('')}`;
}

function tabelTema(fitur) {
  const nyala = kini(fitur, 'hari');
  const baris = HARI.map((h, i) => {
    const isian = (kunci, label) => {
      const jalur = `tema.${i}.${kunci}`;
      const nilai = baca().draf[kunciDraf(fitur, jalur)] ?? data().aturan[fitur].tema[i][kunci];
      return ketik({ jalur, label: `${label} ${h}`, nilai, kunci: kunciDraf(fitur, jalur) });
    };
    return `<div class="tabel-tema${nyala.includes(i) ? '' : ' mati'}">${tombolSaklar({ aksi: 'aturan-banyak', jalur: 'hari', v: i, label: `Story ${h}`, nyala: nyala.includes(i) })}
      <b>${h}</b>${isian('tema', 'Tema')}${isian('catatan', 'Yang dilakukan')}</div>`;
  });
  return `<div class="tabel-tema judul-kolom" aria-hidden="true"><span></span><span>Hari</span><span>Tema</span><span>Yang dilakukan</span></div>${baris.join('')}`;
}

const PEMBUAT = { tabelBentuk, tabelTema, saklar, keping };
const bidang = (fitur, x, mati) => (PEMBUAT[x.jenis] ?? butir)(fitur, x, mati);

function bagian(fitur, b) {
  const mati = Boolean(b.pemilik) && data().saya.peran !== 'pemilik';
  return `<section class="bagian-aturan${b.penuh ? ' penuh' : ''}"><div><h2>${b.h}</h2>${keterangan(b.t)}</div>
    <div>${b.isi.map((x) => bidang(fitur, x, mati)).join('')}</div></section>`;
}

function terakhirDiubah(fitur) {
  const ubah = data().aturan_diubah?.[fitur];
  if (!ubah) return 'Masih memakai isi bawaan.';
  const tgl = tanggalDari(ubah.kapan);
  return `Terakhir diubah ${esc(ubah.oleh)}${tgl ? `, ${tanggalPenuh(tgl)}` : ''}.`;
}

export function tampilAturan(fitur) {
  const s = SKEMA[fitur];
  const n = jumlahUbah(fitur);
  const bawaan = tombol({ aksi: 'aturan-bawaan', isi: 'Kembalikan bawaan', kelas: 'tombol salin', data: { v: fitur } });
  return `${tautanKembali(s.balik, `Kembali ke ${s.nama}`)}
    <form class="fatur" data-form="aturan" data-fitur="${fitur}" data-awalan-draf="${awalanDraf(fitur)}" novalidate>
    ${kepala(s.judul, `Tekan satu baris untuk mengubahnya. ${terakhirDiubah(fitur)}`, bawaan)}
    <div class="panel-aturan">${s.bagian.map((b) => bagian(fitur, b)).join('')}</div>
    <div class="bilah-simpan" role="status"${n ? '' : ' hidden'}><span>${teksUbahan(n)}</span>
    <div class="pilih">${tombol({ aksi: 'aturan-batal', isi: 'Batalkan', data: { v: fitur } })}<button class="tombol utama">Simpan aturan</button></div></div></form>`;
}
