"""Aturan per fitur: bawaan, peran, penggabungan, validasi, dan pemakaian pada data baru."""

import unittest

from bantu import KasusServer

UMUM = "#belajarmatematika #anaksd #orangtuasd #temanibelajar"
SOAL = "#soalmatematika #matematikasd #olimpiadematematika"
FITUR = ("home", "jadwal", "story", "evaluasi", "bank", "iklan")


class KasusAturan(KasusServer):
    def aturan(self, klien, fitur, data) -> dict:
        return self.ok(klien, "PATCH", f"/api/aturan/{fitur}", data)["aturan"][fitur]

    def baca(self, klien) -> dict:
        return self.ok(klien, "GET", "/api/semua")


class TesBawaan(KasusAturan):
    def test_bentuk_semua(self):
        hasil = self.baca(self.tim())
        self.assertNotIn("pengaturan", hasil)
        self.assertNotIn("target", hasil)
        self.assertEqual({f: None for f in FITUR}, hasil["aturan_diubah"])
        self.assertEqual({"r2", "instagram", "tiktok", "youtube", "analitik", "meta"}, set(hasil["sambungan"]))
        self.assertFalse(any(hasil["sambungan"].values()))
        self.assertEqual({"terpakai_byte": 0, "jumlah": 0}, hasil["penyimpanan"])

    def test_nilai_bawaan(self):
        aturan = self.baca(self.tim())["aturan"]
        self.assertEqual({"rentang": 30, "target": {"ig": None, "tt": None, "yt": None},
                          "profil": {"ig": "", "tt": "", "yt": ""}, "catat_hari": 0}, aturan["home"])
        jadwal = aturan["jadwal"]
        self.assertEqual({"jam": "19.00", "tags": UMUM, "hari": [1]}, jadwal["bentuk"]["reels"])
        self.assertEqual({"jam": "19.00", "tags": UMUM, "hari": [3]}, jadwal["bentuk"]["feed"])
        self.assertEqual({"jam": "16.00", "tags": SOAL, "hari": [2]}, jadwal["bentuk"]["soal"])
        self.assertEqual((1, 5, 5), (jadwal["maks_per_hari"], jadwal["ingat_draf"], jadwal["maks_hashtag"]))
        self.assertEqual({"berkas": True, "caption": True, "pin": False, "link": False}, jadwal["syarat"])
        self.assertEqual(["pasti", "dijamin", "menjamin", "mendiagnosis lengkap", "menemukan semua kelemahan",
                          "ditinjau Guru"], jadwal["kata_dihindari"])
        self.assertEqual(3, len(jadwal["pengingat"]))
        self._bawaan_lain(aturan)

    def _bawaan_lain(self, aturan):
        story = aturan["story"]
        self.assertEqual(("12.00", [0, 1, 2, 3, 4, 5, 6], 3), (story["jam"], story["hari"], story["ingat_aset"]))
        self.assertEqual(7, len(story["tema"]))
        self.assertEqual({"ukuran": {"ig": "bagi", "tt": "bagi", "yt": "tonton"}, "kali": 1.5, "min_tayangan": 500,
                          "min_konten": 5, "baca_hari": 7, "hari": 0, "tawarkan_iklan": True}, aturan["evaluasi"])
        self.assertEqual({"kelompok": ["Guru menjawab", "Drama belajar", "Komedi grup WA", "Soal tebak",
                                       "SASMO", "OSN"], "stok": 8, "basi_hari": 60, "jeda_ulang": 60, "ide_wajib_catatan": False, "ref_wajib_link": True,
                          "pengingat": "Tiru polanya, bukan gambar, musik, atau kalimatnya."}, aturan["bank"])
        self.assertEqual({"batas_harian": 300000, "link": "https://jagomat.id/daftar?dari=ig", "tombol": "Daftar",
                          "pembeda": "pesan", "lama_min": 3, "kreatif_min": 3, "target_biaya": 25000,
                          "tinjau_biaya": 75000}, aturan["iklan"])

    def test_jalur_lama_dan_fitur_asing_404(self):
        bos = self.pemilik()
        self.gagal(404, bos, "PATCH", "/api/pengaturan", {})
        self.gagal(404, bos, "PUT", "/api/target", {"platform": "ig", "jumlah": 1})
        self.gagal(404, bos, "PATCH", "/api/aturan/akun", {})
        self.gagal(401, self.anonim, "PATCH", "/api/aturan/home", {"rentang": 7})


