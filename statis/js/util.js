// Konstanta, tanggal (YYYY-MM-DD), angka, dan penyaring teks.
export const PF = { ig: 'Instagram', tt: 'TikTok', yt: 'YouTube' };
export const SEMUA_PF = Object.keys(PF);
export const BENTUK = { reels: 'Reels', feed: 'Feed', soal: 'Video soal' };
export const JENIS_BERKAS = {
  reels: { ig: 'Reels', tt: 'Video', yt: 'Shorts' },
  feed: { ig: 'Feed', tt: 'Foto geser', yt: 'Shorts' },
  soal: { ig: 'Reels', tt: 'Video', yt: 'Video panjang' },
};
export const STATUS = ['Draf', 'Terjadwal', 'Sudah tayang'];
export const TAYANG = STATUS[2];
export const JAM = ['07.00', '12.00', '16.00', '19.00', '20.00'];
export const HARI_SINGKAT = ['Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab', 'Min'];
export const HARI = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu'];
export const POLA_JAM = '([01][0-9]|2[0-3])[.][0-5][0-9]';

const ENTITAS = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
export const esc = (t) => String(t ?? '').replace(/[&<>"']/g, (c) => ENTITAS[c]);
/** Judul untuk daftar: hashtag di ujung caption dibuang; "#1" dan hashtag di tengah kalimat tetap. */
export const judulRingkas = (judul) => String(judul ?? '').replace(/(?:\s+#(?!\d+(?:\s|$))\S+)+\s*$/, '');
export const bolehLink = (s) => /^https?:\/\/\S+$/i.test(s ?? '');

const keTanggal = (s) => new Date(`${s}T00:00:00`);
const format = (s, opsi) => keTanggal(s).toLocaleDateString('id-ID', opsi);
export const iso = (d) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
export const tanggalSah = (s) => /^\d{4}-\d{2}-\d{2}$/.test(s ?? '') && iso(keTanggal(s)) === s;
export const geserHari = (s, n) => {
  const d = keTanggal(s);
  d.setDate(d.getDate() + n);
  return iso(d);
};
export const selisih = (dari, ke) => Math.round((keTanggal(ke) - keTanggal(dari)) / 864e5);
/** 0 = Senin ... 6 = Minggu. */
export const hariKe = (s) => (keTanggal(s).getDay() + 6) % 7;
export const senin = (s) => geserHari(s, -hariKe(s));
export const deretMinggu = (awal, jumlah) =>
  Array.from({ length: jumlah }, (_, m) => Array.from({ length: 7 }, (__, h) => geserHari(awal, m * 7 + h)));

export const pendek = (s) => format(s, { day: 'numeric', month: 'short' });
/** Tanggal pendek; tahunnya ditulis bila bukan tahun ini. */
export const pendekTahun = (s, kini) => (s.slice(0, 4) === kini.slice(0, 4) ? pendek(s) : `${pendek(s)} ${s.slice(0, 4)}`);
export const namaPendek = (s) => format(s, { weekday: 'short', day: 'numeric' });
export const tanggalPenuh = (s) => format(s, { day: 'numeric', month: 'long', year: 'numeric' });
export const panjang = (s) =>
  `${format(s, { weekday: 'long' })}, ${format(s, { day: 'numeric', month: 'long', year: 'numeric' })}`;
/** "2027-01" menjadi "Januari 2027" atau, bila pendek, "Jan". */
export const namaBulan = (ym, ringkas = false) =>
  format(`${ym}-01`, ringkas ? { month: 'short' } : { month: 'long', year: 'numeric' });
export const rentang = (a, b) => {
  const tahun = { day: 'numeric', month: 'long', year: 'numeric' };
  const awal = a.slice(0, 4) === b.slice(0, 4) ? format(a, { day: 'numeric', month: 'long' }) : format(a, tahun);
  return `${awal} sampai ${format(b, tahun)}`;
};

/** Stempel waktu server (teks ISO atau detik) menjadi YYYY-MM-DD; null bila tidak terbaca. */
export const tanggalDari = (t) => {
  const d = new Date(typeof t === 'number' ? t * 1000 : t);
  return t && !Number.isNaN(d.getTime()) ? iso(d) : null;
};

export const angka = (n) => Number(n).toLocaleString('id-ID');
export const desimal = (n) => n.toLocaleString('id-ID', { maximumFractionDigits: 1 });
export const persen = (n) => `${desimal(n)}%`;
export const rupiah = (n) => `Rp${angka(n)}`;
/** "300.000" -> 300000; selain bilangan bulat positif -> null. */
export const bacaRupiah = (s) => {
  const bersih = String(s).replace(/^Rp/i, '').replace(/[.\s]/g, '');
  return /^\d+$/.test(bersih) && Number(bersih) > 0 ? Number(bersih) : null;
};
export const ukuran = (byte) => {
  const satuan = ['B', 'KB', 'MB', 'GB', 'TB'];
  const i = Math.min(satuan.length - 1, byte > 0 ? Math.floor(Math.log(byte) / Math.log(1024)) : 0);
  return `${(byte / 1024 ** i).toLocaleString('id-ID', { maximumFractionDigits: 1 })} ${satuan[i]}`;
};
