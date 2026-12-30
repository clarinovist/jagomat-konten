// Bantuan untuk semua aksi: pesan, penjaga tekan ganda, dan salin teks.
const PEMBEDA = ['aksi', 'v', 'id', 'pf', 'bidang', 'draf', 'ganti', 'kunci', 'form', 'ref', 'jalur'];
const sibuk = new Set();
let jedaToast = 0;

export const $ = (pilih, akar = document) => akar.querySelector(pilih);

export function toast(teks) {
  const el = $('#toast');
  el.textContent = teks;
  el.className = 'ya';
  clearTimeout(jedaToast);
  jedaToast = setTimeout(() => { el.className = ''; }, 2600);
}

const dialogTerbuka = () => $('#dlg-masuk[open]') || $('#dlg[open]');

/** Pesan galat tampil di dialog yang terbuka, atau di atas halaman. */
export function galat(pesan) {
  const diDialog = dialogTerbuka()?.querySelector('.pesan-galat');
  if (diDialog) {
    diDialog.textContent = pesan;
    diDialog.scrollIntoView({ block: 'nearest' });
    return;
  }
  const el = $('#galat');
  $('p', el).textContent = pesan;
  el.hidden = false;
  el.scrollIntoView({ block: 'nearest' });
}

export function hapusGalat() {
  $('#galat').hidden = true;
  const diDialog = dialogTerbuka()?.querySelector('.pesan-galat');
  if (diDialog) diDialog.textContent = '';
}

/** Selektor untuk menemukan elemen yang sama setelah halaman digambar ulang. */
export const tandaElemen = (el) =>
  PEMBEDA.filter((n) => el.dataset[n] !== undefined)
    .map((n) => `[data-${n}="${CSS.escape(el.dataset[n])}"]`)
    .join('');

const sekelompok = (el) => {
  const kelompok = el.closest('form, [data-grup]');
  return kelompok ? [...kelompok.querySelectorAll('button')] : [el];
};

/** Jalankan satu perubahan; tombolnya mati selama menunggu. Mengembalikan true bila berhasil. */
export async function jalankan(el, tugas) {
  const kunci = tandaElemen(el) || el.textContent;
  if (sibuk.has(kunci)) return false;
  sibuk.add(kunci);
  const tombol = sekelompok(el).filter((b) => !b.disabled);
  tombol.forEach((b) => { b.disabled = true; });
  hapusGalat();
  try {
    await tugas();
    return true;
  } catch (e) {
    if (e.name !== 'GalatApi') console.error(e);
    if (e.kode === 401) return false; // form masuk sudah muncul
    galat(e.name === 'GalatApi' ? e.message : 'Ada yang tidak beres di halaman ini. Muat ulang lalu coba lagi.');
    return false;
  } finally {
    sibuk.delete(kunci);
    tombol.forEach((b) => { b.disabled = false; });
  }
}

export async function salin(teks, sorot) {
  if (!teks) { toast('Tidak ada teks untuk disalin'); return; }
  try {
    await navigator.clipboard.writeText(teks);
    toast('Tersalin');
  } catch (sebab) {
    console.error('papan klip', sebab);
    if (sorot) getSelection().selectAllChildren(sorot);
    toast('Teks disorot, tinggal salin');
  }
}
