// Story virtual baru disimpan ke server saat pertama kali diubah atau diunggahi.
import { kirim } from './api.js';
import { data } from './keadaan.js';
import { storyHari } from './model.js';

export const jalurStory = (tgl) => `/api/story/${encodeURIComponent(tgl)}`;

/** Ubah story; bila belum tersimpan, sertakan nilai bawaannya. */
export function ubahStory(tgl, tambalan) {
  const s = storyHari(data(), tgl);
  const dasar = s.virtual ? { jam: s.jam, tema: s.tema, catatan: s.catatan } : {};
  return kirim('PATCH', jalurStory(tgl), { ...dasar, ...tambalan });
}

export const pastikanStory = (tgl) =>
  (storyHari(data(), tgl).virtual ? ubahStory(tgl, {}) : Promise.resolve());
