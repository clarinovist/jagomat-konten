// Halaman Iklan: daftar (kampanye, kreatif, hasil) dan detail satu iklan.
import { esc, angka, rupiah } from './util.js';
import { data, ui } from './keadaan.js';
import { cariIklan, asetIklanLengkap } from './model.js';
import { kepala, kolom, kosong, media, mediaKecil, pil, pilihan, tautanKembali, tombol, tombolAturan } from './komponen.js';
import { areaUnggah } from './berkas.js';
import { catatanTayang, hasilIklan, metaTersambung } from './sambungan.js';

export const DANA_PILIHAN = [100000, 200000, 300000];
export const LAMA_PILIHAN = [3, 5, 7];
export const DISETUJUI = 'Dana disetujui';
const pemilik = () => data().saya.peran === 'pemilik';
const teksPesan = (a) => data().kampanye.pesan?.[a.pesan_ke - 1] ?? '';

const tandaLengkap = (a) => (asetIklanLengkap(a) ? pil('Sudah', 'Lengkap') : pil('kurang', 'Perlu aset'));
function pratinjau(b, rasio, butuh) {
  return `<span class="rasio ${rasio}${b ? '' : ' belum'}">${b ? mediaKecil(b, butuh) : `Perlu ${butuh}`}</span>`;
}

function kartuPesan(k) {
  const pesan = k.pesan ?? [];
  if (!pesan.length) return '';
  const jatah = k.dana_harian ? `, ${rupiah(Math.round(k.dana_harian / pesan.length))} per hari` : '';
  const isi = pesan.map((p, i) => {
    const daftar = data().iklan.filter((a) => a.pesan_ke === i + 1)
      .map((a) => `<li class="${asetIklanLengkap(a) ? '' : 'b'}">${esc(a.judul)}${asetIklanLengkap(a) ? '' : ', aset belum lengkap'}</li>`).join('');
    return `<div><small>Pesan ${i + 1}${jatah}</small><h3>${esc(p)}</h3><ul>${daftar || '<li class="b">Belum ada kreatif</li>'}</ul></div>`;
  });
  return `<div class="pesan">${isi.join('')}</div>`;
}

/** Pilihan lama uji yang memenuhi batas paling sebentar, termasuk nilai tersimpan yang sah. */
function daftarLama(k) {
  const { lama_min: minimal } = data().aturan.iklan;
  const calon = [...LAMA_PILIHAN, ...(k.lama_hari ? [k.lama_hari] : [])].filter((n) => n >= minimal);
  return [...new Set(calon.length ? calon : [minimal])].sort((a, b) => a - b);
}

/** Hanya untuk Pemilik, selama dana belum disetujui. */
function pilihanDana(k) {
  const { batas_harian: batas } = data().aturan.iklan;
  const lain = ui().danaLain || Boolean(k.dana_harian && !DANA_PILIHAN.includes(k.dana_harian));
  const tombolDana = DANA_PILIHAN.filter((n) => n <= batas)
    .map((n) => pilihan({ aksi: 'dana', v: n, isi: rupiah(n), on: !ui().danaLain && k.dana_harian === n })).join('')
    + pilihan({ aksi: 'dana-lain', v: 'lain', isi: 'Jumlah lain', on: lain });
  const isianLain = lain
    ? `<form data-form="dana" class="mb12">${kolom({
      label: `Rupiah per hari (paling banyak ${angka(batas)})`, name: 'dana', draf: 'dana:lain',
      nilai: k.dana_harian && !DANA_PILIHAN.includes(k.dana_harian) ? k.dana_harian : '', inputmode: 'numeric', required: true,
    })}<button class="tombol salin mt8">Pakai jumlah ini</button></form>`
    : '';
  const lama = daftarLama(k).map((n) => pilihan({ aksi: 'lama', v: n, isi: `${n} hari`, on: k.lama_hari === n })).join('');
  return `<h3>Dana per hari</h3><div class="pilih mt8 mb14" data-grup="dana">${tombolDana}</div>${isianLain}
    <h3>Lama uji</h3><div class="pilih mt8" data-grup="lama">${lama}</div>`;
}

const PEMBEDA = { pesan: 'pesannya', visual: 'gambar atau videonya', judul: 'judulnya' };

function totalDana(k) {
  const lengkap = data().iklan.filter(asetIklanLengkap).length;
  const ada = k.dana_harian && k.lama_hari;
  const disetujui = k.status === DISETUJUI;
  const aksi = !pemilik() ? '<small>Hanya Pemilik yang bisa menyetujui dana.</small>'
    : disetujui ? tombol({ aksi: 'batalkan-dana', isi: 'Batalkan persetujuan' })
      : tombol({ aksi: 'setujui-dana', isi: 'Setujui dana', kelas: 'tombol utama', mati: !ada });
  return `<div class="total"><div><small>${disetujui ? 'Dana yang disetujui' : 'Paling banyak terpakai'}</small>
    <div class="angka">${ada ? rupiah(k.dana_harian * k.lama_hari) : '-'}</div>
    <small>${ada ? `${rupiah(k.dana_harian)} x ${k.lama_hari} hari` : 'Pilih dana dan lama uji'}, ${lengkap} dari ${data().iklan.length} kreatif lengkap</small></div>${aksi}</div>`;
}