class TesUbah(KasusAturan):
    def test_tim_dan_token_boleh_mengubah_dan_tercatat(self):
        for klien, nama in ((self.tim(), "Sari"), (self.token(), "claude")):
            with self.subTest(nama=nama):
                self.assertEqual(7, self.aturan(klien, "home", {"rentang": 7})["rentang"])
                catatan = self.baca(klien)["aturan_diubah"]
                self.assertEqual(nama, catatan["home"]["oleh"])
                self.assertTrue(catatan["home"]["kapan"].endswith("+07:00"))
                self.assertIsNone(catatan["jadwal"])

    def test_objek_digabung_daftar_diganti(self):
        sari = self.tim()
        self.aturan(sari, "jadwal", {"bentuk": {"reels": {"jam": "20.00"}}, "syarat": {"pin": True}})
        jadwal = self.aturan(sari, "jadwal", {"kata_dihindari": ["gratis"], "maks_per_hari": 2})
        self.assertEqual({"jam": "20.00", "tags": UMUM, "hari": [1]}, jadwal["bentuk"]["reels"])
        self.assertEqual({"berkas": True, "caption": True, "pin": True, "link": False}, jadwal["syarat"])
        self.assertEqual((["gratis"], 2), (jadwal["kata_dihindari"], jadwal["maks_per_hari"]))
        self.assertEqual(jadwal, self.aturan(sari, "jadwal", jadwal))

    def test_batas_harian_hanya_pemilik(self):
        for klien in (self.tim(), self.token()):
            self.gagal(403, klien, "PATCH", "/api/aturan/iklan", {"batas_harian": 1})
            self.gagal(403, klien, "PATCH", "/api/aturan/iklan", {"tombol": "Coba", "batas_harian": 300000})
            hasil = self.baca(klien)
            self.assertEqual(("Daftar", 300000), (hasil["aturan"]["iklan"]["tombol"],
                                                  hasil["aturan"]["iklan"]["batas_harian"]))
            self.assertIsNone(hasil["aturan_diubah"]["iklan"])
            self.assertEqual("Coba", self.aturan(klien, "iklan", {"tombol": "Coba"})["tombol"])
            self.ok(klien, "DELETE", "/api/aturan/iklan")
        self.assertEqual(5, self.aturan(self.pemilik(), "iklan", {"batas_harian": 5})["batas_harian"])

    def test_hapus_oleh_tim_tidak_mengubah_batas_harian(self):
        bos, sari = self.pemilik(), self.tim()
        self.aturan(bos, "iklan", {"batas_harian": 100000, "tombol": "Coba"})
        hasil = self.ok(sari, "DELETE", "/api/aturan/iklan")
        self.assertEqual((100000, "Daftar"), (hasil["aturan"]["iklan"]["batas_harian"],
                                              hasil["aturan"]["iklan"]["tombol"]))
        self.assertEqual("Sari", hasil["aturan_diubah"]["iklan"]["oleh"])
        hasil = self.ok(bos, "DELETE", "/api/aturan/iklan")
        self.assertEqual(300000, hasil["aturan"]["iklan"]["batas_harian"])
        self.assertIsNone(hasil["aturan_diubah"]["iklan"])

    def test_hapus_tanpa_perubahan_tidak_mengganti_pencatat(self):
        bos, sari = self.pemilik(), self.tim()
        self.aturan(bos, "iklan", {"batas_harian": 100000})
        hasil = self.ok(sari, "DELETE", "/api/aturan/iklan")
        self.assertEqual("Bos", hasil["aturan_diubah"]["iklan"]["oleh"])

    def test_hapus_kembali_ke_bawaan(self):
        sari = self.tim()
        self.aturan(sari, "home", {"rentang": 90, "target": {"ig": 1000}})
        hasil = self.ok(sari, "DELETE", "/api/aturan/home")
        self.assertEqual((30, None), (hasil["aturan"]["home"]["rentang"], hasil["aturan"]["home"]["target"]["ig"]))
        self.assertIsNone(hasil["aturan_diubah"]["home"])

    def test_kunci_asing_dan_nilai_buruk_400(self):
        bos = self.pemilik()
        tema = {"tema": "a", "catatan": "b"}
        for fitur, salah in (
            ("home", {"x": 1}), ("home", {"rentang": 15}), ("home", {"rentang": "30"}), ("home", {"catat_hari": 7}),
            ("home", {"target": {"fb": 1}}), ("home", {"profil": {"ig": "ftp://x"}}),
            ("jadwal", {"bentuk": {"story": {}}}), ("jadwal", {"bentuk": {"reels": {"x": 1}}}),
            ("jadwal", {"bentuk": {"reels": {"hari": [7]}}}), ("jadwal", {"bentuk": {"reels": {"hari": [1, 1]}}}),
            ("jadwal", {"maks_per_hari": 0}), ("jadwal", {"ingat_draf": 31}), ("jadwal", {"maks_hashtag": -1}),
            ("jadwal", {"syarat": {"berkas": 1}}), ("jadwal", {"syarat": {"judul": True}}),
            ("jadwal", {"kata_dihindari": [""]}), ("jadwal", {"kata_dihindari": ["x" * 101]}),
            ("jadwal", {"kata_dihindari": ["a"] * 101}), ("jadwal", {"pengingat": ["a"] * 21}),
            ("story", {"tema": [tema] * 6}), ("story", {"tema": [tema] * 8}), ("story", {"tema": [{"tema": "a"}] * 7}),
            ("story", {"tema": [{**tema, "x": 1}] * 7}), ("story", {"ingat_aset": 31}), ("story", {"jam": "25.00"}),
            ("evaluasi", {"ukuran": {"yt": "bagi"}}), ("evaluasi", {"ukuran": {"ig": "tonton"}}),
            ("evaluasi", {"kali": 0.5}), ("evaluasi", {"min_konten": 0}), ("evaluasi", {"baca_hari": 61}),
            ("evaluasi", {"tawarkan_iklan": "ya"}), ("bank", {"kelompok": ["a"] * 21}),
            ("bank", {"kelompok": ["x" * 51]}), ("bank", {"stok": 1001}), ("bank", {"basi_hari": 0}),
            ("iklan", {"pembeda": "harga"}), ("iklan", {"lama_min": 0}), ("iklan", {"kreatif_min": 21}),
            ("iklan", {"batas_harian": -1}), ("iklan", {"kunci_api": "x"}),
        ):
            with self.subTest(fitur=fitur, salah=str(salah)[:60]):
                self.gagal(400, bos, "PATCH", f"/api/aturan/{fitur}", salah)
        self.assertEqual({f: None for f in FITUR}, self.baca(bos)["aturan_diubah"])


