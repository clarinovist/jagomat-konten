// Cek otomatis sebelum Terjadwal. Harus sama dengan konten/syarat_tayang.py di server; murni.
import { berkasPlatform, teksPlatform } from './model.js';

const HASHTAG = /#[\p{L}\p{N}_]+/gu;
const TAUTAN = /https?:\/\/\S+/g;
const HURUF = '[\\p{L}\\p{N}_]';
const harfiah = (s) => s.replace(/[.*+?^$${}()|[\]\\]/g, '\\$&');

/** Caption dan tags; jangkar di dalam tautan bukan hashtag, yang berulang tetap dihitung. */
export const jumlahHashtag = (caption, tags) => (`${caption} ${tags}`.replace(TAUTAN, ' ').match(HASHTAG) ?? []).length;

/** Kata atau frasa utuh (spasi boleh lebih dari satu), tanpa membedakan huruf besar dan kecil. */
export function kataTerpakai(teks, kata) {
  const inti = kata.split(/\s+/).filter(Boolean).map(harfiah).join('\\s+');
  return Boolean(inti) && new RegExp(`(?<!${HURUF})${inti}(?!${HURUF})`, 'iu').test(teks);
}

const butir = (ok, baik, kurang) => ({ ok: Boolean(ok), teks: ok ? baik : kurang });

/** Daftar {ok, teks} untuk satu konten di satu platform. */
export function periksa(aturan, c, k) {
  const { syarat, maks_hashtag: maks, kata_dihindari: daftar } = aturan;
  const [caption, pin] = ['caption', 'pin'].map((b) => teksPlatform(c, k, b));
  const tagar = jumlahHashtag(caption, c.tags ?? '');
  const kena = daftar.filter((kata) => kataTerpakai(caption, kata) || kataTerpakai(pin, kata));
  return [
    syarat.berkas && butir(berkasPlatform(c, k).length, 'Berkas sudah diunggah', 'Berkas belum ada'),
    syarat.caption && butir(caption, 'Caption terisi', 'Caption masih kosong'),
    syarat.pin && butir(pin, 'Komentar pin terisi', 'Komentar pin masih kosong'),
    butir(tagar <= maks, `${tagar} hashtag, batasnya ${maks}`, `${tagar} hashtag, melebihi batas ${maks}`),
    butir(!kena.length, 'Tidak ada kata yang dihindari', `Ada kata yang dihindari: ${kena.join(', ')}`),
  ].filter(Boolean);
}
