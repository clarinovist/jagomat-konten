// Daftar "Perlu dikerjakan" di Home: {jenis: 'konten'|'story'|'iklan', isi, ket, pf?}. Murni.
import { PF, STATUS, TAYANG, geserHari, selisih } from './util.js';
import { platformKonten, statusKonten, storyHari, storyDipakai, siap, urutJadwal, asetIklanLengkap } from './model.js';
import { periksa } from './syarat.js';

const hariLagi = (n) => (n ? `${n} hari lagi` : 'hari ini');

/** Insight ditagih mulai baca_hari setelah tayang; story sehari setelahnya. */
function tugasInsight(d) {
  const { baca_hari: tunggu } = d.aturan.evaluasi;
  const cukupUmur = (tgl, hari) => !tgl || selisih(tgl, d.hari_ini) >= hari;
  const konten = d.konten.flatMap((c) => platformKonten(c)
    .filter((k) => c.tayang[k].status === TAYANG && !c.tayang[k].insight && cukupUmur(c.tgl, tunggu))
    .map((k) => ({ jenis: 'konten', isi: c, ket: `Insight ${PF[k]} belum diisi`, pf: k })));
  const story = d.story
    .filter((s) => s.status === TAYANG && !s.insight && cukupUmur(s.tgl, 1))
    .map((s) => ({ jenis: 'story', isi: s, ket: 'Insight belum diisi' }));
  return [...konten, ...story];
}

const tugasStory = (d) =>
  Array.from({ length: d.aturan.story.ingat_aset + 1 }, (_, n) => ({ n, s: storyHari(d, geserHari(d.hari_ini, n)) }))
    .filter(({ s }) => storyDipakai(d, s) && !siap(s) && s.status !== TAYANG)
    .map(({ n, s }) => ({ jenis: 'story', isi: s, ket: `Tayang ${hariLagi(n)}, aset belum ada` }));

/** Konten Terjadwal yang tidak lagi memenuhi syarat (mis. berkas dihapus atau aturan diubah). */
function kurangSyarat(d, c) {
  const kurang = platformKonten(c)
    .filter((k) => c.tayang[k].status === STATUS[1])
    .map((k) => ({ k, butir: periksa(d.aturan.jadwal, c, k).find((x) => !x.ok) }))
    .filter((r) => r.butir);
  if (!kurang.length) return [];
  const [{ k, butir }] = kurang;
  return [{ jenis: 'konten', isi: c, pf: k, ket: `Terjadwal di ${PF[k]}, tetapi: ${butir.teks}` }];
}

function tugasKonten(d, c) {
  const jarak = c.tgl ? selisih(d.hari_ini, c.tgl) : null;
  const status = statusKonten(c);
  if (jarak !== null && jarak < 0 && status !== TAYANG) return [{ jenis: 'konten', isi: c, ket: 'Jadwalnya sudah lewat, belum tayang' }];
  if (jarak !== null && status === STATUS[0] && jarak <= d.aturan.jadwal.ingat_draf) {
    return [{ jenis: 'konten', isi: c, ket: `Masih draf, tayang ${hariLagi(jarak)}` }];
  }
  return kurangSyarat(d, c);
}

const tugasIklan = (d) =>
  d.iklan.filter((a) => !asetIklanLengkap(a)).map((a) => ({ jenis: 'iklan', isi: a, ket: 'Aset iklan belum lengkap' }));

export const daftarTugas = (d) => [
  ...tugasInsight(d), ...tugasStory(d), ...urutJadwal(d.konten).flatMap((c) => tugasKonten(d, c)), ...tugasIklan(d),
];
