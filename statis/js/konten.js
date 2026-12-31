// Halaman detail satu konten.
import { PF, TAYANG, STATUS, JENIS_BERKAS, esc, panjang, pendek, geserHari, bolehLink } from './util.js';
import { data, baca, ui, nilaiDraf } from './keadaan.js';
import {
  cariKonten, platformKonten, bolehPlatform, statusKonten, berkasPlatform, punyaBerkasSendiri, teksPlatform,
  pernahTayang,
} from './model.js';
import { tulisNilai, ukuranAktif } from './ukuran.js';
import { kartuCek } from './cek.js';
import {
  areaTeks, capL, kolom, kosong, lg, pilBentuk, pilKonten, pilihan, tautanKembali, tombol,
} from './komponen.js';
import { kartuHasil, jejak } from './konten-hasil.js';
import { sedangMundur } from './jendela.js';
import { galeri, tombolUnduh, areaUnggah } from './berkas.js';
import { daftarAngka, formInsight } from './insight.js';
import { tampilJadwal } from './jadwal.js';

const sedangUbah = (c, bidang) => ui().ubah === `konten:${c.id}:${bidang}`;
const tombolUbah = (c, bidang) =>
  tombol({ aksi: 'ubah', isi: 'Ubah', kelas: 'tombol salin', data: { v: `konten:${c.id}:${bidang}` } });
export const drafTeks = (id, pf, bidang) => `konten:${id}:${pf}:${bidang}`;

function tombolSimpan(c, k, bidang) {
  const buat = (v, isi, kelas) =>
    tombol({ aksi: 'simpan-teks', isi, kelas, data: { v, id: c.id, pf: k, bidang } });
  const khusus = (bidang === 'caption' || bidang === 'pin') && platformKonten(c).length > 1;
  const simpan = khusus
    ? buat('semua', 'Simpan untuk semua', 'tombol utama') + buat('satu', `Khusus ${PF[k]}`, 'tombol')
    : buat('semua', 'Simpan', 'tombol utama');
  return `<div class="aksi">${simpan}${tombol({ aksi: 'batal-ubah', isi: 'Batal', data: { v: drafTeks(c.id, k, bidang) } })}</div>`;
}

const LABEL = { caption: 'Caption', pin: 'Komentar pin', tags: 'Hashtag', catatan: 'Catatan' };

function blokTeks(c, k, bidang) {
  const teks = bidang === 'caption' || bidang === 'pin' ? teksPlatform(c, k, bidang) : c[bidang] ?? '';
  const edit = sedangUbah(c, bidang);
  const salin = bidang === 'catatan' || !teks ? ''
    : tombol({ aksi: 'salin-konten', isi: 'Salin', kelas: 'tombol salin', data: { id: c.id, pf: k, bidang } });
  const banyak = (bidang === 'caption' || bidang === 'pin') && platformKonten(c).length > 1 && !edit;
  const ket = banyak ? `<small>${c.tayang[k][bidang] ? `Khusus ${PF[k]}` : 'Sama untuk semua platform'}</small>` : '';
  const isi = edit
    ? areaTeks({ label: LABEL[bidang], draf: drafTeks(c.id, k, bidang), nilai: teks, id: 'teks-ubah' }) + tombolSimpan(c, k, bidang)
    : `<p data-teks="${bidang}"${teks ? '' : ' class="hampa"'}>${esc(teks || 'Belum diisi.')}</p>`;
  return `<div class="blok"><header><h3>${LABEL[bidang]}</h3><span class="pilih">${edit ? '' : tombolUbah(c, bidang)}${salin}</span></header>
    ${isi}${ket}</div>`;
}

function kepalaKonten(c) {
  const judul = sedangUbah(c, 'judul')
    ? `${kolom({ label: 'Judul', draf: drafTeks(c.id, 'ig', 'judul'), nilai: c.judul, id: 'teks-ubah' })}${tombolSimpan(c, 'ig', 'judul')}`
    : `<h1>${esc(c.judul)}</h1>`;
  const kapan = c.tgl ? `${panjang(c.tgl)} pukul ${esc(c.jam)}` : 'Belum dijadwalkan';
  const waktu = c.kelompok ? `${kapan}, ${esc(c.kelompok)}` : kapan;
  const ubahJudul = sedangUbah(c, 'judul') ? '' : tombol({
    aksi: 'ubah', isi: 'Ubah judul', kelas: 'tombol salin', data: { v: `konten:${c.id}:judul` },
  });
  const jadwal = tombol({ aksi: 'ubah-jadwal', isi: 'Ubah jadwal', kelas: 'tombol salin', data: { v: c.id } });
  return `<div class="kepala mt12"><div>${judul}<p>${waktu}</p><div class="pilih mt8">${pilBentuk(c.bentuk)}${pilKonten(c)}</div>${jejak(c)}</div>
    <div class="pilih tengah">${ubahJudul}${jadwal}${tombolUlangArsip(c)}</div></div>`;
}

