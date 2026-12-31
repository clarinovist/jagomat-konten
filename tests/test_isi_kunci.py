"""scripts/isi-kunci.sh: nilai tidak pernah tampil, berkas 0600, baris lain utuh."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from tiruan import ENV
from konten.kunci_env import ADA, KOSONG, dari_env

SKRIP = Path(__file__).resolve().parent.parent / "scripts" / "isi-kunci.sh"
URUTAN = {
    "r2": ("KONTEN_R2_ID_AKUN", None, "KONTEN_R2_ID_KUNCI", "KONTEN_R2_RAHASIA"),
    "youtube": ("KONTEN_YT_KUNCI", "KONTEN_YT_KANAL"),
    "analitik": ("KONTEN_YA_ID", "KONTEN_YA_RAHASIA"),
    "instagram": ("KONTEN_IG_TOKEN",),
    "tiktok": ("KONTEN_TT_KUNCI", "KONTEN_TT_RAHASIA"),
    "meta": ("KONTEN_META_TOKEN", "KONTEN_META_AKUN"),
}


def baca_env(jalur: Path) -> dict:
    pasangan = (b.partition("=") for b in jalur.read_text().splitlines() if "=" in b and b[0] != "#")
    return {k: v.strip("'") for k, _, v in pasangan}


class TesIsiKunci(unittest.TestCase):
    def setUp(self):
        sementara = tempfile.TemporaryDirectory()
        self.addCleanup(sementara.cleanup)
        self.folder = Path(sementara.name)
        self.berkas = self.folder / "rahasia.env"

    def jalankan(self, layanan: str, nilai, pilihan=()) -> subprocess.CompletedProcess:
        masukan = "".join(f"{b}\n" for b in (layanan, *nilai))
        return subprocess.run(["bash", *pilihan, str(SKRIP), str(self.berkas)], input=masukan,
                              capture_output=True, text=True, timeout=30)

    def isi(self, layanan: str, **lain) -> subprocess.CompletedProcess:
        nilai = [ENV[v] if v else "" for v in URUTAN[layanan]]
        hasil = self.jalankan(layanan, nilai, **lain)
        self.assertEqual(0, hasil.returncode, hasil.stderr)
        return hasil

    def test_semua_layanan_terbaca_server_dan_tidak_tampil(self):
        for layanan in URUTAN:
            hasil = self.isi(layanan, pilihan=("-x",))  # walau dilacak, nilai tidak boleh tampil
            keluaran = hasil.stdout + hasil.stderr
            for var in filter(None, URUTAN[layanan]):
                self.assertNotIn(ENV[var], keluaran, var)
            self.assertIn("docker compose up -d", hasil.stdout)
        self.assertEqual(0o600, self.berkas.stat().st_mode & 0o777)
        isian = dari_env(baca_env(self.berkas))
        self.assertEqual({ADA}, {i.keadaan for i in isian.values()})
        self.assertEqual("jagomat-konten", isian["r2"].nilai.bucket)
        self.assertEqual(["rahasia.env"], [p.name for p in self.folder.iterdir()])

    def test_tiktok_mengingatkan_langkah_izin(self):
        perintah = "docker compose exec konten python3 kelola.py tiktok"
        self.assertIn(perintah, self.isi("tiktok").stdout)
        self.assertNotIn(perintah, self.isi("instagram").stdout)

    def test_baris_lain_utuh_dan_yang_lama_diganti(self):
        self.berkas.write_text("# catatan\nLAIN=tetap $HOME 'x'\nexport KONTEN_IG_TOKEN=lama\n"
                               "KONTEN_YT_KUNCI=punya-youtube\nTANPA_AKHIR=1")
        self.isi("instagram")
        baris = self.berkas.read_text().splitlines()
        self.assertEqual(["# catatan", "LAIN=tetap $HOME 'x'", "KONTEN_YT_KUNCI=punya-youtube",
                          "TANPA_AKHIR=1", f"KONTEN_IG_TOKEN='{ENV['KONTEN_IG_TOKEN']}'"], baris)
        self.assertEqual(0o600, self.berkas.stat().st_mode & 0o777)

    def test_bentuk_salah_tidak_mengubah_apa_pun(self):
        self.berkas.write_text("KONTEN_IG_TOKEN=lama\n")
        for layanan, nilai in (
            ("instagram", ["pendek-sekali"]),
            ("instagram", ["ada spasi di dalam token ini ya"]),
            ("instagram", ["petik'yang-berbahaya-000000000"]),
            ("instagram", ["dolar$(id)-berbahaya-0000000000"]),
            ("meta", [ENV["KONTEN_META_TOKEN"], "1234567"]),
            ("r2", ["bukan-hex"]),
            ("youtube", [ENV["KONTEN_YT_KUNCI"]]),
            ("threads", []),
            ("analitik", ["bukan-client-id"]),
            ("tiktok", ["kunci-bertanda-hubung"]),
        ):
            with self.subTest(layanan=layanan, nilai=len(nilai)):
                hasil = self.jalankan(layanan, nilai)
                self.assertNotEqual(0, hasil.returncode)
                for satu in nilai:
                    self.assertNotIn(satu, hasil.stdout + hasil.stderr)
        self.assertEqual("KONTEN_IG_TOKEN=lama\n", self.berkas.read_text())
        self.assertEqual(["rahasia.env"], [p.name for p in self.folder.iterdir()])

    def test_contoh_berisi_semua_nama_tanpa_nilai(self):
        contoh = baca_env(SKRIP.parent.parent / "rahasia.env.contoh")
        self.assertEqual(set(ENV) | {"KONTEN_R2_BUCKET"}, set(contoh))
        self.assertEqual({""}, set(contoh.values()))
        self.assertEqual({KOSONG}, {i.keadaan for i in dari_env(contoh).values()})


if __name__ == "__main__":
    unittest.main()
