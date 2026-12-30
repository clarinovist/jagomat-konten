// Tab Pustaka dengan sekitar 60 konten sintetis: daftar, cari, saringan, muat lagi, gulir, galat, dan jendela "sejak".
import { writeFileSync } from 'node:fs';
import path from 'node:path';
import { mulai, masuk, cek, rekap, tidur } from './pengemudi.mjs';
import { geser, pembantu } from './semai.mjs';

const PNG = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
const h = await mulai();
const p = pembantu(h);
const teksJumlah = () => h.teks('#pisi .jml p');
const pustaka = (query = '') => h.api('GET', `/api/pustaka?batas=1${query}`);
const jumlahServer = async (query) => (await pustaka(query)).jumlah;
const pilih = (bidang, v) => h.klik(`[data-aksi="pst"][data-bidang="${bidang}"][data-v="${v}"]`, 700);
const cari = async (teks) => { await h.isi('#pcari', teks); await tidur(800); };
const hapusSaringan = () => h.klik('[data-aksi="pst-hapus"]', 900);

async function semai(kini) {
  const KELOMPOK = ['Soal tebak', 'Drama belajar', 'SASMO'];
  for (let i = 0; i < 60; i += 1) {
    const c = await p.buat({ judul: `Uji pustaka ${String(i).padStart(2, '0')}`, tgl: geser(kini, -10 - i * 3), kelompok: KELOMPOK[i % 3] });
    if (i % 15 !== 7) await p.tayangkan(c.id, 'ig', i % 10 === 0 ? 120 : 20, i === 0 ? 'Soalnya langsung terlihat' : undefined);
  }
}

async function daftar() {
  const { jumlah: total, bulan } = await pustaka();
  const lama = Number(Object.keys(bulan)[0].slice(0, 4)) - 1;
  cek('tahun lain ditulis di tanggal', await h.nilai(`import('/js/util.js').then((m)=>m.pendekTahun('${lama}-03-05','${lama + 1}-01-01')==='5 Mar ${lama}'&&m.pendekTahun('${lama}-03-05','${lama}-01-01')==='5 Mar').catch(()=>false)`));
  cek('24 butir pertama', (await p.jumlahButir()) === 24, await p.jumlahButir());
  cek('jumlah dari server', (await teksJumlah()) === `${total} konten`, await teksJumlah());
  cek('kaki daftar', (await h.teks('.bawah p')) === `Menampilkan 24 dari ${total} konten`, await h.teks('.bawah p'));
  const judul = await h.nilai(`[...document.querySelectorAll('.bln small')].map(e=>e.textContent)`);
  const terbaru = Object.keys(bulan).sort().reverse().slice(0, 2).map((b) => `${bulan[b]} konten`);
  cek('judul bulan memakai jumlah server', terbaru.every((t) => judul.includes(t)), `${judul} / ${JSON.stringify(bulan)}`);
  await h.klik('[data-aksi="pustaka-lagi"]', 900);
  cek('tampilkan 24 lagi', (await p.jumlahButir()) === 48, await p.jumlahButir());
  const fokus = await h.nilai(`[...document.querySelectorAll('#pisi article')].indexOf(document.activeElement.closest('article'))`);
  cek('fokus ke butir baru pertama', fokus === 24, fokus);
  await h.klik('[data-aksi="ke-atas"]');
  cek('kembali ke atas', (await h.nilai('scrollY')) === 0 && (await h.nilai('document.activeElement.id')) === 'pcari');
  await pilih('lihat', 'daftar');
  cek('tampilan daftar mempertahankan jumlah', (await p.jumlahButir()) === 48 && (await h.ada('.dft article')));
  await pilih('lihat', 'kartu');
}

async function cariDanSaring() {
  await cari('pustaka 05');
  cek('cari judul', (await p.jumlahButir()) === 1 && (await teksJumlah()) === '1 konten', await teksJumlah());
  cek('ketikan dan fokus bertahan', (await h.nilai('document.activeElement.value')) === 'pustaka 05');
  await cari('tidak-ada-sama-sekali');
  cek('keadaan kosong', /Tidak ada yang cocok/.test(await h.teks('#pisi')), await h.teks('#pisi'));
  await hapusSaringan();
  cek('hapus saringan', (await h.nilai(`document.querySelector('#pcari').value`)) === '' && (await p.jumlahButir()) === 24);
  await pilih('st', 'winning');
  const menang = await jumlahServer('&hasil=winning');
  cek('saring winning', menang > 0 && (await p.jumlahButir()) === menang, `${menang} / ${await p.jumlahButir()}`);
  cek('pil dan alasan winning', /Winning/.test(await h.teks('#pisi article')) && /Soalnya langsung terlihat/.test(await h.teks('#pisi')));
  await pilih('st', 'semua');
}