/** Yang sudah tayang bisa dipakai ulang; yang belum bisa diarsipkan. */
const tombolUlangArsip = (c) => (pernahTayang(statusKonten(c))
  ? tombol({ aksi: 'pakai-ulang', isi: 'Pakai ulang', kelas: 'tombol salin', data: { v: c.id } })
  : tombol({ aksi: 'arsip', isi: 'Arsipkan', kelas: 'tombol salin', data: { v: c.id } }));

function tabPlatform(c, k) {
  const urut = (daftar) => Object.keys(PF).filter((x) => daftar.includes(x));
  const daftar = [...new Set([...urut(platformKonten(c)), ...urut(bolehPlatform(c.bentuk))])];
  const menang = (x) => (c.tayang[x].hasil?.label === 'Winning' ? capL('Winning') : '');
  const tab = daftar.map((x) => (c.tayang[x]
    ? tombol({ aksi: 'tab-pf', isi: lg(x) + PF[x] + menang(x), kelas: '', data: { v: x }, tekan: x === k })
    : tombol({ aksi: 'tambah-pf', isi: `${lg(x)}Tambah ke ${PF[x]}`, kelas: 'tambah', data: { v: x, id: c.id } })));
  return `<div class="tabs" role="group" aria-label="Platform">${tab.join('')}</div>`;
}

function kartuBerkas(c, k) {
  const berkas = berkasPlatform(c, k);
  const sendiri = punyaBerkasSendiri(c, k);
  const kunciKhusus = `${c.id}:${k}`;
  const khusus = sendiri || Boolean(ui().khusus[kunciKhusus]);
  const pilihKhusus = sendiri || platformKonten(c).length < 2 ? '' : `<div class="pilih mt12">${pilihan({
    aksi: 'berkas-khusus', v: kunciKhusus, isi: `Pakai berkas khusus untuk ${PF[k]}`, on: khusus,
  })}</div>`;
  const asal = sendiri ? `Berkas khusus ${PF[k]}.` : 'Berkas ini dipakai semua platform yang tidak punya berkas khusus.';
  return `<section class="kartu"><header class="kepala mb12"><h2>Berkas</h2><span class="pil">${JENIS_BERKAS[c.bentuk]?.[k] ?? ''}</span></header>
    ${berkas.length ? galeri(berkas, `Berkas ${c.judul}`) : kosong('Belum ada berkas', 'Unggah di bawah ini')}
    ${berkas.length ? `<p class="kecil">${asal}</p>` : ''}${tombolUnduh(berkas)}${pilihKhusus}
    ${areaUnggah({
    tujuan: { jenis: 'konten', ref: c.id, ...(khusus && { pf: k }) },
    label: 'Unggah gambar atau video',
    ket: khusus ? `Masuk ke berkas khusus ${PF[k]}` : 'Langsung tampil di sini',
  })}</section>`;
}

function kartuStatus(c, k) {
  const q = c.tayang[k];
  const status = STATUS.map((s) => pilihan({ aksi: 'status', v: s, isi: s, on: s === q.status, data: { id: c.id, pf: k } })).join('');
  const semua = platformKonten(c).length > 1 && statusKonten(c) !== TAYANG
    ? `<div class="aksi">${tombol({ aksi: 'semua-tayang', isi: 'Tandai semua platform sudah tayang', data: { id: c.id } })}</div>`
    : '';
  const draf = `link:${c.id}:${k}`;
  const tautan = bolehLink(q.link) && nilaiDraf(draf, q.link) === q.link
    ? `<a class="kembali" href="${esc(q.link)}" target="_blank" rel="noopener noreferrer">Buka postingan</a>` : '';
  const lepas = q.status !== TAYANG && platformKonten(c).length > 1
    ? `<div class="aksi">${tombol({ aksi: 'lepas-pf', isi: `Lepas dari ${PF[k]}`, kelas: 'tombol salin bahaya', data: { v: k, id: c.id } })}</div>` : '';
  return `<section class="kartu"><h2>Status di ${PF[k]}</h2><div class="pilih mt14 mb14" data-grup="status">${status}</div>
    ${kolom({ label: 'Link tayang', jenis: 'url', draf, nilai: q.link, placeholder: 'Tempel link setelah diposting', 'data-ganti': 'link-konten', 'data-id': c.id, 'data-pf': k })}
    ${tautan}${semua}${lepas}</section>`;
}

