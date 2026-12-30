// Halaman Evaluasi: urutan dan label dari hasil server, alasan dari konten, ide dari tulisan Claude.
import { desimal, esc, HARI, angka } from './util.js';
import { data, gambar, ui, setUI } from './keadaan.js';
import { kirim } from './api.js';
import { jalankan, toast } from './aksi.js';
import { tulisNilai, ukuranAktif } from './ukuran.js';
import { rentangAktif, pilihRentang, judulRentang, dalamRentang } from './rentang.js';
import { capL, kepala, pil, pilPf, tombol, tombolAturan } from './komponen.js';
import { kartuKelompok } from './evaluasi-kelompok.js';

const KELOMPOK = [
  { k: 'ig', nama: 'Instagram', ikut: () => true },
  { k: 'tt', nama: 'TikTok', ikut: () => true },
  { k: 'yt', nama: 'YouTube', ikut: (c) => c.bentuk === 'soal' },
];
const RINGKAS = 10;
const aturan = () => data().aturan.evaluasi;

/** Tulisan yang periodenya bersinggungan dengan rentang, terbaru dulu. */
const tulisan = (kelompok, { dari, sampai }) =>
  data().evaluasi
    .filter((e) => e.kelompok === kelompok && e.dari <= sampai && e.sampai >= dari)
    .sort((a, b) => b.sampai.localeCompare(a.sampai) || Number(b.id) - Number(a.id));

/** {daftar: yang sudah diberi label server, urut nilai; sisa: tayang tetapi belum dinilai}. */
function peringkat({ k, ikut }, waktu) {
  const semua = data().konten.filter((c) => dalamRentang(c.tgl, waktu) && ikut(c) && c.tayang[k]?.hasil);
  const daftar = semua
    .map((c) => ({ c, h: c.tayang[k].hasil }))
    .filter(({ h }) => h.label !== 'Belum dinilai' && h.nilai !== null)
    .sort((a, b) => b.h.nilai - a.h.nilai);
  return { daftar, sisa: semua.length - daftar.length };
}

const ketSisa = (sisa) => (sisa
  ? `<small>${sisa} konten belum dinilai: insight belum lengkap, tayangannya di bawah ${angka(aturan().min_tayangan)}, atau belum ada pembanding.</small>` : '');

/** Ide dan alasan cadangan dari tulisan evaluasi; "Kenapa hasilnya begini?" di konten didahulukan. */
function alasan(daftar, juara) {
  const cocok = daftar.find((e) => String(e.konten_id) === String(juara.id)) ?? daftar.find((e) => e.konten_id == null);
  if (cocok) return { teks: cocok.alasan, e: cocok };
  const teks = daftar.length
    ? 'Pemenangnya berubah setelah insight atau aturan diperbarui. Minta Claude menulis ulang alasannya.'
    : 'Belum ada evaluasi tertulis untuk periode ini.';
  return { teks, e: null };
}

function kepalaJuara(g, { c, h }) {
  const tanda = h.label === 'Winning' ? capL('Winning') : pil('tdk', 'Teratas, tetapi tidak winning');
  return `<span class="pilih">${pilPf(g.k, g.nama)}${tanda}</span><h2>${esc(c.judul)}</h2>
    <div class="angka">${tulisNilai(aturan(), g.k, h.nilai)}</div>
    <small>${ukuranAktif(aturan(), g.k).nama}${h.kali === null ? '' : `, ${desimal(h.kali)} kali rata-rata konten lain`}</small>`;
}

function aksiJuara(g, c, e) {
  const ide = e?.ide ? tombol({ aksi: 'simpan-ide', isi: 'Simpan ide lanjutan', kelas: 'tombol utama', data: { v: e.id } }) : '';
  const iklan = g.k !== 'yt' && aturan().tawarkan_iklan ? tombol({ aksi: 'jadi-iklan', isi: 'Jadikan iklan', data: { v: c.id } }) : '';
  return `<div class="aksi">${tombol({ aksi: 'buka-konten', isi: 'Buka posting', data: { v: c.id, pf: g.k } })}${ide}${iklan}</div>`;
}

const barisRank = (k, juara) => ({ c, h }) =>
  `<div class="r"><span>${esc([c.kode, c.judul].filter(Boolean).join(', '))}${h.label === 'Winning' ? ` ${capL(h.label)}` : ''}</span>
    <b>${tulisNilai(aturan(), k, h.nilai)}</b>
    <div class="bar"><i data-lebar="${((h.nilai / (juara || 1)) * 100).toFixed(1)}"></i></div></div>`;

/** Peringkat teratas; sisanya dibuka lewat tombol supaya halaman tidak panjang. */
function daftarPeringkat(k, daftar) {
  const buka = ui().peringkat === k;
  const lebih = daftar.length > RINGKAS ? `<div>${tombol({
    aksi: 'semua-peringkat', isi: buka ? 'Ringkas' : `Lihat semua ${daftar.length} konten`, data: { v: k },
  })}</div>` : '';
  return (buka ? daftar : daftar.slice(0, RINGKAS)).map(barisRank(k, daftar[0].h.nilai)).join('') + lebih;
}

function kartuKosong(g, sisa) {
  const teks = sisa ? 'Belum ada konten yang bisa dinilai.' : 'Belum ada konten yang tayang dan terisi insight-nya di rentang ini.';
  return `<section class="kartu mb14">${pilPf(g.k, g.nama)}<p class="mt12">${teks}</p>${ketSisa(sisa)}</section>`;
}

function kartuJuara(g, waktu) {
  const { daftar, sisa } = peringkat(g, waktu);
  if (!daftar.length) return kartuKosong(g, sisa);
  const [{ c, h }] = daftar;
  const { teks, e } = alasan(tulisan(g.k, waktu), c);
  return `<section class="kartu juara w-${g.k}"><div>${kepalaJuara(g, daftar[0])}<p class="mt14">${esc(c.tayang[g.k].alasan || teks)}</p>
    ${e?.ide ? `<p><b>Ide:</b> ${esc(e.ide)}</p>` : ''}${aksiJuara(g, c, e)}</div>
    <div class="rank">${daftarPeringkat(g.k, daftar)}${ketSisa(sisa)}</div></section>`;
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
    ${KELOMPOK.map((g) => kartuJuara(g, waktu)).join('')}${kartuKelompok(waktu)}${catatanUmum(waktu)}`;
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