async function panelSaring(kini) {
  await h.klik('[data-aksi="pst-buka"]');
  await pilih('kel', 'SASMO');
  const sasmo = await jumlahServer('&kelompok=SASMO');
  cek('saring kelompok di panel', (await teksJumlah()) === `${sasmo} konten` && /Saring \(1\)/.test(await h.teks('.cari')), await h.teks('.cari'));
  cek('tombol panel menyebut jumlah', (await h.teks('.saring .aksi')) === `Lihat ${sasmo} konten`, await h.teks('.saring .aksi'));
  const tahun = geser(kini, -40).slice(0, 4);
  await pilih('th', tahun);
  const bulan = () => h.nilai(`[...document.querySelectorAll('[data-bidang="bl"]')].map(e=>e.dataset.v).filter(Boolean)`);
  const semula = await bulan();
  cek('bulan muncul setelah tahun dipilih', semula.length > 1, semula);
  await pilih('bl', semula[0]);
  cek('pilihan bulan lain tidak hilang', (await bulan()).join() === semula.join(), `${semula} -> ${await bulan()}`);
  const server = await jumlahServer(`&kelompok=SASMO&tahun=${tahun}&bulan=${semula[0]}`);
  cek('saring bulan', (await p.jumlahButir()) === server && (await h.teks('.bln small')) === `${server} konten`, await h.teks('#pisi'));
  await hapusSaringan();
  await h.klik('[data-aksi="pst-buka"]');
  await pilih('urut', 'hasil');
  cek('urut hasil terbaik tanpa judul bulan', !(await h.ada('.bln')) && /Winning/.test(await h.teks('#pisi article')), await h.teks('#pisi article'));
  await pilih('urut', 'baru');
}

/** Jawaban permintaan lama yang datang belakangan tidak boleh menimpa yang baru; galat bisa dicoba lagi. */
async function jawabanLamaDanGalat() {
  await h.nilai(`window.__asli=window.fetch;window.fetch=(u,o)=>String(u).includes('cari=pustaka+1&')
    ?new Promise(r=>setTimeout(r,1800)).then(()=>window.__asli(u,o)):window.__asli(u,o);true`);
  await h.isi('#pcari', 'pustaka 1');
  await tidur(450);
  await h.isi('#pcari', 'pustaka 23');
  await tidur(2400);
  cek('jawaban lama diabaikan', (await p.jumlahButir()) === 1 && /Uji pustaka 23/.test(await h.teks('#pisi')), await h.teks('#pisi'));
  await h.nilai(`window.fetch=()=>Promise.resolve(new Response('{"galat":"Galat buatan"}',{status:500}));true`);
  await cari('pustaka 24');
  cek('keadaan galat', /Gagal memuat Pustaka\. Galat buatan/.test(await h.teks('#pisi')), await h.teks('#pisi'));
  await h.nilai('window.fetch=window.__asli;true');
  await h.klik('[data-aksi="pustaka-coba"]', 900);
  cek('coba lagi', /Uji pustaka 24/.test(await h.teks('#pisi')), await h.teks('#pisi'));
  await hapusSaringan();
}

async function gulir() {
  await h.klik('[data-aksi="pustaka-lagi"]', 900);
  for (const cara of ['tautan', 'tombol peramban']) {
    await h.nilai(`document.querySelectorAll('#pisi article')[30].scrollIntoView();true`);
    const y = await h.nilai('scrollY');
    await h.nilai(`document.querySelectorAll('#pisi article')[30].querySelector('[data-aksi="buka-pustaka"]').click();true`);
    await tidur(600);
    cek(`detail dari Pustaka (${cara})`, /Kembali ke Pustaka/.test(await h.teks()) && (await h.nilai('scrollY')) === 0);
    if (cara === 'tautan') await h.klik('a.kembali[href="#bank"]', 700);
    else { await h.nilai('history.back();true'); await tidur(700); }
    const balik = await h.nilai('scrollY');
    cek(`gulir dan jumlah kembali (${cara})`, y > 500 && Math.abs(balik - y) < 5 && (await p.jumlahButir()) === 48,
      `${y} -> ${balik}, ${await p.jumlahButir()} butir`);
  }
}

