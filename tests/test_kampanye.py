"""Peran pada kampanye, batas dana harian, dan syarat persetujuan."""

import unittest

from bantu import PNG, KasusServer

KAMPANYE = "/api/kampanye"
ATUR = "/api/aturan/iklan"
SETUJU = "Dana disetujui"
CUKUP = {"dana_harian": 100000, "lama_hari": 3, "status": SETUJU}


class TesKampanye(KasusServer):
    def pemilik_tanpa_syarat_kreatif(self):
        bos = self.pemilik()
        self.ok(bos, "PATCH", ATUR, {"kreatif_min": 0})
        return bos

    def test_tim_dan_token_tidak_bisa_menyetujui_dana(self):
        for klien in (self.tim(), self.token()):
            self.ok(klien, "PATCH", KAMPANYE, {"nama": "Uji", "tujuan": "t", "pesan": ["a", "b"]})
            for data in ({"status": SETUJU}, {"dana_harian": 1000}, {"lama_hari": 3}, {"nama": "x", "status": "Jalan"}):
                self.gagal(403, klien, "PATCH", KAMPANYE, data)

    def test_setuju_batal_dan_jalan_409(self):
        bos = self.pemilik_tanpa_syarat_kreatif()
        hasil = self.ok(bos, "PATCH", KAMPANYE, {"dana_harian": 200000, "lama_hari": 5, "status": SETUJU})
        self.assertEqual(SETUJU, hasil["kampanye"]["status"])
        self.gagal(409, bos, "PATCH", KAMPANYE, {"status": "Jalan"})
        self.gagal(400, bos, "PATCH", KAMPANYE, {"status": "Selesai"})
        self.ok(bos, "PATCH", KAMPANYE, {"status": "Menunggu dana"})

    def test_setuju_butuh_dana_dan_lama(self):
        bos = self.pemilik_tanpa_syarat_kreatif()
        for data in ({}, {"dana_harian": 100000}, {"lama_hari": 3}, {"dana_harian": 0, "lama_hari": 3}):
            with self.subTest(data=data):
                self.gagal(400, bos, "PATCH", KAMPANYE, {**data, "status": SETUJU})
        self.ok(bos, "PATCH", KAMPANYE, {"dana_harian": 100000, "lama_hari": 3})
        self.ok(bos, "PATCH", KAMPANYE, {"status": SETUJU})

    def test_lama_min(self):
        bos = self.pemilik_tanpa_syarat_kreatif()
        self.assertIn("3 hari", self.gagal(400, bos, "PATCH", KAMPANYE, {**CUKUP, "lama_hari": 2}))
        self.ok(bos, "PATCH", ATUR, {"lama_min": 7})
        self.gagal(400, bos, "PATCH", KAMPANYE, {**CUKUP, "lama_hari": 6})
        self.ok(bos, "PATCH", KAMPANYE, {**CUKUP, "lama_hari": 7})
        self.ok(bos, "PATCH", ATUR, {"lama_min": 30})
        self.ok(bos, "PATCH", KAMPANYE, {"nama": "Persetujuan lama tidak diusik"})

    def test_kreatif_min_menghitung_iklan_yang_lengkap(self):
        bos = self.pemilik()
        for nomor in range(3):
            self.assertIn("kreatif", self.gagal(400, bos, "PATCH", KAMPANYE, CUKUP))
            self._iklan(bos, f"I{nomor}", ("feed", "tegak"))
        self._iklan(bos, "setengah", ("feed",))
        self.ok(bos, "PATCH", KAMPANYE, CUKUP)

    def test_iklan_setengah_tidak_dihitung(self):
        bos = self.pemilik()
        self.ok(bos, "PATCH", ATUR, {"kreatif_min": 1})
        self._iklan(bos, "a", ("feed",))
        self._iklan(bos, "b", ("tegak",))
        self.gagal(400, bos, "PATCH", KAMPANYE, CUKUP)
        status = self.ok(bos, "GET", "/api/semua")["kampanye"]
        self.assertEqual(("Menunggu dana", None), (status["status"], status["dana_harian"]))

    def _iklan(self, klien, judul, slot):
        hasil = self.ok(klien, "POST", "/api/iklan", {"judul": judul})
        nomor = hasil["iklan"][-1]["id"]
        for satu in slot:
            jalur = f"/api/berkas?jenis=iklan&ref={nomor}&slot={satu}"
            self.assertEqual(200, klien.minta("POST", jalur, badan=PNG).status)

    def test_batas_harian_ditegakkan(self):
        bos = self.pemilik_tanpa_syarat_kreatif()
        self.gagal(400, bos, "PATCH", KAMPANYE, {"dana_harian": 300001})
        self.ok(bos, "PATCH", KAMPANYE, {"dana_harian": 300000})
        self.ok(bos, "PATCH", ATUR, {"batas_harian": 100000})
        self.gagal(400, bos, "PATCH", KAMPANYE, {"status": SETUJU})
        self.ok(bos, "PATCH", KAMPANYE, {"nama": "boleh"})
        self.ok(bos, "PATCH", KAMPANYE, {"dana_harian": 90000, "lama_hari": 3, "status": SETUJU})

    def test_persetujuan_lama_tidak_diubah_saat_batas_turun(self):
        bos = self.pemilik_tanpa_syarat_kreatif()
        self.ok(bos, "PATCH", KAMPANYE, {"dana_harian": 200000, "lama_hari": 3, "status": SETUJU})
        hasil = self.ok(bos, "PATCH", ATUR, {"batas_harian": 100000})
        self.assertEqual((200000, SETUJU), (hasil["kampanye"]["dana_harian"], hasil["kampanye"]["status"]))
        self.ok(bos, "PATCH", KAMPANYE, {"status": SETUJU})
        self.gagal(400, bos, "PATCH", KAMPANYE, {"dana_harian": 200000})
        self.ok(bos, "PATCH", KAMPANYE, {"status": "Menunggu dana"})
        self.gagal(400, bos, "PATCH", KAMPANYE, {"status": SETUJU})

    def test_dana_terkunci_setelah_disetujui(self):
        bos = self.pemilik_tanpa_syarat_kreatif()
        self.ok(bos, "PATCH", KAMPANYE, CUKUP)
        for data in ({"dana_harian": 200000}, {"lama_hari": 9}, {"dana_harian": None}):
            with self.subTest(data=data):
                self.gagal(409, bos, "PATCH", KAMPANYE, data)
        self.ok(bos, "PATCH", KAMPANYE, {"nama": "Nama baru"})
        self.ok(bos, "PATCH", KAMPANYE, {"dana_harian": 200000, "status": "Menunggu dana"})


if __name__ == "__main__":
    unittest.main()
