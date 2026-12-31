// Satu-satunya tempat keadaan aplikasi. Selalu diganti dengan objek baru, tidak diubah di tempat.
const UI_AWAL = {
  filter: 'semua', tampil: 'kalender', geserJadwal: 0, pf: 'ig', ubah: null, khusus: {},
  rentang: null, tabBank: 'ide', kel: '', tabAtur: 'saya', danaLain: false,
  nBank: 12, rk: false, peringkat: '', laluBuka: false, bukaAturan: '',
};
/** Saringan dan tampilan tab Pustaka. "st" satu pilihan untuk hasil sekaligus status. */
export const SARING_AWAL = { cari: '', st: 'semua', bentuk: '', pf: '', kel: '', th: '', bl: '' };
export const PER_PUSTAKA = 24;
const PUSTAKA_AWAL = {
  saring: SARING_AWAL, urut: 'baru', lihat: 'kartu', buka: false, n: PER_PUSTAKA,
  kunci: null, versi: -1, status: 'diam', pesan: '', hasil: null, pfHasil: '',
  asal: false, gulir: null,
};
const AWAL = {
  data: null, ui: UI_AWAL, draf: {}, unggahan: {}, akun: null, sambungan: null,
  sejak: null, versi: 0, pustaka: PUSTAKA_AWAL, luar: {},
};

let keadaan = AWAL;
let penggambar = () => {};

export const baca = () => keadaan;
export const data = () => keadaan.data;
export const ui = () => keadaan.ui;
export const aturPenggambar = (f) => { penggambar = f; };
export const gambar = () => penggambar();

const ubah = (tambalan) => { keadaan = { ...keadaan, ...tambalan }; };
export const ubahUI = (tambalan) => ubah({ ui: { ...keadaan.ui, ...tambalan } });
export const setUI = (tambalan) => { ubahUI(tambalan); gambar(); };
export const setAkun = (akun) => ubah({ akun });
export const setSambungan = (sambungan) => ubah({ sambungan });

/** Terima bentuk penuh /api/semua; jawaban lain (mis. {ok:true}) diabaikan. */
export const terapkan = (hasil) => {
  if (hasil?.konten) ubah({ data: hasil, versi: keadaan.versi + 1, luar: {} });
};
/** Batas awal jendela data yang diminta; hanya pernah mundur. */
export const setSejak = (sejak) => ubah({ sejak });
export const setPustaka = (tambalan) => ubah({ pustaka: { ...keadaan.pustaka, ...tambalan } });
/** Keterangan konten yang tidak ada di jendela data. */
export const setLuar = (id, isi) => ubah({ luar: { ...keadaan.luar, [id]: isi } });

export const nilaiDraf = (kunci, asal) => (kunci in keadaan.draf ? keadaan.draf[kunci] : asal ?? '');
export const simpanDraf = (kunci, nilai) => ubah({ draf: { ...keadaan.draf, [kunci]: nilai } });
export const hapusDraf = (awalan) =>
  ubah({ draf: Object.fromEntries(Object.entries(keadaan.draf).filter(([k]) => !k.startsWith(awalan))) });

export const setUnggahan = (kunci, info) => {
  const { [kunci]: lama, ...lain } = keadaan.unggahan;
  ubah({ unggahan: info ? { ...lain, [kunci]: { ...lama, ...info } } : lain });
};

export const kosongkan = () => { keadaan = AWAL; };
