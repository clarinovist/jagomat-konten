// Cek otomatis (dibandingkan dengan server), jadwal, detail konten, bank, iklan, evaluasi, penyegaran, peran tim.
import { writeFileSync } from 'node:fs';
import path from 'node:path';
import { mulai, masuk, cek, rekap, tidur } from './pengemudi.mjs';

const PNG = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
const LIMA = '#a #b #c #d #e';
const KASUS = [
  ['lima hashtag', 'halo', LIMA, ''], ['enam hashtag', 'halo #satu', LIMA, ''],
  ['jangkar tautan', 'lihat https://x.id/#a dan http://y.id/p#b', LIMA, ''], ['hashtag berulang', '#a #a #a', '#a #a #a', ''],
  ['kata dihindari', 'Dijamin bisa', '', ''], ['frasa berspasi longgar', 'menemukan   semua\nkelemahan', '', ''],
  ['bagian dari kata', 'pastinya seru', '', ''], ['caption kosong', '', '', ''], ['batas kata unicode', 'pastié saja', '', ''],
  ['setelah huruf unicode', 'é pasti', '', ''], ['pin memuat kata', 'aman', '', 'pasti'], ['hashtag di pin tidak dihitung', 'aman', LIMA, '#x #y'],
];
const h = await mulai();
const semua = () => h.api('GET', '/api/semua');
const geser = (tgl, n) => new Date(Date.parse(`${tgl}T00:00:00Z`) + n * 86400000).toISOString().slice(0, 10);
const buatKonten = async (isi) => {
  await h.api('POST', '/api/konten', { bentuk: 'reels', platform: ['ig'], tgl: null, ...isi });
  return (await semua()).konten.find((c) => c.judul === isi.judul);
};
const bukaKonten = async (id) => { await h.segar(); await h.hash(`konten-${id}`); };

async function samaDenganServer() {
  await h.api('PATCH', '/api/aturan/jadwal', { syarat: { berkas: false } });
  for (const [nama, caption, tags, pin] of KASUS) {
    const c = await buatKonten({ judul: `Kasus ${nama}`, caption, tags, pin });
    const lokal = await h.nilai(`Promise.all([import('/js/syarat.js'),fetch('/api/semua').then(r=>r.json())])
      .then(([m,d])=>m.periksa(d.aturan.jadwal,d.konten.find(c=>c.id===${c.id}),'ig').every(x=>x.ok))`);
    const server = await h.api('PUT', `/api/konten/${c.id}/tayang/ig`, { status: 'Terjadwal' });
    cek(`cek otomatis sama dengan server: ${nama}`, lokal === (server.status === 200), `lokal ${lokal}, server ${server.status} ${server.galat ?? ''}`);
  }
  await h.api('DELETE', '/api/aturan/jadwal');
}

async function detail() {
  const c = await buatKonten({ judul: 'Konten uji detail', caption: 'Dijamin seru', platform: ['ig', 'tt'] });
  await bukaKonten(c.id);
  const kartu = await h.teks('.cek');
  cek('kartu cek otomatis', /Berkas belum ada/.test(kartu) && /Ada kata yang dihindari: dijamin/.test(kartu) && /label AI/.test(kartu), kartu);
  await h.klik('[data-aksi="status"][data-v="Terjadwal"]', 900);
  cek('penolakan server tampil', /Belum bisa ditandai Terjadwal/.test(await h.teks('#galat')), await h.teks('#galat'));
  const berkas = path.join(h.dir, 'uji.png');
  writeFileSync(berkas, Buffer.from(PNG, 'base64'));
  await h.berkas('input[data-ganti="unggah"]', [berkas]);
  cek('berkas terunggah tercermin di cek', /Berkas sudah diunggah/.test(await h.teks('.cek')), await h.teks('.cek'));
  await h.klik('[data-aksi="tab-pf"][data-v="tt"]');
  await h.klik('[data-aksi="lepas-pf"]');
  cek('lepas platform minta konfirmasi', await h.ada('#dlg[open] [data-aksi="dialog-ya"]'));
  await h.klik('[data-aksi="dialog-ya"]', 900);
  const sisa = (await semua()).konten.find((x) => x.id === c.id);
  cek('platform terlepas, tombol lepas hilang', !sisa.tayang.tt && !(await h.ada('[data-aksi="lepas-pf"]')));
}

async function tidakLagiMemenuhi() {
  const c = await buatKonten({ judul: 'Terjadwal lalu kurang', caption: 'aman', tags: '' });
  await h.api('PATCH', '/api/aturan/jadwal', { syarat: { berkas: false } });
  await h.api('PUT', `/api/konten/${c.id}/tayang/ig`, { status: 'Terjadwal' });
  await h.api('DELETE', '/api/aturan/jadwal');
  await h.segar();
  await h.hash('home');
  cek('Home menagih konten Terjadwal yang kurang', /Terjadwal di Instagram, tetapi: Berkas belum ada/.test(await h.teks()), await h.teks());
}

