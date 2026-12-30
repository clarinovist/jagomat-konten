"""Akun tim dan ganti sandi."""

import threading
import unittest

from bantu import SANDI, SANDI_BARU, KasusServer


class TesAkun(KasusServer):
    def _akun(self, klien, nama):
        return next(a for a in self.ok(klien, "GET", "/api/akun")["akun"] if a["nama"] == nama)

    def test_hanya_pemilik(self):
        data = {"nama": "Baru", "peran": "pemilik", "sandi": SANDI}
        for klien in (self.tim(), self.token()):
            self.gagal(403, klien, "GET", "/api/akun")
            self.gagal(403, klien, "POST", "/api/akun", data)
            self.gagal(403, klien, "PATCH", "/api/akun/1", {"peran": "pemilik"})

    def test_buat_dan_daftar_tanpa_sandi(self):
        bos = self.pemilik()
        jawab = bos.minta("POST", "/api/akun", {"nama": "Sari", "peran": "tim", "sandi": SANDI_BARU})
        self.assertEqual(200, jawab.status, jawab.isi)
        self.assertNotIn(SANDI_BARU.encode(), jawab.isi)
        self.assertNotIn(b"scrypt", jawab.isi)
        sari = self._akun(bos, "Sari")
        self.assertEqual({"id", "nama", "peran", "aktif", "terakhir_masuk"}, set(sari))
        self.assertIsNone(sari["terakhir_masuk"])
        self.masuk("Sari", SANDI_BARU)
        self.assertTrue(self._akun(bos, "Sari")["terakhir_masuk"].endswith("+07:00"))

    def test_nama_unik_dan_aturan_isian(self):
        bos = self.pemilik()
        self.gagal(409, bos, "POST", "/api/akun", {"nama": "bos", "peran": "tim", "sandi": SANDI})
        for salah in ({"sandi": "pendek"}, {"sandi": "x" * 201}, {"peran": "admin"}, {"nama": "  "},
                      {"ekstra": 1}):
            with self.subTest(salah=list(salah)):
                data = {"nama": "Ani", "peran": "tim", "sandi": SANDI, **salah}
                self.gagal(400, bos, "POST", "/api/akun", data)
        self.gagal(404, bos, "PATCH", "/api/akun/999", {"aktif": False})
        self.gagal(400, bos, "PATCH", "/api/akun/1", {"aktif": 0})

    def test_pemilik_aktif_terakhir_dilindungi(self):
        bos = self.pemilik()
        nomor = self._akun(bos, "Bos")["id"]
        self.gagal(409, bos, "PATCH", f"/api/akun/{nomor}", {"aktif": False})
        self.gagal(409, bos, "PATCH", f"/api/akun/{nomor}", {"peran": "tim"})
        self.ok(bos, "PATCH", f"/api/akun/{nomor}", {"peran": "pemilik", "aktif": True})
        self.buat_akun("Dua", "pemilik")
        self.ok(bos, "PATCH", f"/api/akun/{nomor}", {"peran": "tim"})
        self.gagal(401, bos, "GET", "/api/akun")
        self.gagal(403, self.masuk("Bos"), "GET", "/api/akun")

    def test_dua_pemilik_saling_menurunkan_serentak_tetap_satu(self):
        self.buat_akun("Bos", "pemilik")
        self.buat_akun("Dua", "pemilik")
        klien = {"Bos": self.masuk("Bos"), "Dua": self.masuk("Dua")}
        nomor = {a["nama"]: a["id"] for a in self.ok(klien["Bos"], "GET", "/api/akun")["akun"]}
        hasil = []
        utas = [
            threading.Thread(target=lambda a=a, b=b: hasil.append(
                klien[a].minta("PATCH", f"/api/akun/{nomor[b]}", {"aktif": False}).status))
            for a, b in (("Bos", "Dua"), ("Dua", "Bos"))
        ]
        for satu in utas:
            satu.start()
        for satu in utas:
            satu.join()
        self.assertEqual(1, hasil.count(200), hasil)
        self.assertIn(sorted(hasil)[1], (401, 409))

    def test_sandi_peran_dan_nonaktif_mencabut_sesi(self):
        bos = self.pemilik()
        self.buat_akun("Sari")
        nomor = self._akun(bos, "Sari")["id"]
        for ubah, sandi in (({"sandi": SANDI_BARU}, SANDI), ({"peran": "pemilik"}, SANDI_BARU),
                            ({"aktif": False}, SANDI_BARU)):
            with self.subTest(ubah=list(ubah)):
                sari = self.masuk("Sari", sandi)
                self.ok(bos, "PATCH", f"/api/akun/{nomor}", ubah)
                self.gagal(401, sari, "GET", "/api/semua")

    def test_tanpa_perubahan_sesi_tetap(self):
        bos = self.pemilik()
        sari = self.tim()
        nomor = self._akun(bos, "Sari")["id"]
        self.ok(bos, "PATCH", f"/api/akun/{nomor}", {"peran": "tim", "aktif": True})
        self.ok(sari, "GET", "/api/semua")

    def test_akun_nonaktif_pesannya_sama_dengan_sandi_salah(self):
        bos = self.pemilik()
        self.buat_akun("Sari")
        self.ok(bos, "PATCH", f"/api/akun/{self._akun(bos, 'Sari')['id']}", {"aktif": False})
        nonaktif = self.gagal(401, self.anonim, "POST", "/api/masuk", {"nama": "Sari", "sandi": SANDI})
        salah = self.gagal(401, self.anonim, "POST", "/api/masuk", {"nama": "Bos", "sandi": SANDI_BARU})
        self.assertEqual(salah, nonaktif)


class TesGantiSandi(KasusServer):
    def test_ganti_sandi_mencabut_sesi_lain_saja(self):
        ini = self.tim()
        lain = self.masuk("Sari")
        jawab = ini.minta("POST", "/api/sandi", {"lama": SANDI, "baru": SANDI_BARU})
        self.assertEqual(200, jawab.status, jawab.isi)
        self.assertNotIn(SANDI_BARU.encode(), jawab.isi)
        self.ok(ini, "GET", "/api/semua")
        self.gagal(401, lain, "GET", "/api/semua")
        self.gagal(401, self.anonim, "POST", "/api/masuk", {"nama": "Sari", "sandi": SANDI})
        self.masuk("Sari", SANDI_BARU)

    def test_salah_isian_dan_token(self):
        sari = self.tim()
        self.gagal(400, sari, "POST", "/api/sandi", {"lama": "x" * 12, "baru": SANDI_BARU})
        self.gagal(400, sari, "POST", "/api/sandi", {"lama": SANDI, "baru": "pendek"})
        self.gagal(400, sari, "POST", "/api/sandi", {"baru": SANDI_BARU})
        self.gagal(403, self.token(), "POST", "/api/sandi", {"lama": SANDI, "baru": SANDI_BARU})

    def test_dibatasi_seperti_masuk(self):
        sari = self.tim()
        for _ in range(5):
            self.gagal(400, sari, "POST", "/api/sandi", {"lama": "x" * 12, "baru": SANDI_BARU})
        self.gagal(429, sari, "POST", "/api/sandi", {"lama": SANDI, "baru": SANDI_BARU})


if __name__ == "__main__":
    unittest.main()
