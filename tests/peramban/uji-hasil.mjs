// Label hasil dari server, alasan, teks berisi HTML, pakai ulang, arsip, dan gambar kecil.
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { mulai, masuk, cek, rekap, tidur } from './pengemudi.mjs';
import { geser, pembantu } from './semai.mjs';

const h = await mulai();
const p = pembantu(h);
const JAHAT = '<img src=x onerror="window.__jahat=1">';
const aman = async (apa) => cek(`HTML jadi teks: ${apa}`,
  (await h.nilai('window.__jahat')) === undefined && !(await h.ada('#isi img[src="x"], #dlg img[src="x"]')));

async function semai(kini) {
  const c = {};
  c.menang = await p.buat({ judul: `Menang ${JAHAT}`, tgl: geser(kini, -10), platform: ['ig', 'tt'], kelompok: 'Soal tebak', caption: 'halo' });
  await p.tayangkan(c.menang.id, 'ig', 200, `Karena ${JAHAT}`);
  c.biasa = [];
  for (let i = 0; i < 3; i += 1) {
    const b = await p.buat({ judul: `Biasa ${i}`, tgl: geser(kini, -12 - i), kelompok: 'Soal tebak' });
    await p.tayangkan(b.id, 'ig', 20);
    c.biasa.push(b);
  }
  c.kosong = await p.buat({ judul: 'Tanpa insight', tgl: geser(kini, -9) });
  await p.tayangkan(c.kosong.id, 'ig');
  c.draf = await p.buat({ judul: 'Masih draf', tgl: geser(kini, 3) });
  return c;
}

async function labelDiJadwal(c) {
  await h.segar();
  await h.hash('jadwal');
  await h.klik('[data-aksi="geser-jadwal"][data-v="-1"]', 900);
  const acara = await h.teks(`.acara[data-v="${c.menang.id}"]`);
  cek('kalender: Winning dan "N dari M tayang" tetap ada', /Winning/.test(acara) && /1 dari 2 tayang/.test(acara), acara);
  cek('kalender: Tidak winning terbaca pembaca layar', /Tidak winning/.test(await h.nilai(`document.querySelector('.acara[data-v="${c.biasa[0].id}"]').getAttribute('aria-label')`)));
  await h.klik('[data-aksi="tampil"][data-v="daftar"]');
  const tidak = await h.teks(`.baris-acara[data-v="${c.biasa[0].id}"]`);
  cek('daftar: Tidak winning', /Tidak winning/.test(tidak), tidak);
  const baris = await h.teks(`.baris-acara[data-v="${c.kosong.id}"]`);
  cek('daftar: yang belum dinilai tanpa label', /Tanpa insight/.test(baris) && !/inning/.test(baris), baris);
  cek('daftar: Winning', /1 dari 2 tayang\s*Winning/.test(await h.teks(`.baris-acara[data-v="${c.menang.id}"]`)));
  await aman('jadwal');
  await h.klik('[data-aksi="tampil"][data-v="kalender"]');
  await h.klik('[data-aksi="geser-jadwal"][data-v="0"]');
}

async function detail(c) {
  await h.hash(`konten-${c.menang.id}`);
  const kartu = await h.teks('.hasilk');
  cek('kartu hasil', /Hasil di Instagram/.test(kartu) && /10 kali rata-rata/.test(kartu) && /mulai 1,5 kali/.test(kartu)
    && /Simpan \+ bagikan per jangkauan 20%, dibandingkan dengan 3 konten/.test(kartu) && /baru petunjuk/.test(kartu), kartu);
  cek('tab platform Winning', /Winning/.test(await h.teks('.tabs [data-v="ig"]')));
  cek('kelompok di kepala', /, Soal tebak/.test(await h.teks('.kepala p')), await h.teks('.kepala p'));
  cek('yang sudah tayang: Pakai ulang, tanpa Arsipkan', (await h.ada('[data-aksi="pakai-ulang"]')) && !(await h.ada('[data-aksi="arsip"]')));
  await aman('judul dan alasan di detail');
  await h.isi('.hasilk textarea', `Alasan baru ${JAHAT}`);
  await h.klik('[data-aksi="simpan-alasan"]', 900);
  const d = await p.semua();
  cek('alasan tersimpan', d.konten.find((x) => x.id === c.menang.id).tayang.ig.alasan === `Alasan baru ${JAHAT}`);
  await h.isi('.hasilk textarea', 'belum disimpan');
  await h.klik('[data-aksi="tab-pf"][data-v="tt"]');
  cek('platform belum tayang: tanpa kartu hasil', !(await h.ada('.hasilk')));
  await h.klik('[data-aksi="tab-pf"][data-v="ig"]');
  cek('draf alasan tetap ada', (await h.nilai(`document.querySelector('.hasilk textarea').value`)) === 'belum disimpan');
  await h.isi('.hasilk textarea', `Alasan baru ${JAHAT}`);
  await h.hash(`konten-${c.kosong.id}`);
  const belum = await h.teks('.hasilk');
  cek('sebab belum dinilai', /Belum dinilai/.test(belum) && /insight/i.test(belum) && !/Simpan alasan/.test(belum), belum);
}

