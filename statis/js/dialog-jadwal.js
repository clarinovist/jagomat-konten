// Dialog "Jadwalkan konten", "Ubah jadwal", dan "Pakai ulang konten", dengan kalender kecil.
import { PF, BENTUK, JAM, HARI, HARI_SINGKAT, esc, deretMinggu, senin, geserHari, selisih, pendek, panjang } from './util.js';
import { data, baca, ui, ubahUI, gambar } from './keadaan.js';
import { kirim } from './api.js';
import { $, jalankan, galat, toast, tandaElemen } from './aksi.js';
import { bukaDialog, tutupDialog } from './dialog.js';
import { bolehPlatform, platformKonten, cariKonten, statusKonten, pernahTayang } from './model.js';
import { lg, pilihan, tombol } from './komponen.js';
import { JUMLAH_MINGGU, mingguJadwal } from './jadwal.js';

let isian = null;

const aturanJadwal = () => data().aturan.jadwal;
const jamBawaan = (j) => aturanJadwal().bentuk[j].jam;
const platformBawaan = (j) => (j === 'soal' ? ['yt'] : ['ig', 'tt']);

function kalenderKecil() {
  const kini = data().hari_ini;
  const hari = deretMinggu(geserHari(senin(kini), isian.geser * JUMLAH_MINGGU * 7), JUMLAH_MINGGU).flat();
  const sel = hari.map((tgl) => {
    const n = data().konten.filter((c) => c.tgl === tgl).length;
    const nomor = tgl.endsWith('-01') ? pendek(tgl) : Number(tgl.slice(8));
    return `<button type="button" class="${n ? 'isi' : ''}" data-aksi="f-tgl" data-v="${tgl}" aria-pressed="${isian.tgl === tgl}"
      aria-label="${panjang(tgl)}"${tgl < kini ? ' disabled' : ''}>${nomor}${n ? `<small>${n} post</small>` : ''}</button>`;
  });
  return `<div class="hr">${HARI_SINGKAT.map((h) => `<span>${h}</span>`).join('')}${sel.join('')}</div>`;
}

function bagianTanggal() {
  const nav = tombol({ aksi: 'f-geser', isi: 'Sebelumnya', kelas: 'tombol salin', data: { v: -1 }, mati: isian.geser <= 0 })
    + tombol({ aksi: 'f-geser', isi: 'Berikutnya', kelas: 'tombol salin', data: { v: 1 } });
  const tanpa = pilihan({ aksi: 'f-tgl', v: '', isi: 'Belum ditentukan', on: isian.tgl === null });
  return `<h3>Tanggal</h3>${biasanya()}<div class="pilih-kalender">${nav}<div class="pilih">${tanpa}</div></div>${kalenderKecil()}${penuh()}`;
}

function biasanya() {
  const hari = aturanJadwal().bentuk[isian.bentuk]?.hari ?? [];
  return hari.length ? `<small class="mb10 blokir">${BENTUK[isian.bentuk]} biasanya tayang ${hari.map((i) => HARI[i]).join(' dan ')}</small>` : '';
}

/** Peringatan kepadatan; tetap boleh disimpan. */
function penuh() {
  if (!isian.tgl) return '';
  const { maks_per_hari: maks } = aturanJadwal();
  const lain = data().konten.filter((c) => c.tgl === isian.tgl && c.id !== isian.id);
  const padat = isian.pf.filter((k) => lain.filter((c) => c.tayang[k]).length >= maks);
  return padat.length
    ? `<p class="peringatan">${padat.map((k) => PF[k]).join(' dan ')} sudah punya ${maks} posting hari itu. Tetap bisa disimpan.</p>` : '';
}

