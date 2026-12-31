// Semua halaman, rentang waktu, followers, dan formulir Aturan (lebar 1360).
import { mulai, masuk, cek, rekap } from './pengemudi.mjs';

const ROBOH = /NaN|undefined|\bnull\b|Invalid Date|\[object|Halaman gagal ditampilkan/;
const h = await mulai();
const semua = () => h.api('GET', '/api/semua');
const geser = (tgl, n) => new Date(Date.parse(`${tgl}T00:00:00Z`) + n * 86400000).toISOString().slice(0, 10);
const simpanAturan = () => h.klik('form.fatur .bilah-simpan button:not([type="button"])', 900);
const bukaBaris = (jalur) => h.klik(`[data-aksi="aturan-buka"][data-jalur="${jalur}"][aria-expanded="false"]`, 100);
const isiBaris = async (jalur, nilai) => { await bukaBaris(jalur); await h.isi(`[name="${jalur.replaceAll('.', '-')}"]`, nilai); };
const pilihBaris = async (jalur, v) => { await bukaBaris(jalur); await h.klik(`[data-aksi="aturan-pilih"][data-jalur="${jalur}"][data-v="${v}"]`); };
const adaBilah = () => h.nilai(`!document.querySelector('.bilah-simpan').hidden`);
const kosongkanKeping = async (jalur) => {
  const s = `[data-aksi="aturan-hapus"][data-jalur="${jalur}"]`;
  while (await h.ada(s)) await h.klik(s, 50);
};
const enter = (s) => h.nilai(`document.querySelector('${s}').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true}))`);
const buka = async (fitur) => { await h.hash(`aturan-${fitur}`); };

async function semuaHalaman(d) {
  const rute = ['home', 'jadwal', 'iklan', 'evaluasi', 'bank', 'pengaturan', 'aturan-home', 'aturan-jadwal', 'aturan-story',
    'aturan-evaluasi', 'aturan-bank', 'aturan-iklan', `konten-${d.konten[0].id}`, `story-${d.hari_ini}`, `iklan-${d.iklan[0].id}`];
  for (const r of rute) {
    await h.hash(r);
    const teks = await h.teks();
    cek(`halaman ${r}`, teks.length > 40 && !ROBOH.test(teks), teks.match(ROBOH)?.[0] ?? teks);
    cek(`halaman ${r} tanpa style inline di HTML`, !(await h.nilai(`document.querySelector('#isi').innerHTML.includes(' style="') && !document.querySelector('#isi [data-lebar]')`)));
  }
}

async function rentang() {
  await h.hash('home');
  cek('tanpa "Lihat sebagai" dan spanduk contoh', !/Lihat sebagai|Contoh desain/.test(await h.teks('body')));
  cek('rentang bawaan 1 bulan ditekan', await h.ada('[data-aksi="rentang"][data-v="30"][aria-pressed="true"]'));
  const sebulan = await h.teks('.kepala p');
  await h.klik('[data-aksi="rentang"][data-v="7"]');
  cek('judul rentang berubah', (await h.teks('.kepala p')) !== sebulan && /sampai/.test(await h.teks('.kepala p')));
  await h.klik('[data-aksi="rentang"][data-v="atur"]');
  cek('dua input tanggal', await h.ada('#rentang-dari') && await h.ada('#rentang-sampai'));
  const { hari_ini: kini } = await semua();
  await h.isi('#rentang-dari', kini);
  await h.isi('#rentang-sampai', geser(kini, -3));
  cek('tanggal terbalik ditolak', /sebelum tanggal akhir/.test(await h.teks('#galat')), await h.teks('#galat'));
  await h.isi('#rentang-dari', geser(kini, -40));
  cek('tanggal sah dipakai', !(await h.teks('#galat')) && /sampai/.test(await h.teks('.kepala p')), await h.teks('#galat'));
  await h.hash('evaluasi');
  cek('evaluasi memakai rentang yang sama', await h.ada('[data-aksi="rentang"][data-v="atur"][aria-pressed="true"]'));
  await h.hash('home');
  await h.klik('[data-aksi="rentang"][data-v="30"]');
}

async function followers() {
  const { hari_ini: kini } = await semua();
  await h.api('PUT', '/api/pengikut', { platform: 'ig', tgl: kini, jumlah: 1200 });
  await h.segar();
  cek('satu catatan: tanpa pertumbuhan palsu', !(await h.ada('.kpi.w-ig .naik')) && /1\.200/.test(await h.teks('.kpi.w-ig')));
  await h.api('PUT', '/api/pengikut', { platform: 'ig', tgl: geser(kini, -40), jumlah: 1000 });
  await h.segar();
  cek('pertumbuhan dari titik sebelum rentang', /\+200 \(20/.test(await h.teks('.kpi.w-ig .naik')), await h.teks('.kpi.w-ig'));
  cek('rentang sebelumnya tidak ditampilkan tanpa data', !/Rentang sebelumnya/.test(await h.teks('.kpi.w-ig')));
}

async function aturanHome() {
  await buka('home');
  cek('bawaan belum diubah', /Masih memakai isi bawaan/.test(await h.teks()));
  cek('tanpa perubahan: bilah simpan tidak tampil', !(await adaBilah()));
  await isiBaris('target.ig', '10.000');
  cek('mengetik memunculkan bilah simpan', (await adaBilah()) && /1 perubahan belum disimpan/.test(await h.teks('.bilah-simpan')), await h.teks('.bilah-simpan'));
  await isiBaris('profil.ig', 'https://instagram.com/contoh');
  await pilihBaris('rentang', 7);
  cek('ketikan bertahan saat baris lain dibuka', /10\.000/.test(await h.teks('[data-aksi="aturan-buka"][data-jalur="target.ig"]')) && /3 perubahan/.test(await h.teks('.bilah-simpan')), await h.teks());
  await bukaBaris('target.ig');
  cek('isian yang dibuka lagi berisi ketikan', (await h.nilai(`document.querySelector('[name="target-ig"]').value`)) === '10.000');
  await simpanAturan();
  cek('kembali ke Home setelah simpan', (await h.nilai('location.hash')) === '#home');
  cek('target dan profil tampil', /dari target 10\.000/.test(await h.teks('.kpi.w-ig')) && await h.ada('.kpi.w-ig a[href="https://instagram.com/contoh"]'));
  cek('rentang bawaan jadi 1 minggu', await h.ada('[data-aksi="rentang"][data-v="7"][aria-pressed="true"]'));
  await buka('home');
  cek('terakhir diubah', /Terakhir diubah pemilik-uji, \d/.test(await h.teks()), await h.teks('.kepala'));
  await h.klik('[data-aksi="aturan-bawaan"]');
  await h.klik('[data-aksi="dialog-ya"]', 900);
  cek('kembali bawaan', /Masih memakai isi bawaan/.test(await h.teks()) && (await semua()).aturan.home.rentang === 30);
}

async function aturanJadwal() {
  await buka('jadwal');
  await h.isi('[name="bentuk-reels-jam"]', 'jam salah');
  await h.klik('[data-aksi="aturan-saklar"][data-jalur="syarat.pin"]');
  await pilihBaris('maks_hashtag', 3);
  await h.klik('[data-aksi="aturan-banyak"][data-jalur="bentuk.reels.hari"][data-v="4"]');
  await simpanAturan();
  cek('jam salah ditolak, ketikan tetap', /19\.00/.test(await h.teks('#galat'))
    && (await h.nilai(`document.querySelector('[name="bentuk-reels-jam"]').value`)) === 'jam salah', await h.teks('#galat'));
  await h.isi('[name="bentuk-reels-jam"]', '18.30');
  await kosongkanKeping('kata_dihindari');
  await h.isi('[name="kata_dihindari-baru"]', 'pasti');
  await enter('[name="kata_dihindari-baru"]');
  cek('Enter menambah keping tanpa menyimpan', (await h.ada('[data-aksi="aturan-hapus"][data-v="pasti"]')) && (await h.nilai('location.hash')) === '#aturan-jadwal');
  await h.isi('[name="kata_dihindari-baru"]', '<b>uji</b>');
  await h.klik('[data-aksi="aturan-tambah"][data-jalur="kata_dihindari"]');
  cek('keping berisi HTML jadi teks', !(await h.ada('.keping b')) && /<b>uji<\/b>/.test(await h.teks('.keping')), await h.teks('.keping'));
  await h.klik('[data-aksi="aturan-hapus"][data-v="<b>uji</b>"]');
  await h.isi('[name="kata_dihindari-baru"]', 'dijamin');
  await simpanAturan();
  const a = (await semua()).aturan.jadwal;
  cek('aturan jadwal tersimpan', a.bentuk.reels.jam === '18.30' && a.syarat.pin === true && a.maks_hashtag === 3
    && a.bentuk.reels.hari.join() === '1,4' && a.kata_dihindari.join() === 'pasti,dijamin', JSON.stringify(a));
}

async function aturanStory() {
  const { hari_ini: kini } = await semua();
  const hari = (new Date(`${kini}T00:00:00Z`).getUTCDay() + 6) % 7;
  await buka('story');
  await h.klik(`[data-aksi="aturan-banyak"][data-jalur="hari"][data-v="${hari}"]`);
  await h.isi(`[name="tema-${(hari + 1) % 7}-tema"]`, 'Tema uji besok');
  await simpanAturan();
  cek('kembali ke jadwal', (await h.nilai('location.hash')) === '#jadwal');
  await h.klik('[data-aksi="tampil"][data-v="story"]');
  cek('hari story yang dimatikan tidak tampil', !(await h.ada(`[data-aksi="buka-story"][data-v="${kini}"]`)));
  cek('tema baru dipakai', /Tema uji besok/.test(await h.teks()), await h.teks());
}

async function aturanLain() {
  await buka('evaluasi');
  await pilihBaris('kali', 2);
  await isiBaris('min_tayangan', '100');
  await simpanAturan();
  await buka('bank');
  await kosongkanKeping('kelompok');
  await h.isi('[name="kelompok-baru"]', 'Alpha, Beta');
  await simpanAturan();
  await buka('iklan');
  await isiBaris('batas_harian', '500.000');
  await simpanAturan();
  const { aturan: a } = await semua();
  cek('aturan evaluasi/bank/iklan tersimpan', a.evaluasi.kali === 2 && a.evaluasi.min_tayangan === 100
    && a.bank.kelompok.join() === 'Alpha,Beta' && a.iklan.batas_harian === 500000, JSON.stringify([a.evaluasi, a.bank, a.iklan]));
}

async function tidakMenimpa() {
  await buka('bank');
  await isiBaris('pengingat', 'Pengingat saya');
  await h.api('PATCH', '/api/aturan/bank', { stok: 12 });
  await simpanAturan();
  const { bank } = (await semua()).aturan;
  cek('simpan tidak menimpa isian yang diubah orang lain', bank.stok === 12 && bank.pengingat === 'Pengingat saya', JSON.stringify(bank));
  await buka('bank');
  await h.klik('[data-aksi="aturan-saklar"][data-jalur="ide_wajib_catatan"]');
  cek('saklar ditekan: ada perubahan', await adaBilah());
  await h.klik('[data-aksi="aturan-saklar"][data-jalur="ide_wajib_catatan"]');
  cek('dikembalikan seperti semula: bilah simpan hilang', !(await adaBilah()));
  await isiBaris('pengingat', 'Tidak jadi');
  await h.klik('[data-aksi="aturan-batal"]');
  cek('Batalkan membuang ketikan', !(await adaBilah()) && !/Tidak jadi/.test(await h.teks()) && /Pengingat saya/.test(await h.teks()), await h.teks());
  await h.nilai(`document.querySelector('form.fatur').requestSubmit()`);
  cek('simpan tanpa perubahan tidak galat', !(await h.teks('#galat')) && (await h.nilai('location.hash')) === '#aturan-bank', await h.teks('#galat'));
}

try {
  await h.ukuran(1360, 900);
  await h.buka();
  await masuk(h);
  const d = await semua();
  cek('masuk', d.saya.peran === 'pemilik');
  await semuaHalaman(d);
  await rentang();
  await followers();
  await aturanHome();
  await aturanJadwal();
  await aturanStory();
  await aturanLain();
  await tidakMenimpa();
  rekap(h.catatan);
} finally {
  await h.selesai();
}