async function dialogJadwal() {
  const { hari_ini: kini } = await semua();
  const besok = geser(kini, 1);
  await buatKonten({ judul: 'Pengisi besok', tgl: besok });
  await h.segar();
  await h.hash('jadwal');
  await h.klik('[data-aksi="jadwal-baru"]');
  cek('petunjuk hari biasa', /Reels biasanya tayang Selasa/.test(await h.teks('#dlg')), await h.teks('#dlg'));
  await h.klik(`#dlg [data-aksi="f-tgl"][data-v="${besok}"]`);
  cek('peringatan kepadatan', /Instagram sudah punya 1 posting hari itu\. Tetap bisa disimpan/.test(await h.teks('#dlg .peringatan')), await h.teks('#dlg'));
  await h.isi('#f-judul', 'Dari dialog');
  await h.klik('[data-aksi="f-simpan"]', 900);
  cek('tetap bisa disimpan', (await semua()).konten.some((c) => c.judul === 'Dari dialog' && c.tgl === besok));
}

async function bank() {
  await h.hash('bank');
  cek('peringatan stok', /Stok paling sedikit 8/.test(await h.teks()));
  await h.klik('[data-aksi="kelompok"][data-v="Soal tebak"]');
  await h.isi('[data-form="bank"] [name="judul"]', 'Ide uji');
  await h.klik('[data-form="bank"] button.utama', 900);
  let b = (await semua()).bank.find((x) => x.judul === 'Ide uji');
  cek('ide masuk dengan kelompok', b?.kelompok === 'Soal tebak', JSON.stringify(b));
  await h.klik(`[data-aksi="bank-ubah"][data-v="${b.id}"]`);
  await h.isi('#dlg [name="judul"]', 'Ide uji diubah');
  await h.klik('#dlg button.utama', 900);
  cek('ubah ide', (await semua()).bank.some((x) => x.judul === 'Ide uji diubah'));
  await h.klik(`[data-aksi="bank-hapus"][data-v="${b.id}"]`);
  await h.klik('[data-aksi="dialog-ya"]', 900);
  cek('hapus ide', !(await semua()).bank.some((x) => x.id === b.id));
  await h.klik('[data-aksi="tab-bank"][data-v="ref"]');
  await h.isi('[data-form="bank"] [name="judul"]', 'Ref tanpa link');
  await h.klik('[data-form="bank"] button.utama', 600);
  // Kolom link "required": browser menahan kirim, ketikan tetap ada.
  cek('referensi wajib link', !(await semua()).bank.some((x) => x.judul === 'Ref tanpa link')
    && (await h.nilai(`document.querySelector('[data-form="bank"] [name="judul"]').value`)) === 'Ref tanpa link');
}

async function kampanye() {
  await h.hash('iklan');
  await h.klik('[data-aksi="kampanye-ubah"]');
  await h.isi('#dlg [name="nama"]', 'Kampanye uji');
  await h.isi('#dlg [name="pesan"]', 'Pesan satu\nPesan dua');
  await h.klik('#dlg button.utama', 900);
  const k = (await semua()).kampanye;
  cek('ubah kampanye', k.nama === 'Kampanye uji' && k.pesan.join() === 'Pesan satu,Pesan dua', JSON.stringify(k));
  await h.klik('[data-aksi="dana"][data-v="100000"]', 900);
  await h.klik('[data-aksi="lama"][data-v="3"]', 900);
  await h.klik('[data-aksi="setujui-dana"]', 900);
  cek('kreatif kurang dicegah', /Baru \d kreatif lengkap, paling sedikit 3/.test(await h.teks('#galat')), await h.teks('#galat'));
}

async function evaluasi() {
  const { hari_ini: kini } = await semua();
  const ids = [];
  for (const [i, simpan] of [90, 20, 25].entries()) {
    const c = await buatKonten({ judul: `Tayang ${i + 1}`, tgl: geser(kini, -8 - i) });
    await h.api('PUT', `/api/konten/${c.id}/tayang/ig`, { status: 'Sudah tayang' });
    await h.api('PUT', '/api/insight', { jenis: 'konten', ref: c.id, platform: 'ig', nilai: { reach: 1000, view: 900, simpan, bagi: 0 } });
    ids.push(c.id);
  }
  await h.api('POST', '/api/evaluasi', { dari: geser(kini, -20), sampai: geser(kini, -6), kelompok: 'ig', konten_id: ids[0], alasan: 'Alasan uji', ide: 'Ide lanjutan uji' });
  await h.segar();
  await h.hash('evaluasi');
  const teks = await h.teks();
  cek('juara winning dengan alasan', /Winning/.test(teks) && /Alasan uji/.test(teks) && /9%/.test(teks) && /4 kali rata-rata/.test(teks), teks);
  cek('catatan jumlah konten', /Baru 3 konten Instagram yang dinilai, padahal batasnya 5/.test(teks), teks);
  await h.klik('[data-aksi="simpan-ide"]', 900);
  cek('ide lanjutan masuk bank', (await semua()).bank.some((b) => b.judul === 'Ide lanjutan uji'));
  await h.klik('[data-aksi="rentang"][data-v="7"]');
  cek('di luar rentang: tanpa peringkat', /Belum ada konten yang tayang dan terisi insight/.test(await h.teks()), await h.teks());
  await h.klik('[data-aksi="rentang"][data-v="30"]');
}

