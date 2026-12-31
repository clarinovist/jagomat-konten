// Halaman Evaluasi: urutan dan label dari hasil server, alasan dari konten, ide dari tulisan Claude.
import { desimal, esc, angka, geserHari, pendek } from './util.js';
import { data, gambar, ui, setUI } from './keadaan.js';
import { kirim } from './api.js';
import { jalankan, toast } from './aksi.js';
import { tulisNilai, ukuranAktif } from './ukuran.js';
import { rentangAktif, pilihRentang, judulRentang } from './rentang.js';
import { capL, kepala, pil, pilPf, tombol, tombolAturan } from './komponen.js';
import { kartuKelompok } from './evaluasi-kelompok.js';
import { judulRapi, kartuTemuan, rincianSebab, tayangan } from './evaluasi-temuan.js';

const KELOMPOK = [
  { k: 'ig', nama: 'Instagram' },
  { k: 'tt', nama: 'TikTok' },
  { k: 'yt', nama: 'YouTube' },
];
const RINGKAS = 5;
const SEMENTARA = 5;
const aturan = () => data().aturan.evaluasi;

/** Tulisan yang periodenya bersinggungan dengan rentang, terbaru dulu. */
const tulisan = (kelompok, { dari, sampai }) =>
  data().evaluasi
    .filter((e) => e.kelompok === kelompok && e.dari <= sampai && e.sampai >= dari)
    .sort((a, b) => b.sampai.localeCompare(a.sampai) || Number(b.id) - Number(a.id));

/** Yang sudah diberi label server, urut nilai. */
const peringkat = ({ k }, waktu) => tayangan(k, waktu)
  .filter(({ h }) => h.label !== 'Belum dinilai' && h.nilai !== null)
  .sort((a, b) => b.h.nilai - a.h.nilai);

/** Ide dan alasan cadangan dari tulisan evaluasi; "Kenapa hasilnya begini?" di konten didahulukan. */
function alasan(daftar, juara) {
  const cocok = daftar.find((e) => String(e.konten_id) === String(juara.id)) ?? daftar.find((e) => e.konten_id == null);
  if (cocok) return { teks: cocok.alasan, e: cocok };
  const teks = daftar.length
    ? 'Pemenangnya berubah setelah insight atau aturan diperbarui. Minta Claude menulis ulang alasannya.'
    : '';
  return { teks, e: null };
}

function kepalaJuara(g, { c, h }) {
  const tanda = h.label === 'Winning' ? capL('Winning') : pil('tdk', 'Teratas, tetapi tidak winning');
  return `<span class="pilih">${pilPf(g.k, g.nama)}${tanda}</span><h2>${esc(judulRapi(c))}</h2>
    <div class="angka">${tulisNilai(aturan(), g.k, h.nilai)}</div>
    <small>${ukuranAktif(aturan(), g.k).nama}${h.kali === null ? '' : `, ${desimal(h.kali)} kali rata-rata konten lain`}</small>`;
}

function aksiJuara(g, c, e) {
  const ide = e?.ide ? tombol({ aksi: 'simpan-ide', isi: 'Simpan ide lanjutan', kelas: 'tombol utama', data: { v: e.id } }) : '';
  const iklan = g.k !== 'yt' && aturan().tawarkan_iklan ? tombol({ aksi: 'jadi-iklan', isi: 'Jadikan iklan', data: { v: c.id } }) : '';
  return `<div class="aksi">${tombol({ aksi: 'buka-konten', isi: 'Buka posting', data: { v: c.id, pf: g.k } })}${ide}${iklan}</div>`;
}

/** Satu baris yang bisa ditekan untuk membuka kontennya. */
const baris = (k, { c, h }, nilai, bagian) =>
  `<button type="button" class="r" data-aksi="buka-konten" data-v="${esc(c.id)}" data-pf="${k}"><span class="jd">${esc(judulRapi(c))}</span>
    <b>${nilai}</b><small>${esc([c.kode, pendek(c.tgl)].filter(Boolean).join(', '))}</small>${h.label === 'Winning' ? capL(h.label) : '<i></i>'}
    <span class="bar"><i data-lebar="${(bagian * 100).toFixed(1)}"></i></span></button>`;

/** Peringkat teratas; sisanya dibuka lewat tombol supaya halaman tidak panjang. */
function daftarPeringkat(k, daftar) {
  const buka = ui().peringkat === k;
  const puncak = daftar[0].h.nilai || 1;
  const lebih = daftar.length > RINGKAS ? `<div>${tombol({
    aksi: 'semua-peringkat', isi: buka ? 'Ringkas' : `Lihat semua ${daftar.length} konten`, data: { v: k },
  })}</div>` : '';
  return `<h3>Urutan ${ukuranAktif(aturan(), k).nama.toLowerCase()}</h3>${(buka ? daftar : daftar.slice(0, RINGKAS))
    .map((x) => baris(k, x, tulisNilai(aturan(), k, x.h.nilai), x.h.nilai / puncak)).join('')}${lebih}`;
}

/** Selama belum ada yang dinilai, urutan tayangan ditampilkan tanpa label. */
function urutanTayangan(k, waktu) {
  const daftar = tayangan(k, waktu).filter(({ n }) => n.view).sort((a, b) => b.n.view - a.n.view).slice(0, SEMENTARA);
  if (!daftar.length) return '';
  return `<div class="rank mt12"><h3>Tayangan terbanyak sementara ini</h3>${daftar
    .map((x) => baris(k, x, angka(x.n.view), x.n.view / daftar[0].n.view)).join('')}</div>`;
}