/** Peringatan bila versi lama baru saja tayang; tetap boleh disimpan. */
function terlaluDekat() {
  const { asal, tgl } = isian;
  if (!asal?.diposting || !asal.tgl || !tgl) return '';
  const { jeda_ulang: jeda } = data().aturan.bank;
  const n = selisih(asal.tgl, tgl);
  return n < jeda
    ? `<p class="peringatan">Versi lamanya baru tayang ${n} hari sebelumnya. Jarak di aturan ${jeda} hari. Tetap bisa disimpan.</p>` : '';
}

function bagianKelompok() {
  const daftar = [...new Set([...data().aturan.bank.kelompok, isian.kelompok])].filter(Boolean);
  if (!daftar.length) return '';
  const tombolnya = daftar.map((k) => pilihan({ aksi: 'f-kel', v: k, isi: esc(k), on: isian.kelompok === k })).join('');
  return `<h3>Kelompok</h3><div class="pilih">${tombolnya}</div>`;
}

const judulDialog = () => (isian.id ? 'Ubah jadwal' : isian.ulang ? 'Pakai ulang konten' : 'Jadwalkan konten');

function bagianBaru() {
  const bentuk = Object.keys(BENTUK)
    .map((j) => pilihan({ aksi: 'f-bentuk', v: j, isi: BENTUK[j], on: isian.bentuk === j })).join('');
  const platform = bolehPlatform(isian.bentuk)
    .map((k) => pilihan({ aksi: 'f-pf', v: k, isi: lg(k) + PF[k], on: isian.pf.includes(k) })).join('');
  return `<label class="mt14">Judul<input id="f-judul" value="${esc(isian.judul)}"></label>
    <h3>Bentuk</h3><div class="pilih">${bentuk}</div><h3>Diposting ke</h3><div class="pilih">${platform}</div>`;
}

function gambarForm(fokus) {
  const bawaan = Object.keys(BENTUK).map(jamBawaan);
  const daftarJam = [...new Set([...JAM, ...bawaan, isian.jam])].sort();
  const jam = daftarJam.map((j) => pilihan({ aksi: 'f-jam', v: j, isi: esc(j), on: isian.jam === j })).join('');
  bukaDialog(`<h2 id="djudul">${judulDialog()}</h2>${isian.id ? '' : bagianBaru()}
    ${bagianTanggal()}${terlaluDekat()}<h3>Jam</h3><div class="pilih">${jam}</div>${bagianKelompok()}
    <div class="aksi mt22">${tombol({ aksi: 'f-simpan', isi: 'Simpan jadwal', kelas: 'tombol utama' })}
    ${tombol({ aksi: 'dialog-tutup', isi: 'Batal' })}</div>`);
  if (fokus) $(`#dlg ${fokus}`)?.focus();
}

export function bukaBaru(bankId) {
  const ide = data().bank.find((b) => String(b.id) === String(bankId));
  const bentuk = ide?.bentuk || 'reels';
  isian = {
    bankId: ide?.id, judul: ide?.judul ?? '', catatan: ide?.catatan ?? '', bentuk, kelompok: ide?.kelompok ?? '',
    pf: platformBawaan(bentuk), tgl: undefined, jam: jamBawaan(bentuk), jamDipilih: false, geser: 0,
  };
  gambarForm();
}

export function bukaPindah(id) {
  const c = cariKonten(data(), id);
  isian = {
    id: c.id, bentuk: c.bentuk, pf: platformKonten(c), tgl: c.tgl ?? null, jam: c.jam, kelompok: c.kelompok ?? '', geser: 0,
  };
  gambarForm();
}

/** Isian konten lama, dari jendela data atau dari Pustaka. */
function sumberUlang(id) {
  const c = cariKonten(data(), id);
  if (c) {
    const diposting = pernahTayang(statusKonten(c));
    return { judul: c.judul, bentuk: c.bentuk, pf: platformKonten(c), kelompok: c.kelompok, tgl: c.tgl, diposting };
  }
  const b = baca().pustaka.hasil?.butir.find((x) => String(x.id) === String(id));
  if (!b) return null;
  const diposting = !b.arsip && pernahTayang(b.status);
  return { judul: b.judul, bentuk: b.bentuk, pf: Object.keys(b.platform), kelompok: b.kelompok, tgl: b.tgl, diposting };
}

