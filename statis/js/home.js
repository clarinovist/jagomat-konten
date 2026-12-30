// Halaman Home: followers per rentang, tayang berikutnya, dan yang perlu dikerjakan.
import { PF, SEMUA_PF, TAYANG, HARI, esc } from './util.js';
import { data, gambar } from './keadaan.js';
import { kirim } from './api.js';
import { jalankan, galat, toast } from './aksi.js';
import { bukaDialog, tutupDialog, grupPilihan, terpilih } from './dialog.js';
import { urutJadwal, statusKonten, asetIklanLengkap } from './model.js';
import { daftarTugas } from './tugas.js';
import { pilihRentang, judulRentang, rentangAktif } from './rentang.js';
import { kartuKpi } from './home-kpi.js';
import { baris, barisStory, kepala, kolom, lg, tombol, tombolAturan } from './komponen.js';

const BATAS_BERIKUTNYA = 6;

function tayangBerikutnya() {
  const d = data();
  const konten = d.konten.filter((c) => c.tgl >= d.hari_ini && statusKonten(c) !== TAYANG);
  const story = d.story.filter((s) => s.tgl >= d.hari_ini && s.status !== TAYANG).map((s) => ({ ...s, story: true }));
  const isi = urutJadwal([...konten, ...story]).slice(0, BATAS_BERIKUTNYA)
    .map((c) => (c.story ? barisStory(c) : baris(c))).join('');
  return isi || '<p class="kecil">Belum ada yang dijadwalkan.</p>';
}

const barisIklan = (a, ket) =>
  `<button type="button" class="baris" data-aksi="buka-iklan" data-v="${esc(a.id)}"><span class="tgl"><b>Iklan</b></span>
    <span><b>${esc(a.judul)}</b><small>${ket}</small></span>
    <span class="kanan"><span class="pil ${asetIklanLengkap(a) ? 'Sudah' : 'kurang'}">${asetIklanLengkap(a) ? 'Lengkap' : 'Perlu aset'}</span></span></button>`;

const barisTugas = {
  konten: (t) => baris(t.isi, t.ket, t.pf),
  story: (t) => barisStory(t.isi, t.ket),
  iklan: (t) => barisIklan(t.isi, t.ket),
};

export function tampilHome() {
  const tugas = daftarTugas(data()).map((t) => barisTugas[t.jenis](t)).join('');
  const aksiKepala = `<div class="pilih"><a class="tombol hp" href="#pengaturan">Pengaturan</a>
    ${tombol({ aksi: 'keluar', isi: 'Keluar', kelas: 'tombol hp' })}${tombolAturan('home')}<a class="tombol utama" href="#jadwal">Lihat jadwal</a></div>`;
  const waktu = rentangAktif();
  const sub = `${judulRentang()}. Followers dicatat tiap ${HARI[data().aturan.home.catat_hari]}.`;
  return `${kepala('Progres konten', sub, aksiKepala)}${pilihRentang()}
    <div class="tiga">${SEMUA_PF.map((k) => kartuKpi(k, waktu)).join('')}</div>
    <div class="dua"><section class="kartu"><h2>Tayang berikutnya</h2><div class="daftar">${tayangBerikutnya()}</div></section>
    <section class="kartu sempit"><h2>Perlu dikerjakan</h2><div class="daftar">${tugas || '<p class="kecil">Semua sudah beres.</p>'}</div></section></div>`;
}

const pilihanPf = (k) => grupPilihan('platform', SEMUA_PF.map((x) => [x, lg(x) + PF[x]]), k);
const kakiForm = `<div class="aksi"><button class="tombol utama">Simpan</button>
  <button type="button" class="tombol" data-aksi="dialog-tutup">Batal</button></div>`;

function dialogFollowers(el) {
  const kini = data().hari_ini;
  bukaDialog(`<form data-form="followers"><h2 id="djudul">Catat followers</h2><h3>Platform</h3>${pilihanPf(el.dataset.v)}
    <div class="isian">${kolom({ label: 'Tanggal', jenis: 'date', name: 'tgl', nilai: kini, max: kini, required: true })}
    ${kolom({ label: 'Jumlah', jenis: 'number', name: 'jumlah', min: 0, step: 1, inputmode: 'numeric', required: true })}</div>${kakiForm}</form>`);
}

function simpanFollowers(form, tombolKirim) {
  const isi = { platform: terpilih(form, 'platform'), tgl: form.elements.tgl.value, jumlah: Number(form.elements.jumlah.value) };
  if (!Number.isInteger(isi.jumlah) || isi.jumlah < 0) { galat('Isi jumlah dengan bilangan bulat.'); return; }
  jalankan(tombolKirim, async () => {
    await kirim('PUT', '/api/pengikut', isi);
    tutupDialog();
    gambar();
    toast('Followers tercatat');
  });
}

export const formulir = { followers: simpanFollowers };
export const aksi = { 'catat-followers': dialogFollowers };