const SUMBER_OTOMATIS = { ig: 'instagram', yt: 'youtube' };

function ketOtomatis(k) {
  if (!SUMBER_OTOMATIS[k]) return 'Angka TikTok diisi manual.';
  return data().sambungan?.[SUMBER_OTOMATIS[k]]
    ? 'Angka dari API terisi sendiri bila link tayang sudah ditempel.'
    : 'Nanti terisi otomatis setelah API tersambung.';
}

function ketInsight(c, k) {
  if (Object.keys(c.tayang[k].insight_api ?? {}).length) return '';
  const { baca_hari: hari } = data().aturan.evaluasi;
  const kapan = c.tgl ? `Isi pada ${pendek(geserHari(c.tgl, hari))}, hari ke-${hari} setelah tayang.` : 'Diisi tim setelah tayang.';
  return `${kapan} ${ketOtomatis(k)}`;
}

function kartuInsight(c, k) {
  if (c.tayang[k].status !== TAYANG) {
    return `<section class="kartu"><h2>Insight ${PF[k]}</h2><p class="kecil mt8">Angkanya diisi setelah status di ${PF[k]} menjadi Sudah tayang.</p>${daftarAngka(k, c.tayang[k].insight)}</section>`;
  }
  const aturan = data().aturan.evaluasi;
  const n = c.tayang[k].hasil?.nilai ?? null;
  return formInsight({
    jenis: 'konten', ref: c.id, pf: k, nilai: c.tayang[k].insight, otomatis: c.tayang[k].insight_api, judul: `Insight ${PF[k]}`, ket: ketInsight(c, k),
    tambahan: n === null ? '' : `<p class="mb14"><b>${tulisNilai(aturan, k, n)}</b> ${ukuranAktif(aturan, k).nama.toLowerCase()}</p>`,
  });
}

export function platformDipilih(c) {
  const daftar = platformKonten(c);
  return daftar.includes(ui().pf) ? ui().pf : daftar[0];
}

const kembali = () => (baca().pustaka.asal
  ? tautanKembali('bank', 'Kembali ke Pustaka') : tautanKembali('jadwal', 'Kembali ke jadwal'));

/** Konten yang tidak ada di jendela data: sedang dicari, diarsipkan, atau memang tidak ada. */
function takAda(id) {
  const luar = baca().luar[id];
  if (luar?.status === 'memuat' || (luar?.status === 'ada' && sedangMundur())) {
    return '<p class="kecil" role="status">Memuat konten...</p>';
  }
  if (luar?.status !== 'arsip') return tampilJadwal();
  const balik = tombol({ aksi: 'kembalikan', isi: 'Kembalikan', kelas: 'tombol utama', data: { v: id } });
  return `${kembali()}<div class="mt12">${kosong('Konten ini diarsipkan', `<p class="mb12">Kembalikan untuk membukanya lagi.</p>${balik}`)}</div>`;
}

export function tampilKonten(id) {
  const c = cariKonten(data(), id);
  if (!c) return takAda(id);
  const k = platformDipilih(c);
  const kanan = k
    ? `${kartuHasil(c, k)}${kartuStatus(c, k)}${c.tayang[k].status === TAYANG ? '' : kartuCek(c, k)}${kartuInsight(c, k)}`
    : '';
  const teks = k ? `<section class="kartu">${['caption', 'pin', 'tags'].map((b) => blokTeks(c, k, b)).join('')}</section>` : '';
  const catatan = `<section class="kartu">${blokTeks(c, k ?? 'ig', 'catatan')}</section>`;
  return `${kembali()}${kepalaKonten(c)}${tabPlatform(c, k)}<div class="detail">
    <div class="stack-kiri">${k ? kartuBerkas(c, k) : ''}${teks}</div>
    <div class="stack-kiri">${kanan}${catatan}</div></div>`;
}