class TesDipakai(KasusAturan):
    def test_bawaan_dipakai_data_baru_saja(self):
        sari = self.tim()
        lama = self.konten_baru(sari, bentuk="soal", platform=["yt"])
        self.assertEqual(("16.00", SOAL), (lama["jam"], lama["tags"]))
        self.ok(sari, "PATCH", "/api/story/2027-01-04", {})
        self._ubah_bawaan(sari)
        baru = self.konten_baru(sari, bentuk="soal", platform=["yt"])
        self.assertEqual(("17.00", "#baru"), (baru["jam"], baru["tags"]))
        dikirim = self.konten_baru(sari, bentuk="soal", platform=["yt"], jam="08.00", tags="")
        self.assertEqual(("08.00", ""), (dikirim["jam"], dikirim["tags"]))
        hasil = self.ok(sari, "PATCH", "/api/story/2027-01-10", {})
        self.assertEqual([("12.00", "Soal 1 menit"), ("09.00", "T6")], [(s["jam"], s["tema"]) for s in hasil["story"]])
        tetap = next(k for k in hasil["konten"] if k["id"] == lama["id"])
        self.assertEqual(("16.00", SOAL), (tetap["jam"], tetap["tags"]))
        self._iklan_baru(sari)

    def _ubah_bawaan(self, klien):
        self.aturan(klien, "jadwal", {"bentuk": {"soal": {"jam": "17.00", "tags": "#baru"}}})
        tema = [{"tema": f"T{i}", "catatan": f"C{i}"} for i in range(7)]
        self.aturan(klien, "story", {"jam": "09.00", "tema": tema})
        self.aturan(klien, "iklan", {"link": "https://contoh.test/daftar", "tombol": "Coba"})

    def _iklan_baru(self, klien):
        iklan = self.ok(klien, "POST", "/api/iklan", {"judul": "A"})["iklan"][0]
        self.assertEqual(("https://contoh.test/daftar", "Coba"), (iklan["link"], iklan["tombol"]))
        kosong = self.ok(klien, "POST", "/api/iklan", {"judul": "B", "link": "", "tombol": ""})["iklan"][1]
        self.assertEqual(("", ""), (kosong["link"], kosong["tombol"]))


if __name__ == "__main__":
    unittest.main()