export function bukaUlang(id) {
  const s = sumberUlang(id);
  if (!s) return;
  isian = {
    ulang: id, judul: s.judul, bentuk: s.bentuk, pf: s.pf, kelompok: s.kelompok ?? '',
    asal: { tgl: s.tgl, diposting: s.diposting }, tgl: undefined, jam: jamBawaan(s.bentuk), jamDipilih: false, geser: 0,
  };
  gambarForm();
}

const ubahan = {
  'f-bentuk': (v) => ({ bentuk: v, pf: platformBawaan(v), jam: isian.jamDipilih ? isian.jam : jamBawaan(v) }),
  'f-pf': (v) => ({ pf: isian.pf.includes(v) ? isian.pf.filter((k) => k !== v) : [...isian.pf, v] }),
  'f-tgl': (v) => ({ tgl: v || null }),
  'f-jam': (v) => ({ jam: v, jamDipilih: true }),
  'f-kel': (v) => ({ kelompok: isian.kelompok === v ? '' : v }),
  'f-geser': (v) => ({ geser: Math.max(0, isian.geser + Number(v)) }),
};

const bacaJudul = () => { const el = $('#f-judul'); if (el) isian = { ...isian, judul: el.value }; };

function pilih(el) {
  bacaJudul();
  const fokus = tandaElemen(el);
  isian = { ...isian, ...ubahan[el.dataset.aksi](el.dataset.v) };
  gambarForm(fokus);
}

/** Geser rentang jadwal supaya tanggal yang baru disimpan terlihat. */
function tunjukkan(tgl) {
  if (!tgl || mingguJadwal().flat().includes(tgl)) return;
  const jarak = selisih(senin(data().hari_ini), senin(tgl)) / 7;
  ubahUI({ geserJadwal: Math.floor(jarak / JUMLAH_MINGGU) });
}

async function buat() {
  const { judul, bentuk, pf, tgl, jam, kelompok, ulang, bankId, catatan } = isian;
  const jalur = ulang === undefined ? '/api/konten' : `/api/konten/${encodeURIComponent(ulang)}/ulang`;
  await kirim('POST', jalur, {
    judul: judul.trim(), bentuk, platform: pf, tgl, jam, kelompok,
    ...(bankId !== undefined && { bank_id: bankId }), ...(catatan && { catatan }),
  });
  ubahUI({ filter: 'semua', tampil: ui().tampil === 'story' ? 'kalender' : ui().tampil });
}

function simpan(el) {
  bacaJudul();
  const kurang = (!isian.id && !isian.judul.trim() && 'Isi judulnya dulu.')
    || (!isian.id && !isian.pf.length && 'Pilih minimal satu platform.')
    || (isian.tgl === undefined && 'Pilih tanggalnya dulu, atau "Belum ditentukan".');
  if (kurang) { galat(kurang); return; }
  const { id, tgl, jam, kelompok } = isian;
  jalankan(el, async () => {
    if (id) await kirim('PATCH', `/api/konten/${id}`, { tgl, jam, kelompok });
    else await buat();
    tunjukkan(tgl);
    tutupDialog();
    if (!id && location.hash !== '#jadwal') location.hash = 'jadwal';
    else gambar();
    toast(tgl ? `Dijadwalkan ${pendek(tgl)} pukul ${jam}` : 'Disimpan tanpa tanggal');
  });
}

export const aksi = {
  'jadwal-baru': () => bukaBaru(),
  'jadwalkan-ide': (el) => bukaBaru(el.dataset.v),
  'ubah-jadwal': (el) => bukaPindah(el.dataset.v),
  'pakai-ulang': (el) => bukaUlang(el.dataset.v),
  ...Object.fromEntries(Object.keys(ubahan).map((n) => [n, pilih])),
  'f-simpan': simpan,
};