async function segarTanpaLompat(kini) {
  await h.nilai(`document.querySelectorAll('#pisi article')[20].scrollIntoView();document.activeElement.blur();true`);
  const y = await h.nilai('scrollY');
  await p.buat({ judul: 'Ditambah orang lain', tgl: geser(kini, -400) });
  const sebelum = await teksJumlah();
  await h.nilai(`document.dispatchEvent(new Event('visibilitychange'));true`);
  await p.sampai(`document.querySelector('#pisi .jml p').textContent!==${JSON.stringify(sebelum)}`);
  cek('penyegaran memperbarui Pustaka', (await teksJumlah()) !== sebelum, `${sebelum} -> ${await teksJumlah()}`);
  cek('tanpa melompat', Math.abs((await h.nilai('scrollY')) - y) < 5 && (await p.jumlahButir()) === 48,
    `${y} -> ${await h.nilai('scrollY')}`);
}

const catatJalur = () => h.nilai(`window.__jalur=[];window.__asli=window.__asli??window.fetch;
  window.fetch=(u,o)=>{window.__jalur.push(String(u));return window.__asli(u,o)};true`);
const jalur = () => h.nilai('window.__jalur.join(" ")');

async function kontenLama(kini) {
  const lama = await p.buat({ judul: 'Konten sangat lama', tgl: geser(kini, -500) });
  await p.tayangkan(lama.id, 'ig', 20);
  await h.segar();
  cek('di luar jendela bawaan', !(await p.semua()).konten.some((c) => c.id === lama.id));
  await catatJalur();
  await h.hash(`konten-${lama.id}`);
  await p.sampai(`document.querySelector('#isi h1')?.textContent==='Konten sangat lama'`);
  cek('konten lama terbuka', /Konten sangat lama/.test(await h.teks('#isi')), await h.teks());
  const sejak = geser(kini, -500);
  cek('jendela mundur sampai tanggalnya', (await jalur()).includes(`/api/semua?sejak=${sejak}`), await jalur());
  await h.klik('[data-aksi="simpan-alasan"]', 900);
  cek('perubahan membawa sejak', (await jalur()).includes(`/tayang/ig?sejak=${sejak}`), await jalur());
  cek('konten lama tetap tampil', /Konten sangat lama/.test(await h.teks('#isi h1')), await h.teks());
  await h.nilai(`window.__buka=XMLHttpRequest.prototype.open;XMLHttpRequest.prototype.open=function(m,u){window.__jalur.push(String(u));return window.__buka.apply(this,arguments)};true`);
  const berkas = path.join(h.dir, 'kecil.png');
  writeFileSync(berkas, Buffer.from(PNG, 'base64'));
  await h.berkas('input[data-ganti="unggah"]', [berkas]);
  await p.sampai(`!document.querySelector('.unggah.sibuk')`);
  cek('unggahan membawa sejak', (await jalur()).split(' ').some((u) => u.startsWith('/api/berkas?') && u.endsWith(`&sejak=${sejak}`)), await jalur());
}

async function rentangDanKalender(kini) {
  await h.segar();
  await catatJalur();
  await h.hash('evaluasi');
  await h.klik('[data-aksi="rentang"][data-v="atur"]');
  await h.isi('#rentang-dari', geser(kini, -260));
  await tidur(900);
  cek('rentang beserta pembandingnya memundurkan jendela', /semua\?sejak=/.test(await jalur()), await jalur());
  const baris = () => h.nilai(`document.querySelectorAll('.w-ig .rank .r').length`);
  cek('peringkat diringkas jadi 10', (await baris()) === 10, await baris());
  if (await h.ada('[data-aksi="semua-peringkat"][data-v="ig"]')) await h.klik('[data-aksi="semua-peringkat"][data-v="ig"]');
  cek('semua peringkat bisa dibuka', (await baris()) > 40, await baris());
  await h.segar();
  await catatJalur();
  await h.hash('jadwal');
  for (let i = 0; i < 7; i += 1) await h.klik('[data-aksi="geser-jadwal"][data-v="-1"]', 300);
  await tidur(600);
  cek('kalender lama memundurkan jendela', /semua\?sejak=/.test(await jalur()), await jalur());
  await h.klik('[data-aksi="geser-jadwal"][data-v="0"]');
}

try {
  await h.ukuran(1360, 900);
  await h.buka();
  await masuk(h);
  const { hari_ini: kini } = await p.semua();
  await semai(kini);
  await p.bukaPustaka();
  await daftar();
  await cariDanSaring();
  await panelSaring(kini);
  await jawabanLamaDanGalat();
  await gulir();
  await segarTanpaLompat(kini);
  await kontenLama(kini);
  await rentangDanKalender(kini);
  rekap(h.catatan.filter((c) => !/Galat buatan/.test(c)));
} finally {
  await h.selesai();
}