async function evaluasi() {
  await h.hash('evaluasi');
  const teks = await h.teks();
  cek('juara Winning dengan alasan konten', /Alasan baru/.test(teks) && /10 kali rata-rata konten lain/.test(teks), teks);
  const tabel = await h.teks('.ringkas');
  cek('kartu kelompok', /Soal tebak\s+4\s+1/.test(tabel) && /baru petunjuk/.test(tabel), tabel);
  cek('pil di peringkat', /Winning/.test(await h.teks('.juara .rank')));
  await aman('evaluasi');
}

const pustakaSaring = async (teks) => { await h.isi('#pcari', teks); await tidur(800); };

async function pakaiUlang(c, kini) {
  await p.bukaPustaka();
  await aman('Pustaka');
  await h.klik(`#pisi [data-aksi="pakai-ulang"][data-v="${c.menang.id}"]`);
  cek('dialog pakai ulang berisi konten lama', /Pakai ulang konten/.test(await h.teks('#djudul'))
    && (await h.nilai(`document.querySelector('#f-judul').value`)) === `Menang ${JAHAT}`
    && (await h.ada('[data-aksi="f-kel"][data-v="Soal tebak"][aria-pressed="true"]'))
    && (await h.ada('[data-aksi="f-pf"][data-v="tt"][aria-pressed="true"]')));
  await h.klik('[data-aksi="f-simpan"]');
  cek('tanggal wajib dipilih', /Pilih tanggalnya dulu/.test(await h.teks('#dlg .pesan-galat')));
  const besok = geser(kini, 1);
  await h.klik(`[data-aksi="f-tgl"][data-v="${besok}"]`);
  cek('peringatan jeda', /Versi lamanya baru tayang 11 hari sebelumnya\. Jarak di aturan 60 hari/.test(await h.teks('#dlg')), await h.teks('#dlg'));
  await h.isi('#f-judul', 'Versi ulang');
  await h.klik('[data-aksi="f-simpan"]', 1200);
  const baru = (await p.semua()).konten.find((x) => x.judul === 'Versi ulang');
  cek('tersimpan lewat jalur ulang', baru?.dari?.id === c.menang.id && baru.tgl === besok && baru.kelompok === 'Soal tebak'
    && baru.caption === 'halo', JSON.stringify(baru?.dari));
  await h.hash(`konten-${baru.id}`);
  cek('jejak asal', /Dipakai ulang dari .*\(Instagram 20%\)/.test(await h.teks('.jejak')), await h.teks('.kepala'));
  await h.klik('.jejak a', 700);
  cek('jejak turunan', /Dipakai ulang jadi/.test(await h.teks('.kepala')), await h.teks('.kepala'));
}

async function ubahKelompok(c) {
  await h.hash(`konten-${c.draf.id}`);
  await h.klik('[data-aksi="ubah-jadwal"]');
  await h.klik('[data-aksi="f-kel"][data-v="SASMO"]');
  await h.klik('[data-aksi="f-simpan"]', 900);
  cek('kelompok tersimpan saat ubah jadwal', (await p.semua()).konten.find((x) => x.id === c.draf.id).kelompok === 'SASMO');
}

