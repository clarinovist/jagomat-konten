// Lebar sempit (500 dan 360): tidak ada luapan ke samping dan sasaran sentuh minimal 44px.
// Server menolak dibingkai (frame-ancestors 'none'), jadi dipakai viewport 360, bukan iframe.
// UJI_FOTO=folder untuk menyimpan tangkapan layar.
import path from 'node:path';
import { mulai, masuk, cek, rekap } from './pengemudi.mjs';
import { geser, pembantu } from './semai.mjs';

const FOTO = process.env.UJI_FOTO;
const PERIKSA = (lebar) => `(()=>{
  const luar = [...document.querySelectorAll('#isi *, nav *, dialog[open] *')]
    .filter((e) => e.getBoundingClientRect().right > ${lebar} + 1 && !e.closest('.gulir, .baris-story, .minggu-story, svg'))
    .slice(0, 4).map((e) => e.tagName + '.' + e.className);
  const kecil = [...document.querySelectorAll('button, a.tombol, a.kembali, .jejak a, nav a, input:not([type=file]):not([hidden]), textarea')]
    .filter((e) => e.getClientRects().length && !e.disabled)
    .map((e) => ({ e, k: e.getBoundingClientRect() }))
    .filter(({ k }) => k.width && (k.height < 43.5 || k.width < 38))
    .slice(0, 5).map(({ e, k }) => \`\${e.tagName}.\${e.className} "\${(e.textContent || e.name).trim().slice(0, 20)}" \${Math.round(k.width)}x\${Math.round(k.height)}\`);
  return { gulir: document.documentElement.scrollWidth, luar, kecil };
})()`;

const h = await mulai();
const panjang = 'Judul yang sangat panjang sekali supaya terlihat apakah tata letaknya tahan diuji di layar sempit';

async function semai() {
  const d = await h.api('GET', '/api/semua');
  const tayang = d.konten[0];
  await h.api('PUT', `/api/konten/${tayang.id}/tayang/ig`, { status: 'Sudah tayang' });
  await h.api('PUT', '/api/insight', { jenis: 'konten', ref: tayang.id, platform: 'ig', nilai: { reach: 123456, view: 234567, like: 3456, simpan: 9000, bagi: 800 } });
  await h.api('PATCH', `/api/konten/${tayang.id}`, { tgl: d.hari_ini });
  await h.api('PATCH', `/api/konten/${d.konten[1].id}`, { judul: panjang, tgl: d.hari_ini });
  for (const [platform, jumlah] of [['ig', 1234567], ['tt', 98765], ['yt', 4321]]) {
    await h.api('PUT', '/api/pengikut', { platform, tgl: d.hari_ini, jumlah });
  }
  await h.api('PATCH', '/api/aturan/home', { target: { ig: 2000000 }, profil: { ig: 'https://instagram.com/contoh' } });
  await h.api('POST', '/api/bank', { jenis: 'ide', judul: panjang, kelompok: 'Guru menjawab' });
  await h.api('POST', '/api/evaluasi', { dari: d.hari_ini, sampai: d.hari_ini, kelompok: 'ig', konten_id: tayang.id, alasan: panjang, ide: panjang });
  return h.api('GET', '/api/semua');
}

/** Konten berlabel, jejak pakai ulang, dan cukup ide supaya kaki daftar muncul. */
async function semaiPustaka(kini) {
  const p = pembantu(h);
  const buat = async (judul, mundur, bagi) => {
    const c = await p.buat({ judul, tgl: geser(kini, -mundur), kelompok: 'Soal tebak', platform: ['ig', 'tt'] });
    await p.tayangkan(c.id, 'ig', bagi, panjang);
    return c;
  };
  const menang = await buat(`Menang. ${panjang}`, 9, 200);
  await buat('Pembanding satu', 10, 20);
  await buat('Pembanding dua', 11, 20);
  await p.wajib(h.api('POST', `/api/konten/${menang.id}/ulang`, { tgl: geser(kini, 2), judul: 'Ulangan' }), 'ulang');
  for (let i = 0; i < 14; i += 1) await p.wajib(h.api('POST', '/api/bank', { jenis: 'ide', judul: `Ide ${i}` }), 'ide');
  const d = await p.semua();
  return { menang, ulangan: d.konten.find((c) => c.judul === 'Ulangan') };
}

