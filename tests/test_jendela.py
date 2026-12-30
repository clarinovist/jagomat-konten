"""Jendela waktu ?sejak pada semua jawaban bentuk penuh."""

import unittest
from datetime import timedelta

from bantu import PNG, KasusServer
from konten import waktu


def lalu(hari: int) -> str:
    return (waktu.sekarang().date() - timedelta(days=hari)).isoformat()


class TesJendela(KasusServer):
    def setUp(self):
        super().setUp()
        self.sari = self.tim()

    def terbit(self, judul, tgl, platform=("ig",), tayang=("ig",), view=None) -> int:
        nomor = self.konten_baru(self.sari, judul=judul, tgl=tgl, platform=list(platform))["id"]
        for pf in tayang:
            self.ok(self.sari, "PUT", f"/api/konten/{nomor}/tayang/{pf}", {"status": "Sudah tayang"})
        if view:
            data = {"jenis": "konten", "ref": nomor, "platform": "ig",
                    "nilai": {"view": view, "reach": 1000, "simpan": view // 100}}
            self.ok(self.sari, "PUT", "/api/insight", data)
        return nomor

    def judul(self, hasil) -> set:
        return {k["judul"] for k in hasil["konten"]}

    def isi(self):
        self.terbit("lama", lalu(201))
        self.terbit("tepi", lalu(200))
        self.terbit("setengah", lalu(300), platform=("ig", "tt"))
        self.terbit("draf lama", lalu(300), tayang=())
        self.terbit("tanpa tgl", None)
        for tgl in (lalu(201), lalu(200)):
            self.ok(self.sari, "PATCH", f"/api/story/{tgl}", {})

    def test_bawaan_200_hari(self):
        self.isi()
        hasil = self.ok(self.sari, "GET", "/api/semua")
        self.assertEqual(lalu(200), hasil["sejak"])
        self.assertEqual({"tepi", "setengah", "draf lama", "tanpa tgl"}, self.judul(hasil))
        self.assertEqual([lalu(200)], [s["tgl"] for s in hasil["story"]])

    def test_sejak_dipakai_semua_jalur_bentuk_penuh(self):
        self.isi()
        q = f"?sejak={lalu(400)}"
        hasil = self.ok(self.sari, "GET", "/api/semua" + q)
        self.assertEqual((lalu(400), 2), (hasil["sejak"], len(hasil["story"])))
        self.assertIn("lama", self.judul(hasil))
        nomor = hasil["konten"][0]["id"]
        for metode, jalur, data in (
            ("POST", "/api/bank", {"jenis": "ide", "judul": "I"}), ("PATCH", f"/api/konten/{nomor}", {}),
            ("PATCH", "/api/aturan/home", {"rentang": 7}), ("PUT", f"/api/konten/{nomor}/tayang/ig", {}),
        ):
            with self.subTest(jalur=jalur):
                self.assertIn("lama", self.judul(self.ok(self.sari, metode, jalur + q, data)))
        unggah = self.sari.minta("POST", f"/api/berkas{q}&jenis=konten&ref={nomor}&nama=a.png", badan=PNG)
        self.assertEqual((200, lalu(400)), (unggah.status, unggah.json["sejak"]))
        self.assertEqual(1, unggah.json["penyimpanan"]["jumlah"])
        hasil = self.ok(self.sari, "GET", f"/api/semua?sejak={lalu(1)}")
        self.assertEqual({"setengah", "draf lama", "tanpa tgl"}, self.judul(hasil))

    def test_sejak_salah_400_dan_tidak_mengubah_apa_pun(self):
        for salah in ("2027-13-01", "kemarin", "", "20270101"):
            with self.subTest(salah=salah):
                self.gagal(400, self.sari, "GET", f"/api/semua?sejak={salah}")
                self.gagal(400, self.sari, "POST", f"/api/bank?sejak={salah}", {"jenis": "ide", "judul": "I"})
        self.assertEqual([], self.ok(self.sari, "GET", "/api/semua")["bank"])
        self.gagal(401, self.anonim, "GET", "/api/semua?sejak=salah")

    def test_pembanding_di_luar_jendela_tetap_dihitung(self):
        self.terbit("lama", lalu(400), view=1000)
        self.terbit("baru", lalu(10), view=3000)
        hasil = self.ok(self.sari, "GET", "/api/semua")
        self.assertEqual({"baru"}, self.judul(hasil))
        h = hasil["konten"][0]["tayang"]["ig"]["hasil"]
        self.assertEqual(("Winning", 3.0, 1), (h["label"], h["kali"], h["pembanding"]))


if __name__ == "__main__":
    unittest.main()