async function arsip(c) {
  cek('yang belum tayang: Arsipkan', (await h.ada('[data-aksi="arsip"]')) && !(await h.ada('[data-aksi="pakai-ulang"]')));
  await h.klik('[data-aksi="arsip"]');
  await h.klik('[data-aksi="dialog-ya"]', 900);
  cek('pesan arsip', /Bisa dikembalikan dari Bank, Pustaka/.test(await h.teks('#toast')), await h.teks('#toast'));
  await h.hash(`konten-${c.draf.id}`);
  await p.sampai(`/diarsipkan/.test(document.querySelector('#isi').textContent)`);
  cek('halaman konten arsip', /Konten ini diarsipkan/.test(await h.teks()), await h.teks());
  await p.bukaPustaka();
  await h.klik('[data-aksi="pst-buka"]');
  await h.klik('[data-aksi="pst"][data-bidang="st"][data-v="Diarsipkan"]', 900);
  cek('arsip tampil di Pustaka', (await p.jumlahButir()) === 1 && /Diarsipkan/.test(await h.teks('#pisi article')));
  await h.klik(`#pisi [data-aksi="kembalikan"][data-v="${c.draf.id}"]`, 1200);
  cek('dikembalikan', (await p.semua()).konten.some((x) => x.id === c.draf.id));
  cek('saringan status kembali ke Semua', (await h.ada('[data-bidang="st"][data-v="semua"][aria-pressed="true"]'))
    && (await p.jumlahButir()) > 1);
  await h.klik('[data-aksi="pst-buka"]');
}

async function saringPlatform(c) {
  await p.tayangkan(c.menang.id, 'tt', 1);
  await p.bukaPustaka();
  await pustakaSaring('Menang');
  const kartu = `#pisi article:has([data-v="${c.menang.id}"]) > div > .pilih`;
  cek('tanpa saringan platform: label konten', /Winning/.test(await h.teks(kartu)), await h.teks(kartu));
  await h.klik('[data-aksi="pst-buka"]');
  await h.klik('[data-aksi="pst"][data-bidang="pf"][data-v="tt"]', 900);
  const teks = await h.teks(kartu);
  cek('platform disaring: label platform itu', !/(^|\n)Winning/.test(teks) && /Belum dinilai|Tidak winning/.test(teks), teks);
  await h.klik('[data-aksi="pst-hapus"]', 900);
  await h.klik('[data-aksi="pst-buka"]');
}

function buatMedia(nama, args) {
  const jalur = path.join(h.dir, nama);
  const r = spawnSync('nice', ['-n', '10', 'ffmpeg', '-v', 'error', ...args, '-y', jalur], { encoding: 'utf8', timeout: 60000 });
  if (r.status !== 0) throw new Error(`ffmpeg: ${r.stderr}`);
  return jalur;
}
const gambarUji = (nama) => buatMedia(nama, ['-f', 'lavfi', '-i', 'testsrc=size=1200x900:rate=1', '-frames:v', '1']);
const ukuranMini = (url) => h.nilai(`fetch('${url}').then(r=>r.blob()).then(async b=>{const i=await createImageBitmap(b);
  return {w:i.width,h:i.height,byte:b.size,tipe:b.type}})`);

async function unggahDenganMini(judul, jalurBerkas, sisi) {
  const k = await p.buat({ judul, tgl: null });
  await h.segar();
  await h.hash(`konten-${k.id}`);
  await h.berkas('input[data-ganti="unggah"]', [jalurBerkas]);
  await p.sampai(`!document.querySelector('.unggah.sibuk')`, 20000);
  const b = (await p.semua()).konten.find((x) => x.id === k.id).berkas[0];
  cek(`${judul}: gambar kecil tersimpan`, Boolean(b?.mini), JSON.stringify(b));
  if (!b?.mini) return;
  const u = await ukuranMini(b.mini);
  cek(`${judul}: sisi terpanjang 480 dan di bawah 300 KB`, Math.max(u.w, u.h) === 480 && u.byte <= 300000 && u.w * sisi[1] === u.h * sisi[0],
    JSON.stringify(u));
}

async function mini() {
  await unggahDenganMini('Unggah gambar', gambarUji('besar.png'), [4, 3]);
  const video = buatMedia('klip.mp4', ['-f', 'lavfi', '-i', 'testsrc=size=720x1280:rate=10:duration=1', '-pix_fmt', 'yuv420p']);
  await unggahDenganMini('Unggah video', video, [9, 16]);
  const rusak = path.join(h.dir, 'rusak.png');
  spawnSync('sh', ['-c', `printf '\\211PNG\\r\\n\\032\\nbukan gambar' > "${rusak}"`]);
  const k = await p.buat({ judul: 'Gambar rusak', tgl: null });
  await h.segar();
  await h.hash(`konten-${k.id}`);
  await h.berkas('input[data-ganti="unggah"]', [rusak]);
  await tidur(800);
  cek('gagal membuat gambar kecil tidak menggagalkan unggahan', /1 berkas terunggah/.test(await h.teks('#toast'))
    && (await p.semua()).konten.find((x) => x.id === k.id).berkas.length === 1, await h.teks('#galat'));
}