const segarkanSekarang = async () => { await h.nilai(`document.dispatchEvent(new Event('visibilitychange'))`); await tidur(900); };
const tambahBank = (judul) => h.api('POST', '/api/bank', { jenis: 'ide', judul });

async function penyegaran() {
  await h.hash('bank');
  await h.klik('[data-aksi="tab-bank"][data-v="ide"]');
  await h.nilai('document.activeElement.blur()');
  await tambahBank('Dari orang lain 1');
  await segarkanSekarang();
  cek('data menyegarkan diri', /Dari orang lain 1/.test(await h.teks()));
  await h.nilai(`document.querySelector('[data-form="bank"] [name="judul"]').focus()`);
  await tambahBank('Dari orang lain 2');
  await segarkanSekarang();
  cek('tidak menggambar ulang saat fokus di isian', !/Dari orang lain 2/.test(await h.teks()));
  await h.isi('[data-form="bank"] [name="judul"]', 'draf saya');
  await h.nilai('document.activeElement.blur()');
  await segarkanSekarang();
  cek('tidak menggambar ulang saat ada draf', !/Dari orang lain 2/.test(await h.teks()));
  await h.isi('[data-form="bank"] [name="judul"]', '');
  await h.nilai('document.activeElement.blur()');
  await h.hash('iklan');
  await h.klik('[data-aksi="kampanye-ubah"]');
  await h.nilai('document.activeElement.blur()');
  await h.api('PATCH', '/api/kampanye', { nama: 'Diubah orang lain' });
  await segarkanSekarang();
  cek('tidak menggambar ulang saat dialog terbuka', !/Diubah orang lain/.test(await h.teks()));
  await h.klik('#dlg [data-aksi="dialog-tutup"]');
  await segarkanSekarang();
  cek('menyegarkan setelah dialog ditutup', /Diubah orang lain/.test(await h.teks()), await h.teks('.kampanye'));
}

async function peranTim() {
  await h.hash('pengaturan');
  cek('pemilik punya tiga bagian', await h.nilai(`document.querySelectorAll('[data-aksi="tab-atur"]').length`) === 3);
  await h.klik('[data-aksi="tab-atur"][data-v="tim"]', 900);
  cek('tabel hak akses', /Hak akses/.test(await h.teks()) && await h.ada('table.hak'));
  await h.klik('[data-aksi="tab-atur"][data-v="saya"]');
  await h.klik('#isi [data-aksi="keluar"]', 1200);
  await masuk(h, 'tim');
  await h.hash('pengaturan');
  cek('tim hanya Akun saya', await h.nilai(`document.querySelectorAll('[data-aksi="tab-atur"]').length`) === 1);
  await h.hash('iklan');
  cek('tim tanpa pilihan dana', !(await h.ada('[data-aksi="dana"]')) && !(await h.ada('[data-aksi="setujui-dana"]')));
  await h.hash('aturan-iklan');
  cek('batas dana hanya terbaca untuk tim', /300\.000/.test(await h.teks('.panel-aturan')) && !(await h.ada('[data-jalur="batas_harian"], [name="batas_harian"]')));
  await h.klik('[data-aksi="aturan-buka"][data-jalur="link"]');
  await h.isi('[name="link"]', 'https://jagomat.id/uji');
  await h.klik('form.fatur .bilah-simpan button.utama', 900);
  const a = (await semua()).aturan.iklan;
  cek('tim menyimpan aturan iklan tanpa batas dana', a.link === 'https://jagomat.id/uji' && a.batas_harian === 300000, await h.teks('#galat'));
}

try {
  await h.ukuran(1360, 900);
  await h.buka();
  await masuk(h);
  await samaDenganServer();
  await detail();
  await tidakLagiMemenuhi();
  await dialogJadwal();
  await bank();
  await kampanye();
  await evaluasi();
  await penyegaran();
  await peranTim();
  rekap(h.catatan);
} finally {
  await h.selesai();
}