/** Rentang yang lebih pendek dari umur baca tidak akan pernah berisi hasil. */
function terlaluPendek({ dari }) {
  const hari = aturan().baca_hari;
  if (dari <= geserHari(data().hari_ini, -hari)) return '';
  return `<p class="mt8">Konten baru dinilai setelah berumur ${hari} hari, jadi pilih rentang yang lebih panjang.</p>
    <div class="aksi">${tombol({ aksi: 'rentang', isi: 'Lihat 1 bulan', kelas: 'tombol utama', data: { v: 30 } })}</div>`;
}

function kartuKosong(g, waktu) {
  const ada = tayangan(g.k, waktu).length;
  const teks = ada ? 'Belum ada konten yang bisa dinilai.' : 'Belum ada konten yang tayang dan terisi insight-nya di rentang ini.';
  return `<section class="kartu mb14 w-${g.k}">${pilPf(g.k, g.nama)}<p class="mt12">${teks}</p>${ada ? terlaluPendek(waktu) : ''}
    ${urutanTayangan(g.k, waktu)}${rincianSebab(g.k, waktu)}</section>`;
}

function kartuJuara(g, waktu) {
  const daftar = peringkat(g, waktu);
  if (!daftar.length) return kartuKosong(g, waktu);
  const [{ c }] = daftar;
  const tertulis = tulisan(g.k, waktu);
  const { teks, e } = alasan(tertulis, c);
  const kenapa = c.tayang[g.k].alasan || teks;
  return `<section class="kartu juara w-${g.k}"><div>${kepalaJuara(g, daftar[0])}${kenapa ? `<p class="mt14">${esc(kenapa)}</p>` : ''}
    ${e?.ide ? `<p><b>Ide:</b> ${esc(e.ide)}</p>` : ''}${aksiJuara(g, c, e)}${rincianSebab(g.k, waktu)}</div>
    <div class="rank">${daftarPeringkat(g.k, daftar)}</div></section>`;
}

/** Peringatan bila kontennya belum cukup banyak untuk disebut pola. */
function catatanJumlah(waktu) {
  const jumlah = peringkat(KELOMPOK[0], waktu).length;
  const minimal = aturan().min_konten;
  if (!jumlah || jumlah >= minimal) return '';
  return `<p class="kecil mt12">Baru ${jumlah} konten Instagram yang dinilai, padahal batasnya ${minimal}. Jadi ini baru petunjuk, belum pola.</p>`;
}

function ringkasan(waktu) {
  const semua = KELOMPOK.flatMap(({ k }) => tayangan(k, waktu));
  if (!semua.length) return '';
  const hitung = (label) => semua.filter(({ h }) => h.label === label).length;
  const [menang, tidak, belum] = ['Winning', 'Tidak winning', 'Belum dinilai'].map(hitung);
  const isi = [['Tayang', semua.length], ['Sudah dinilai', menang + tidak], ['Winning', menang], ['Belum dinilai', belum]]
    .map(([nama, n]) => `<div><dt>${nama}</dt><dd>${angka(n)}</dd></div>`).join('');
  return `<section class="kartu mb14 ikhtisar"><img src="maskot.png" alt="" width="84" height="84"><div><dl>${isi}</dl>
    <p class="kecil mt12">Winning berarti hasilnya minimal ${desimal(aturan().kali)} kali rata-rata konten lain di platform yang sama.</p>${catatanJumlah(waktu)}</div></section>`;
}

function catatanUmum(waktu) {
  const isi = tulisan('umum', waktu)
    .map((e) => `<p class="mt8 lebar68">${esc(e.alasan)}</p>${e.ide ? `<p class="mt8 lebar68"><b>Ide:</b> ${esc(e.ide)}</p>
      <div class="aksi">${tombol({ aksi: 'simpan-ide', isi: 'Simpan ide lanjutan', data: { v: e.id } })}</div>` : ''}`)
    .join('');
  return isi ? `<section class="kartu"><h2>Catatan Claude</h2>${isi}</section>` : '';
}

export function tampilEvaluasi() {
  const waktu = rentangAktif();
  const sub = `Konten yang tayang ${judulRentang()}.`;
  const urut = [...KELOMPOK].sort((a, b) => Number(tayangan(b.k, waktu).length > 0) - Number(tayangan(a.k, waktu).length > 0));
  return `${kepala('Konten yang winning', sub, tombolAturan('evaluasi'))}${pilihRentang()}
    ${ringkasan(waktu)}${kartuTemuan(KELOMPOK, waktu)}${urut.map((g) => kartuJuara(g, waktu)).join('')}${kartuKelompok(waktu)}${catatanUmum(waktu)}`;
}

function simpanIde(el) {
  const e = data().evaluasi.find((x) => String(x.id) === el.dataset.v);
  if (data().bank.some((b) => b.judul === e.ide)) { toast('Ide ini sudah ada di bank'); return; }
  const nama = KELOMPOK.find((g) => g.k === e.kelompok)?.nama;
  const catatan = nama ? `Lanjutan dari konten winning di ${nama}.` : 'Lanjutan dari catatan evaluasi.';
  jalankan(el, async () => {
    await kirim('POST', '/api/bank', { jenis: 'ide', judul: e.ide, asal: 'Claude', catatan });
    gambar();
    toast('Masuk ke bank konten');
  });
}

export const aksi = {
  'simpan-ide': simpanIde,
  'semua-peringkat': (el) => setUI({ peringkat: ui().peringkat === el.dataset.v ? '' : el.dataset.v }),
};