/** Berkas yang masuk tanpa gambar kecil (mis. impor) dilengkapi saat tampil di Pustaka. */
async function miniSusulan() {
  const k = await p.buat({ judul: 'Susulan', tgl: null });
  const isi = (await import('node:fs')).readFileSync(gambarUji('susulan.png')).toString('base64');
  await h.nilai(`fetch('/api/berkas?jenis=konten&ref=${k.id}&nama=susulan.png',{method:'POST',
    headers:{'X-Konten':'1','Content-Type':'image/png'},body:Uint8Array.from(atob('${isi}'),c=>c.charCodeAt(0))}).then(r=>r.status)`);
  const berkas = async () => (await p.semua()).konten.find((x) => x.id === k.id).berkas[0];
  cek('susulan: awalnya tanpa gambar kecil', (await berkas()).mini === null);
  const { url } = await berkas();
  await p.bukaPustaka();
  // Tanpa tanggal, jadi ada di halaman pertama; gambar yang sudah tergambar tidak diganti di bawah tangan pengguna.
  cek('susulan: tampil aslinya dengan lazy', await h.ada(`#pisi img.gb[loading="lazy"][src="${url}"]`));
  await tidur(1500);
  cek('susulan: gambar kecil dibuat di belakang', Boolean((await berkas()).mini));
  await p.bukaPustaka();
  await pustakaSaring('Susulan');
  cek('Pustaka memakai gambar kecil', await h.ada(`#pisi img.gb[src="${(await berkas()).mini}"]`));
  await pustakaSaring('Unggah video');
  cek('video dengan gambar kecil tampil sebagai gambar', await h.ada('#pisi img.gb[src$="/mini"]'));
}

/** Konten yang baru dibuat orang lain tampil di Pustaka sebelum data halaman disegarkan. */
async function buatanOrangLain() {
  await p.bukaPustaka();
  const k = await p.buat({ judul: 'Buatan orang lain', tgl: null });
  await pustakaSaring('Buatan orang lain');
  await h.klik('#pisi [data-aksi="buka-pustaka"]', 1200);
  cek('konten baru dari orang lain bisa dibuka', /Buatan orang lain/.test(await h.teks('#isi h1')), await h.teks());
  await h.hash(`konten-999999`);
  await tidur(600);
  cek('konten tak ada kembali ke jadwal tanpa galat', /Jadwal posting/.test(await h.teks('#isi h1')) && !(await h.teks('#galat')), await h.teks());
  return k;
}

async function aturan() {
  await h.hash('aturan-bank');
  cek('aturan jeda pakai ulang', /Jarak sebelum konten dipakai ulang/.test(await h.teks()));
  await h.klik('[data-aksi="aturan-buka"][data-jalur="jeda_ulang"]');
  await h.klik('[data-jalur="jeda_ulang"][data-v="30"]');
  await h.klik('[data-form="aturan"] button.utama', 900);
  cek('jeda tersimpan', (await p.semua()).aturan.bank.jeda_ulang === 30);
  await h.hash('aturan-evaluasi');
  await h.klik('[data-aksi="aturan-buka"][data-jalur="min_tayangan"]');
  cek('keterangan label', /Labelnya terpasang otomatis/.test(await h.teks()) && /labelnya Belum dinilai/.test(await h.teks()));
}

try {
  await h.ukuran(1360, 900);
  await h.buka();
  await masuk(h);
  const { hari_ini: kini } = await p.semua();
  const c = await semai(kini);
  await labelDiJadwal(c);
  await detail(c);
  await evaluasi();
  await pakaiUlang(c, kini);
  await ubahKelompok(c);
  await arsip(c);
  await saringPlatform(c);
  await mini();
  await miniSusulan();
  await buatanOrangLain();
  await aturan();
  rekap(h.catatan);
} finally {
  await h.selesai();
}