function kartuKampanye() {
  const k = data().kampanye;
  const bisaPilih = pemilik() && k.status !== DISETUJUI;
  return `<section class="kartu kampanye"><div class="kepala rapat"><div><h2>${esc(k.nama || 'Kampanye')}</h2>
    <small>${esc(k.tujuan || '')}</small></div>${pil(k.status === DISETUJUI ? 'Sudah' : 'kurang', esc(k.status))}</div>
    <p class="mt12"><b>${catatanTayang()}</b></p>${kartuPesan(k)}
    <small>Uji ini membedakan ${PEMBEDA[data().aturan.iklan.pembeda]} saja, yang lain dibuat sama.</small>
    <div class="aksi">${tombol({ aksi: 'kampanye-ubah', isi: 'Ubah kampanye', kelas: 'tombol salin' })}</div>
    ${bisaPilih ? `<div class="mt18">${pilihanDana(k)}</div>` : ''}${totalDana(k)}</section>`;
}

function daftarKreatif() {
  const isi = data().iklan
    .map((a) => `<button type="button" data-aksi="buka-iklan" data-v="${esc(a.id)}"><span class="duo">
      ${pratinjau(a.berkas?.feed, 'r45', '4:5')}${pratinjau(a.berkas?.tegak, 'r916', '9:16')}</span><b>${esc(a.judul)}</b>
      <small>${esc(a.format)}, pesan ${esc(a.pesan_ke)}</small>${tandaLengkap(a)}</button>`)
    .join('');
  return `<section class="kartu kampanye"><div class="kepala rapat"><div><h2>Kreatif</h2><small>Setiap iklan butuh dua ukuran dan empat teks</small></div>
    ${tombol({ aksi: 'iklan-baru', isi: 'Tambah iklan' })}</div>${isi ? `<div class="kreatif">${isi}</div>` : `<div class="mt14">${kosong('Belum ada iklan', 'Tambahkan kreatif pertama.')}</div>`}</section>`;
}

function hasil() {
  const { target_biaya: target, tinjau_biaya: tinjau } = data().aturan.iklan;
  return `<section class="kartu"><h2>${metaTersambung() ? 'Hasil 30 hari terakhir' : 'Hasil'}</h2>
    <small>Target biaya per akun baru ${rupiah(target)}. Ditinjau bila terpakai ${rupiah(tinjau)} tanpa hasil.</small>
    <div class="mt12">${hasilIklan()}</div></section>`;
}

function slot(a, nama, judul, rasio, butuh) {
  const b = a.berkas?.[nama];
  const hapus = b ? tombol({ aksi: 'hapus-berkas', isi: 'Hapus', kelas: 'tombol hapus-kecil mt8', data: { v: b.id, nama: b.nama } }) : '';
  const unduh = b ? tombol({ aksi: 'unduh', isi: 'Unduh', kelas: 'tombol hapus-kecil mt8', data: { v: b.id } }) : '';
  return `<div><h3>${judul}</h3><span class="rasio ${rasio}${b ? '' : ' belum'}">${b ? media(b, `${judul} ${a.judul}`) : `Perlu ${butuh}`}</span>
    ${unduh} ${hapus}${areaUnggah({ tujuan: { jenis: 'iklan', ref: a.id, slot: nama }, label: b ? 'Ganti' : 'Unggah' })}</div>`;
}

const TEKS = [['teks', 'Teks utama'], ['judul_iklan', 'Judul iklan'], ['tombol', 'Tombol'], ['link', 'Link tujuan']];

function kartuTeks(a) {
  const blok = TEKS.map(([k, judul]) => `<div class="blok"><header><h3>${judul}</h3>
    ${tombol({ aksi: 'salin-iklan', isi: 'Salin', kelas: 'tombol salin', data: { v: k, id: a.id } })}</header><p>${esc(a[k] || 'Belum diisi.')}</p></div>`);
  return `<section class="kartu">${blok.join('')}<div class="aksi">
    ${tombol({ aksi: 'ubah-iklan', isi: 'Ubah iklan', data: { v: a.id } })}
    ${tombol({ aksi: 'hapus-iklan', isi: 'Hapus iklan', kelas: 'tombol bahaya', data: { v: a.id } })}</div></section>`;
}

function detail(a) {
  return `${tautanKembali('iklan', 'Kembali ke iklan')}
    <div class="kepala mt12"><div><h1>${esc(a.judul)}</h1>${teksPesan(a) ? `<p>Pesan: ${esc(teksPesan(a))}</p>` : ''}</div>
    <div class="pilih tengah">${pil('', esc(a.format))}${tandaLengkap(a)}</div></div>
    <div class="detail"><section class="kartu"><h2>Aset yang harus diunggah</h2><div class="slot">
    ${slot(a, 'feed', 'Feed, 4:5', 'r45', '4:5')}${slot(a, 'tegak', 'Story dan Reels, 9:16', 'r916', '9:16')}</div></section>${kartuTeks(a)}</div>`;
}

export function tampilIklan(id) {
  const a = id === undefined ? null : cariIklan(data(), id);
  if (a) return detail(a);
  const sub = 'Claude menyiapkan kampanye, Pemilik menyetujui dananya';
  return kepala('Iklan Meta', sub, tombolAturan('iklan')) + kartuKampanye() + daftarKreatif() + hasil();
}
