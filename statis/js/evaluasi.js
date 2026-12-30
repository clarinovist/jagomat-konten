// Halaman Evaluasi: peringkat dari insight menurut aturan, alasan dan ide dari tulisan Claude.
import { esc, HARI } from './util.js';
import { data, gambar } from './keadaan.js';
import { kirim } from './api.js';
import { jalankan, toast } from './aksi.js';
import { skor, tulisNilai, ukuranAktif } from './ukuran.js';
import { rentangAktif, pilihRentang, judulRentang, dalamRentang } from './rentang.js';
import { kepala, pil, pilPf, tombol, tombolAturan } from './komponen.js';

const KELOMPOK = [
  { k: 'ig', nama: 'Instagram', ikut: () => true },
  { k: 'tt', nama: 'TikTok', ikut: () => true },
  { k: 'yt', nama: 'YouTube', ikut: (c) => c.bentuk === 'soal' },
];
const aturan = () => data().aturan.evaluasi;
const desimal = (n) => n.toLocaleString('id-ID', { maximumFractionDigits: 1 });

/** Tulisan yang periodenya bersinggungan dengan rentang, terbaru dulu. */
const tulisan = (kelompok, { dari, sampai }) =>
  data().evaluasi
    .filter((e) => e.kelompok === kelompok && e.dari <= sampai && e.sampai >= dari)
    .sort((a, b) => b.sampai.localeCompare(a.sampai) || Number(b.id) - Number(a.id));

/** {daftar: yang dinilai, urut; sisa: punya insight tetapi belum bisa dinilai}. */
function peringkat({ k, ikut }, waktu) {
  const semua = data().konten.filter((c) => dalamRentang(c.tgl, waktu) && ikut(c) && c.tayang[k]?.insight);
  const daftar = semua
    .filter((c) => Number(c.tayang[k].insight.view ?? 0) >= aturan().min_tayangan)
    .map((c) => ({ c, n: skor(aturan(), k, c.tayang[k].insight) }))
    .filter((r) => r.n !== null)
    .sort((a, b) => b.n - a.n);
  return { daftar, sisa: semua.length - daftar.length };
}

const ketSisa = (sisa) => (sisa
  ? `<small>${sisa} konten belum dinilai: angkanya belum lengkap atau tayangannya di bawah ${desimal(aturan().min_tayangan)}.</small>` : '');

function alasan(daftar, juara) {
  const cocok = daftar.find((e) => String(e.konten_id) === String(juara.id)) ?? daftar.find((e) => e.konten_id == null);
  if (cocok) return { teks: cocok.alasan, e: cocok };
  const teks = daftar.length
    ? 'Pemenangnya berubah setelah insight atau aturan diperbarui. Minta Claude menulis ulang alasannya.'
    : 'Belum ada evaluasi tertulis untuk periode ini.';
  return { teks, e: null };
}

/** Berapa kali rata-rata konten lain; 0 bila tidak ada pembanding. */
function kelipatan([juara, ...lain]) {
  const rata = lain.reduce((a, r) => a + r.n, 0) / (lain.length || 1);
  return lain.length && rata ? juara.n / rata : 0;
}

function kepalaJuara(g, daftar) {
  const [{ c, n }] = daftar;
  const kali = kelipatan(daftar);
  const tanda = kali >= aturan().kali ? pil('Sudah', 'Winning') : pil('kurang', 'Teratas, belum winning');
  return `<span class="pilih">${pilPf(g.k, g.nama)}${tanda}</span><h2>${esc(c.judul)}</h2>
    <div class="angka">${tulisNilai(aturan(), g.k, n)}</div>
    <small>${ukuranAktif(aturan(), g.k).nama}${kali ? `, ${desimal(kali)} kali rata-rata konten lain` : ''}</small>`;
}

function aksiJuara(g, c, e) {
  const ide = e?.ide ? tombol({ aksi: 'simpan-ide', isi: 'Simpan ide lanjutan', kelas: 'tombol utama', data: { v: e.id } }) : '';
  const iklan = g.k !== 'yt' && aturan().tawarkan_iklan ? tombol({ aksi: 'jadi-iklan', isi: 'Jadikan iklan', data: { v: c.id } }) : '';
  return `<div class="aksi">${tombol({ aksi: 'buka-konten', isi: 'Buka posting', data: { v: c.id, pf: g.k } })}${ide}${iklan}</div>`;
}

const barisRank = (k, juara) => ({ c, n }) =>
  `<div class="r"><span>${esc([c.kode, c.judul].filter(Boolean).join(', '))}</span><b>${tulisNilai(aturan(), k, n)}</b>
    <div class="bar"><i data-lebar="${((n / (juara || 1)) * 100).toFixed(1)}"></i></div></div>`;

function kartuKosong(g, sisa) {
  const teks = sisa ? 'Belum ada konten yang bisa dinilai.' : 'Belum ada konten yang tayang dan terisi insight-nya di rentang ini.';
  return `<section class="kartu mb14">${pilPf(g.k, g.nama)}<p class="mt12">${teks}</p>${ketSisa(sisa)}</section>`;
}

function kartuJuara(g, waktu) {
  const { daftar, sisa } = peringkat(g, waktu);
  if (!daftar.length) return kartuKosong(g, sisa);
  const [{ c, n }] = daftar;
  const { teks, e } = alasan(tulisan(g.k, waktu), c);
  return `<section class="kartu juara w-${g.k}"><div>${kepalaJuara(g, daftar)}<p class="mt14">${esc(teks)}</p>
    ${e?.ide ? `<p><b>Ide:</b> ${esc(e.ide)}</p>` : ''}${aksiJuara(g, c, e)}</div>
    <div class="rank">${daftar.map(barisRank(g.k, n)).join('')}${ketSisa(sisa)}</div></section>`;
}

/** Peringatan bila kontennya belum cukup banyak untuk disebut pola. */
function catatanJumlah(waktu) {
  const jumlah = peringkat(KELOMPOK[0], waktu).daftar.length;
  const minimal = aturan().min_konten;
  return jumlah < minimal
    ? `Baru ${jumlah} konten Instagram yang dinilai, padahal batasnya ${minimal}. Jadi ini baru petunjuk, belum pola.`
    : 'Jumlah kontennya sudah cukup untuk mulai dibaca sebagai pola.';
}

function catatanUmum(waktu) {
  const isi = tulisan('umum', waktu)
    .map((e) => `<p class="mt8 lebar68">${esc(e.alasan)}</p>${e.ide ? `<p class="mt8 lebar68"><b>Ide:</b> ${esc(e.ide)}</p>
      <div class="aksi">${tombol({ aksi: 'simpan-ide', isi: 'Simpan ide lanjutan', data: { v: e.id } })}</div>` : ''}`)
    .join('');
  return `<section class="kartu"><h2>Catatan Claude</h2>${isi || '<p class="mt8">Belum ada catatan umum untuk periode ini.</p>'}
    <p class="mt8 lebar68">${catatanJumlah(waktu)}</p></section>`;
}

export function tampilEvaluasi() {
  const waktu = rentangAktif();
  const sub = `Konten yang tayang ${judulRentang()}. Ditulis Claude tiap ${HARI[aturan().hari]}.`;
  return `${kepala('Konten yang winning', sub, tombolAturan('evaluasi'))}${pilihRentang()}
    ${KELOMPOK.map((g) => kartuJuara(g, waktu)).join('')}${catatanUmum(waktu)}`;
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

export const aksi = { 'simpan-ide': simpanIde };