async function jelajahPustaka(lebar, { menang, ulangan }) {
  for (const [nama, rute] of [['hasil-winning', `konten-${menang.id}`], ['jejak-asal', `konten-${ulangan.id}`], ['evaluasi-kelompok', 'evaluasi']]) {
    await h.hash(rute);
    await periksa(lebar, nama);
  }
  await h.hash('bank');
  await h.klik('[data-aksi="tab-bank"][data-v="ide"]');
  await periksa(lebar, 'bank-banyak');
  await h.klik('[data-aksi="tab-bank"][data-v="pustaka"]', 900);
  await periksa(lebar, 'pustaka-kartu');
  await h.klik('[data-aksi="pst-buka"]');
  await periksa(lebar, 'pustaka-saring');
  await h.klik('[data-aksi="pst"][data-bidang="th"]:not([data-v=""])', 900);
  await periksa(lebar, 'pustaka-bulan');
  await h.klik('[data-aksi="pst-hapus"]', 900);
  await h.klik('[data-aksi="pst-buka"]');
  await h.klik('[data-aksi="pst"][data-v="daftar"]', 600);
  await periksa(lebar, 'pustaka-daftar');
  await h.klik('[data-aksi="pst"][data-v="kartu"]');
  await h.klik(`#pisi [data-aksi="pakai-ulang"][data-v="${menang.id}"]`);
  await h.klik(`#dlg [data-aksi="f-tgl"]:not([data-v=""]):not([disabled])`);
  await periksa(lebar, 'dialog-ulang');
  await h.klik('#dlg [data-aksi="dialog-tutup"]');
}

async function periksa(lebar, nama) {
  const r = await h.nilai(PERIKSA(lebar));
  cek(`${lebar} ${nama} tidak meluap`, r.gulir <= lebar && !r.luar.length, JSON.stringify(r));
  cek(`${lebar} ${nama} sasaran sentuh`, !r.kecil.length, r.kecil.join(' | '));
  if (FOTO) await h.foto(path.join(FOTO, `${lebar}-${nama}.png`));
}

async function jelajah(lebar, d) {
  await h.ukuran(lebar, 800);
  const rute = ['home', 'jadwal', 'iklan', 'evaluasi', 'bank', 'pengaturan', 'aturan-home', 'aturan-jadwal', 'aturan-story',
    'aturan-evaluasi', 'aturan-bank', 'aturan-iklan', `konten-${d.konten[0].id}`, `konten-${d.konten[1].id}`,
    `story-${d.hari_ini}`, `iklan-${d.iklan[0].id}`];
  for (const r of rute) {
    await h.hash(r);
    await periksa(lebar, r);
  }
  await h.hash('home');
  await h.klik('[data-aksi="rentang"][data-v="atur"]');
  await periksa(lebar, 'rentang-pilih-tanggal');
  await h.klik('[data-aksi="rentang"][data-v="30"]');
  await h.hash('jadwal');
  await h.klik('[data-aksi="jadwal-baru"]');
  await periksa(lebar, 'dialog-jadwal');
  await h.klik('#dlg [data-aksi="dialog-tutup"]');
  await h.hash('pengaturan');
  await h.klik('[data-aksi="tab-atur"][data-v="tim"]', 900);
  await periksa(lebar, 'hak-akses');
  await h.klik('[data-aksi="tab-atur"][data-v="saya"]');
}

try {
  await h.ukuran(1360, 900);
  await h.buka();
  await masuk(h);
  const d = await semai();
  const lain = await semaiPustaka(d.hari_ini);
  await h.segar();
  for (const lebar of [500, 360]) {
    await jelajah(lebar, d);
    await jelajahPustaka(lebar, lain);
  }
  if (FOTO) {
    await h.ukuran(1360, 900);
    for (const r of ['home', 'jadwal', 'evaluasi', 'aturan-jadwal', `konten-${d.konten[1].id}`, 'bank', 'iklan']) {
      await h.hash(r);
      await h.foto(path.join(FOTO, `1360-${r}.png`));
    }
    await h.hash(`konten-${lain.menang.id}`);
    await h.foto(path.join(FOTO, '1360-hasil.png'));
    await h.hash('bank');
    await h.klik('[data-aksi="tab-bank"][data-v="pustaka"]', 900);
    await h.foto(path.join(FOTO, '1360-pustaka.png'));
  }
  rekap(h.catatan);
} finally {
  await h.selesai();
}
