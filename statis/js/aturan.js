// Halaman Aturan satu fitur (#aturan-FITUR).
import { HARI, esc, tanggalPenuh, tanggalDari } from './util.js';
import { data, baca, nilaiDraf } from './keadaan.js';
import { kepala, kolom, areaTeks, pilihan, tautanKembali, tombol } from './komponen.js';
import { SKEMA } from './aturan-skema.js';
import { ambil, keKolom } from './aturan-nilai.js';

export const awalanDraf = (fitur) => `aturan:${fitur}:`;
export const kunciDraf = (fitur, jalur) => awalanDraf(fitur) + jalur;
/** Nilai yang sedang tampil: draf bila sudah disentuh, kalau tidak yang tersimpan. */
export function kini(fitur, jalur) {
  const kunci = kunciDraf(fitur, jalur);
  const { draf } = baca();
  return kunci in draf ? draf[kunci] : ambil(data().aturan[fitur], jalur);
}

const keterangan = (t) => (t ? `<small>${t}</small>` : '');
const nama = (x) => x.jalur.replaceAll('.', '-');

function isianKetik(fitur, x, mati) {
  const sama = {
    label: x.label, name: nama(x), draf: kunciDraf(fitur, x.jalur),
    nilai: keKolom(x, ambil(data().aturan[fitur], x.jalur)), disabled: mati,
  };
  if (x.jenis === 'area') return `<label>${x.label}${areaTeks({ ...sama, class: x.pisah === 'koma' ? 'pendek' : 'sedang' })}</label>`;
  return kolom({ ...sama, placeholder: x.ph, ...(x.jenis === 'angka' && { inputmode: 'numeric' }) });
}

/** Pilihan tombol; nilai tersimpan di luar pilihan tetap ditampilkan. */
function opsiLengkap(fitur, x) {
  if (x.jenis === 'banyak') return x.opsi;
  const lain = [ambil(data().aturan[fitur], x.jalur), kini(fitur, x.jalur)]
    .filter((v) => !x.opsi.some(([o]) => String(o) === String(v)));
  return [...x.opsi, ...[...new Set(lain)].map((v) => [v, esc(x.sebut(v))])];
}

function grupTombol(fitur, x, mati) {
  const nilai = kini(fitur, x.jalur);
  const ditekan = (v) => (x.jenis === 'banyak' ? nilai.includes(v) : String(nilai) === String(v));
  const tombolnya = opsiLengkap(fitur, x).map(([v, isi]) => pilihan({
    aksi: x.jenis === 'banyak' ? 'aturan-banyak' : 'aturan-pilih', v, isi, on: ditekan(v), mati, data: { jalur: x.jalur },
  })).join('');
  return `<div class="f" role="group" aria-label="${x.label}"><h3>${x.label}</h3><div class="pilih">${tombolnya}</div>${keterangan(x.t)}</div>`;
}

function saklar(fitur, x, mati) {
  const nyala = Boolean(kini(fitur, x.jalur));
  return `<div class="skl"><span><b>${x.label}</b>${keterangan(x.t)}</span>
    <button type="button" role="switch" data-aksi="aturan-saklar" data-jalur="${x.jalur}" aria-checked="${nyala}" aria-label="${x.label}"${mati ? ' disabled' : ''}><i></i></button></div>`;
}

function tabelTema(fitur, x) {
  const baris = HARI.map((h, i) => {
    const isian = (kunci, label) => {
      const jalur = `${x.jalur}.${i}.${kunci}`;
      const nilai = nilaiDraf(kunciDraf(fitur, jalur), ambil(data().aturan[fitur], jalur));
      return `<input name="${jalur.replaceAll('.', '-')}" aria-label="${label} ${h}" data-draf="${kunciDraf(fitur, jalur)}" value="${esc(nilai)}">`;
    };
    return `<b>${h}</b>${isian('tema', 'Tema')}${isian('catatan', 'Catatan')}`;
  });
  return `<div class="tema">${baris.join('')}</div>`;
}

function bidang(fitur, x, mati, polos = false) {
  if (x.jenis === 'deret') {
    return `<div class="isian ${x.kelas}">${x.isi.map((y) => bidang(fitur, y, mati, true)).join('')}</div>`;
  }
  if (x.jenis === 'tema') return tabelTema(fitur, x);
  if (x.jenis === 'saklar') return saklar(fitur, x, mati);
  if (x.jenis === 'pilih' || x.jenis === 'banyak') return grupTombol(fitur, x, mati);
  const isian = isianKetik(fitur, x, mati);
  return polos ? isian : `<div class="f">${isian}${keterangan(x.t)}</div>`;
}

function bagian(fitur, b) {
  const mati = Boolean(b.pemilik) && data().saya.peran !== 'pemilik';
  return `<section class="kartu"><h2>${b.h}</h2>${keterangan(b.t)}${b.isi.map((x) => bidang(fitur, x, mati)).join('')}
    ${mati ? '<p class="peringatan">Bagian ini hanya bisa diubah Pemilik.</p>' : ''}</section>`;
}

function terakhirDiubah(fitur) {
  const ubah = data().aturan_diubah?.[fitur];
  if (!ubah) return 'Masih memakai isi bawaan.';
  const tgl = tanggalDari(ubah.kapan);
  return `Terakhir diubah ${esc(ubah.oleh)}${tgl ? `, ${tanggalPenuh(tgl)}` : ''}.`;
}

export function tampilAturan(fitur) {
  const s = SKEMA[fitur];
  return `${tautanKembali(s.balik, `Kembali ke ${s.nama}`)}<div class="mt12">${kepala(s.judul, `Pemilik dan Tim bisa mengubah. ${terakhirDiubah(fitur)}`)}</div>
    <form class="fatur" data-form="aturan" data-fitur="${fitur}" data-awalan-draf="${awalanDraf(fitur)}" novalidate>
    ${s.bagian.map((b) => bagian(fitur, b)).join('')}<div class="aksi"><button class="tombol utama">Simpan aturan</button>
    ${tombol({ aksi: 'aturan-bawaan', isi: 'Kembalikan bawaan', data: { v: fitur } })}</div></form>`;
}
