// Jadwal yang padat: isi per hari dibatasi, dialog isi hari, konten tanpa tanggal, daftar yang dilipat, dan penanda story.
import { mulai, masuk, cek, rekap } from './pengemudi.mjs';
import { geser, pembantu } from './semai.mjs';

const h = await mulai();
const p = pembantu(h);
const JAHAT = '<img src=x onerror="window.__jahat=1">';
const PADAT = 6;
const jumlah = (s) => h.nilai(`document.querySelectorAll(${JSON.stringify(s)}).length`);
const selHari = (tgl) => `.sel-hari:has(.tgl-hari[data-v="${tgl}"])`;

async function semai(kini) {
  const d = await p.semua();
  // Hari yang belum berisi konten benih, supaya hitungannya pasti.
  const kosong = (dari) => { let t = dari; while (d.konten.some((c) => c.tgl === t)) t = geser(t, 1); return t; };
  const padat = kosong(geser(kini, 1));
  const empat = kosong(geser(padat, 1));
  for (let i = 0; i < PADAT; i += 1) {
    await p.buat({ judul: `Padat ${i} ${i ? '#satu #dua' : JAHAT}`, tgl: padat, jam: `1${i}.00` });
  }
  for (let i = 0; i < 4; i += 1) await p.buat({ judul: `Empat ${i}`, tgl: empat });
  await p.buat({ judul: 'Soal #1 paling sulit #lomba #sd', tgl: null });
  const lewat = await p.buat({ judul: 'Sudah lewat', tgl: geser(kini, -1) });
  await p.tayangkan(lewat.id, 'ig');
  return { padat, empat, lewat };
}

async function kalender({ padat, empat }) {
  await h.hash('jadwal');
  cek('hari padat: tiga konten dan tombol sisanya', (await jumlah(`${selHari(padat)} .acara`)) === 3
    && /3 lagi/.test(await h.teks(`${selHari(padat)} .lagi`)), await h.teks(selHari(padat)));
  cek('empat konten: tampil semua tanpa tombol', (await jumlah(`${selHari(empat)} .acara`)) === 4 && !(await h.ada(`${selHari(empat)} .lagi`)));
  cek('hashtag di ujung judul tidak ditulis', !/#satu/.test(await h.teks(selHari(padat))) && /Padat 1/.test(await h.teks(selHari(padat))));
  await h.klik(`${selHari(padat)} .lagi`);
  cek('dialog hari berisi semua konten', (await jumlah('#dlg [data-aksi="buka-konten"]')) === PADAT, await h.teks('#dlg'));
  cek('judul berisi HTML jadi teks', (await h.nilai('window.__jahat')) === undefined && !(await h.ada('img[src="x"]')));
  await h.klik('#dlg [data-aksi="buka-konten"]');
  cek('konten dibuka dari dialog, dialog tertutup', /^#konten-/.test(await h.nilai('location.hash')) && !(await h.ada('dialog[open]')));
  await h.hash('jadwal');
}

async function tanpaTanggal() {
  await h.klik('[data-aksi="buka-tanpa-tanggal"]');
  const teks = await h.teks('#dlg');
  cek('konten tanpa tanggal lewat dialog', /Soal #1 paling sulit/.test(teks) && !/#lomba/.test(teks), teks);
  await h.klik('#dlg [data-aksi="dialog-tutup"]');
}

async function daftar({ lewat }) {
  await h.klik('[data-aksi="tampil"][data-v="daftar"]');
  const s = `.baris-acara[data-v="${lewat.id}"]`;
  cek('hari lewat yang sudah tayang dilipat', !(await h.ada(s)) && (await h.ada('[data-aksi="buka-lalu"][aria-expanded="false"]')));
  await h.klik('[data-aksi="buka-lalu"]');
  cek('lipatan bisa dibuka', await h.ada(s));
  await h.klik('[data-aksi="tampil"][data-v="kalender"]');
}

async function lebarLayar() {
  await h.ukuran(1100, 900);
  cek('layar sedang: kalender diganti daftar', !(await h.ada('.kalender')) && (await h.ada('.daftar-hari')));
  for (const lebar of [1140, 1250, 1360, 1440, 1700]) {
    await h.ukuran(lebar, 900);
    const luar = await h.nilai(`[...document.querySelectorAll('.sel-hari')].flatMap((s)=>[...s.querySelectorAll('*')]
      .filter((e)=>e.getBoundingClientRect().width&&e.getBoundingClientRect().right>s.getBoundingClientRect().right+1).map((e)=>e.className||e.tagName)).length`);
    cek(`kalender ${lebar} tidak meluap`, (await h.ada('.kalender')) && luar === 0 && (await h.nilai('document.documentElement.scrollWidth')) <= lebar, luar);
  }
  await h.ukuran(1360, 900);
}

async function story(kini) {
  await h.api('PATCH', '/api/aturan/story', { ingat_aset: 1 });
  await h.segar();
  await h.hash('jadwal');
  cek('story kuning hanya untuk hari yang sudah diingatkan', (await jumlah('.tanda-story.dekat')) <= 2 && (await jumlah('.tanda-story.perlu')) > 0);
  cek('story kosong yang sudah lewat tidak ditandai', !(await h.ada(`.tanda-story[data-v="${geser(kini, -1)}"]:not(.siap)`)));
  await h.klik('[data-aksi="filter"][data-v="tt"]');
  cek('saringan TikTok: tanpa penanda story', !(await h.ada('.tanda-story')));
  await h.klik('[data-aksi="filter"][data-v="semua"]');
}

try {
  await h.ukuran(1360, 900);
  await h.buka();
  await masuk(h);
  const { hari_ini: kini } = await p.semua();
  const c = await semai(kini);
  await h.segar();
  await kalender(c);
  await tanpaTanggal();
  await daftar(c);
  await lebarLayar();
  await story(kini);
  rekap(h.catatan);
} finally {
  await h.selesai();
}
