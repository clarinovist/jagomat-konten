"""Utas latar: berkala, segera sesudah unggah, tahan galat, dan berhenti rapi."""

import contextlib
import io
import threading
import time
import unittest

from bantu import PNG
from tiruan import KasusSambungan
from konten.tugas_latar import TugasLatar


class Konteks:
    def __init__(self):
        self.berhenti = threading.Event()


class Layanan:
    """Pengganti LayananSambungan: mencatat urutan tarikan."""

    def __init__(self, galat: str = ""):
        self.konteks = Konteks()
        self.dijalankan: list = []
        self.galat = galat

    def terpasang(self):
        return ("youtube", "r2")

    def jalankan(self, nama):
        self.dijalankan.append(nama)
        if nama == self.galat:
            raise RuntimeError(" ".join(("isi", "rahasia")))


def tunggu(syarat, batas: float = 3) -> bool:
    akhir = time.monotonic() + batas
    while time.monotonic() < akhir:
        if syarat():
            return True
        time.sleep(0.01)
    return False


class TesTugas(unittest.TestCase):
    def jalankan(self, layanan, **lain) -> TugasLatar:
        tugas = TugasLatar(layanan, **lain)
        self.addCleanup(tugas.berhenti)
        tugas.mulai()
        return tugas

    def test_berkala_dan_satu_galat_tidak_mematikan(self):
        layanan = Layanan(galat="youtube")
        with contextlib.redirect_stderr(io.StringIO()) as log:
            tugas = self.jalankan(layanan, selang=0.05, tunda_awal=0)
            self.assertTrue(tunggu(lambda: len(layanan.dijalankan) >= 4))
            self.assertTrue(tugas.hidup)
            tugas.berhenti()
        self.assertEqual(["youtube", "r2", "youtube", "r2"], layanan.dijalankan[:4])
        self.assertNotIn("isi rahasia", log.getvalue())

    def test_unggahan_hanya_memicu_r2_dan_berhenti_rapi(self):
        layanan = Layanan()
        tugas = self.jalankan(layanan, tunda_awal=60)
        tugas.minta_r2()
        self.assertTrue(tunggu(lambda: layanan.dijalankan == ["r2"]))
        mulai = time.monotonic()
        tugas.berhenti()
        self.assertLess(time.monotonic() - mulai, 2)
        self.assertFalse(tugas.hidup)


class TesBersamaServer(KasusSambungan):
    def argumen_server(self):
        return {**super().argumen_server(), "latar": True}

    def test_unggah_langsung_disalin(self):
        bos = self.pemilik()
        konten = self.konten_baru(bos)
        bos.minta("POST", f"/api/berkas?jenis=konten&ref={konten['id']}&nama=a.png", badan=PNG)
        self.assertTrue(tunggu(lambda: PNG in self.tiruan.r2.objek.values()))


class TesTanpaDiminta(KasusSambungan):
    def test_tidak_jalan_bila_tidak_diminta(self):
        self.assertIsNone(self.server.aplikasi.latar)
        self.assertNotIn("tugas-latar", [u.name for u in threading.enumerate()])


if __name__ == "__main__":
    unittest.main()
