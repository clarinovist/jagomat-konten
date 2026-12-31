// Kartu "Kelompok yang paling sering winning" untuk rentang yang dipilih.
import { esc } from './util.js';
import { data, ui, setUI } from './keadaan.js';
import { dalamRentang } from './rentang.js';
import { tombol } from './komponen.js';

const RINGKAS = 5;
const DINILAI = ['Winning', 'Tidak winning'];

/** [{nama, dinilai, menang}], yang paling sering winning dulu. */
function hitung(waktu) {
  const dinilai = data().konten
    .filter((c) => c.kelompok && dalamRentang(c.tgl, waktu) && DINILAI.includes(c.label));
  return [...new Set(dinilai.map((c) => c.kelompok))]
    .map((nama) => {
      const isi = dinilai.filter((c) => c.kelompok === nama);
      return { nama, dinilai: isi.length, menang: isi.filter((c) => c.label === 'Winning').length };
    })
    .sort((a, b) => b.menang / b.dinilai - a.menang / a.dinilai || b.dinilai - a.dinilai);
}

export function kartuKelompok(waktu) {
  const semua = hitung(waktu);
  const tanpa = data().konten.some((c) => !c.kelompok && dalamRentang(c.tgl, waktu) && DINILAI.includes(c.label));
  if (!semua.length) {
    return tanpa ? `<section class="kartu ringkas"><h2>Topik mana yang paling berhasil?</h2>
      <p class="mt8">Belum bisa dihitung karena kontennya belum diberi kelompok. Buka kontennya, tekan Ubah jadwal, lalu pilih Kelompok.</p></section>` : '';
  }
  const baris = (ui().rk ? semua : semua.slice(0, RINGKAS))
    .map((r) => `<tr><td>${esc(r.nama)}</td><td>${r.dinilai}</td><td>${r.menang}</td></tr>`).join('');
  const lagi = semua.length > RINGKAS
    ? tombol({ aksi: 'semua-kelompok', isi: ui().rk ? 'Ringkas' : 'Lihat semua kelompok', kelas: 'tombol mt12' }) : '';
  const sedikit = semua.some((r) => r.dinilai < data().aturan.evaluasi.min_konten)
    ? '<small class="blokir mt12">Ada kelompok yang kontennya masih sedikit, jadi ini baru petunjuk.</small>' : '';
  return `<section class="kartu ringkas"><h2>Kelompok yang paling sering winning</h2>
    <p class="kecil">Membantu memilih jenis konten yang dibuat lebih banyak</p>
    <table><thead><tr><th>Kelompok</th><th>Sudah dinilai</th><th>Winning</th></tr></thead><tbody>${baris}</tbody></table>
    ${lagi}${sedikit}</section>`;
}

export const aksi = { 'semua-kelompok': () => setUI({ rk: !ui().rk }) };
