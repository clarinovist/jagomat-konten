// Data sintetis lewat API dan bantuan menunggu, dipakai uji Pustaka dan label hasil.
import { tidur } from './pengemudi.mjs';

export const geser = (tgl, n) => new Date(Date.parse(`${tgl}T00:00:00Z`) + n * 86400000).toISOString().slice(0, 10);

export function pembantu(h) {
  const semua = () => h.api('GET', '/api/semua');
  const wajib = async (janji, apa) => {
    const r = await janji;
    if (r.status !== 200) throw new Error(`${apa}: ${r.status} ${r.galat ?? ''}`);
    return r;
  };
  const buat = async (isi) => {
    const r = await wajib(h.api('POST', '/api/konten', { bentuk: 'reels', platform: ['ig'], jam: '19.00', ...isi }), isi.judul);
    return r.konten.find((c) => c.judul === isi.judul);
  };
  /** Tandai tayang lalu isi insight; "bagi" menentukan nilai simpan + bagikan per jangkauan. */
  const tayangkan = async (id, pf, bagi, alasan) => {
    await wajib(h.api('PUT', `/api/konten/${id}/tayang/${pf}`, { status: 'Sudah tayang', ...(alasan && { alasan }) }), 'tayang');
    if (bagi === undefined) return;
    const nilai = { view: 1000, like: 50, simpan: bagi, bagi: 0, ...(pf === 'ig' && { reach: 1000 }) };
    await wajib(h.api('PUT', '/api/insight', { jenis: 'konten', ref: id, platform: pf, nilai }), 'insight');
  };
  /** Tunggu sampai ungkapan di halaman bernilai benar. */
  const sampai = async (kode, batas = 6000) => {
    for (let t = 0; t < batas; t += 150) {
      if (await h.nilai(kode)) return true;
      await tidur(150);
    }
    return false;
  };
  const jumlahButir = () => h.nilai(`document.querySelectorAll('#pisi article').length`);
  const bukaPustaka = async () => {
    await h.segar();
    await h.hash('bank');
    await h.klik('[data-aksi="tab-bank"][data-v="pustaka"]');
    await sampai(`Boolean(document.querySelector('#pisi .jml'))`);
  };
  return { semua, wajib, buat, tayangkan, sampai, jumlahButir, bukaPustaka };
}
