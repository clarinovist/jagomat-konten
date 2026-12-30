"""Pengaturan, peran pada kampanye, dan batas dana harian."""

import unittest

from bantu import KasusServer

KAMPANYE = "/api/kampanye"
ATUR = "/api/pengaturan"
SETUJU = "Dana disetujui"


class TesPengaturan(KasusServer):
    def test_bawaan(self):
        hasil = self.ok(self.tim(), "GET", "/api/semua")
        atur = hasil["pengaturan"]
        self.assertEqual(["19.00", "19.00", "16.00"], [atur["bawaan"][b]["jam"] for b in ("reels", "feed", "soal")])
        self.assertEqual("12.00", atur["story_jam"])
        self.assertEqual(7, len(atur["tema_story"]))
        self.assertEqual(300000, atur["iklan"]["batas_harian"])
        self.assertEqual("https://jagomat.id/daftar?dari=ig", atur["iklan"]["link"])
        self.assertEqual({"r2", "instagram", "tiktok", "youtube", "meta"}, set(atur["sambungan"]))
        self.assertFalse(any(atur["sambungan"].values()))
        self.assertEqual({"terpakai_byte": 0, "jumlah": 0}, hasil["penyimpanan"])

    def test_hanya_pemilik(self):
        for klien in (self.tim(), self.token()):
            self.gagal(403, klien, "PATCH", ATUR, {"story_jam": "13.00"})

    def test_sebagian_digabung(self):
        bos = self.pemilik()
        data = {"bawaan": {"reels": {"jam": "20.00"}}, "profil": {"ig": "https://instagram.com/contoh"}}
        atur = self.ok(bos, "PATCH", ATUR, data)["pengaturan"]
        atur = self.ok(bos, "PATCH", ATUR, {"story_jam": "13.00"})["pengaturan"]
        self.assertEqual("20.00", atur["bawaan"]["reels"]["jam"])
        self.assertTrue(atur["bawaan"]["reels"]["tags"].startswith("#belajar"))
        self.assertEqual(("https://instagram.com/contoh", "", "13.00"),
                         (atur["profil"]["ig"], atur["profil"]["tt"], atur["story_jam"]))
        self.ok(bos, "PATCH", ATUR, atur)

    def test_validasi_ketat(self):
        bos = self.pemilik()
        tema = {"tema": "a", "catatan": "b"}
        for salah in (
            {"kunci_api": "x"}, {"bawaan": {"story": {}}}, {"bawaan": {"reels": {"jam": "25.00"}}},
            {"tema_story": [tema] * 6}, {"tema_story": [tema] * 8}, {"tema_story": [{"tema": "a"}] * 7},
            {"tema_story": [{**tema, "x": 1}] * 7}, {"profil": {"ig": "ftp://x"}}, {"profil": {"fb": ""}},
            {"iklan": {"batas_harian": -1}}, {"iklan": {"batas_harian": "1"}}, {"iklan": {"token": "x"}},
            {"sambungan": {"meta": True}}, {"sambungan": {"r2": True, "instagram": False, "tiktok": False,
                                                         "youtube": False, "meta": False}},
        ):
            with self.subTest(salah=salah):
                self.gagal(400, bos, "PATCH", ATUR, salah)
        self.assertEqual(300000, self.ok(bos, "GET", "/api/semua")["pengaturan"]["iklan"]["batas_harian"])

    def test_bawaan_dipakai_data_baru_saja(self):
        bos = self.pemilik()
        lama = self.konten_baru(bos, bentuk="soal", platform=["yt"])
        self.assertEqual("16.00", lama["jam"])
        self.ok(bos, "PATCH", "/api/story/2027-01-04", {})
        self.ok(bos, "PATCH", ATUR, {
            "bawaan": {"soal": {"jam": "17.00", "tags": "#baru"}}, "story_jam": "09.00",
            "tema_story": [{"tema": f"T{i}", "catatan": f"C{i}"} for i in range(7)],
            "iklan": {"link": "https://contoh.test/daftar"},
        })
        baru = self.konten_baru(bos, bentuk="soal", platform=["yt"])
        self.assertEqual(("17.00", "#baru"), (baru["jam"], baru["tags"]))
        dikirim = self.konten_baru(bos, bentuk="soal", platform=["yt"], jam="08.00", tags="")
        self.assertEqual(("08.00", ""), (dikirim["jam"], dikirim["tags"]))
        hasil = self.ok(bos, "PATCH", "/api/story/2027-01-10", {})
        self.assertEqual([("12.00", "Soal 1 menit"), ("09.00", "T6")], [(s["jam"], s["tema"]) for s in hasil["story"]])
        tetap = next(k for k in hasil["konten"] if k["id"] == lama["id"])
        self.assertEqual(("16.00", lama["tags"]), (tetap["jam"], tetap["tags"]))
        iklan = self.ok(bos, "POST", "/api/iklan", {"judul": "A"})["iklan"][0]
        self.assertEqual("https://contoh.test/daftar", iklan["link"])
        kosong = self.ok(bos, "POST", "/api/iklan", {"judul": "B", "link": ""})["iklan"][1]
        self.assertEqual("", kosong["link"])


class TesKampanye(KasusServer):
    def test_tim_dan_token_tidak_bisa_menyetujui_dana(self):
        for klien in (self.tim(), self.token()):
            self.ok(klien, "PATCH", KAMPANYE, {"nama": "Uji", "tujuan": "t", "pesan": ["a", "b"]})
            for data in ({"status": SETUJU}, {"dana_harian": 1000}, {"lama_hari": 3}, {"nama": "x", "status": "Jalan"}):
                self.gagal(403, klien, "PATCH", KAMPANYE, data)

    def test_setuju_batal_dan_jalan_409(self):
        bos = self.pemilik()
        hasil = self.ok(bos, "PATCH", KAMPANYE, {"dana_harian": 200000, "lama_hari": 5, "status": SETUJU})
        self.assertEqual(SETUJU, hasil["kampanye"]["status"])
        self.gagal(409, bos, "PATCH", KAMPANYE, {"status": "Jalan"})
        self.gagal(400, bos, "PATCH", KAMPANYE, {"status": "Selesai"})
        self.ok(bos, "PATCH", KAMPANYE, {"status": "Menunggu dana"})

    def test_setuju_butuh_dana_dan_lama(self):
        bos = self.pemilik()
        for data in ({}, {"dana_harian": 100000}, {"lama_hari": 3}, {"dana_harian": 0, "lama_hari": 3}):
            with self.subTest(data=data):
                self.gagal(400, bos, "PATCH", KAMPANYE, {**data, "status": SETUJU})
        self.ok(bos, "PATCH", KAMPANYE, {"dana_harian": 100000, "lama_hari": 3})
        self.ok(bos, "PATCH", KAMPANYE, {"status": SETUJU})

    def test_dana_terkunci_setelah_disetujui(self):
        bos = self.pemilik()
        self.ok(bos, "PATCH", KAMPANYE, {"dana_harian": 100000, "lama_hari": 3, "status": SETUJU})
        for data in ({"dana_harian": 200000}, {"lama_hari": 9}, {"dana_harian": None}):
            with self.subTest(data=data):
                self.gagal(409, bos, "PATCH", KAMPANYE, data)
        self.ok(bos, "PATCH", KAMPANYE, {"nama": "Nama baru"})
        self.ok(bos, "PATCH", KAMPANYE, {"dana_harian": 200000, "status": "Menunggu dana"})

    def test_batas_harian_ditegakkan(self):
        bos = self.pemilik()
        self.gagal(400, bos, "PATCH", KAMPANYE, {"dana_harian": 300001})
        self.ok(bos, "PATCH", KAMPANYE, {"dana_harian": 300000})
        self.ok(bos, "PATCH", ATUR, {"iklan": {"batas_harian": 100000}})
        self.gagal(400, bos, "PATCH", KAMPANYE, {"status": SETUJU})
        self.ok(bos, "PATCH", KAMPANYE, {"nama": "boleh"})
        self.ok(bos, "PATCH", KAMPANYE, {"dana_harian": 90000, "lama_hari": 3, "status": SETUJU})

    def test_persetujuan_lama_tidak_diubah_saat_batas_turun(self):
        bos = self.pemilik()
        self.ok(bos, "PATCH", KAMPANYE, {"dana_harian": 200000, "lama_hari": 3, "status": SETUJU})
        hasil = self.ok(bos, "PATCH", ATUR, {"iklan": {"batas_harian": 100000}})
        self.assertEqual((200000, SETUJU), (hasil["kampanye"]["dana_harian"], hasil["kampanye"]["status"]))
        self.ok(bos, "PATCH", KAMPANYE, {"status": SETUJU})
        self.gagal(400, bos, "PATCH", KAMPANYE, {"dana_harian": 200000})
        self.ok(bos, "PATCH", KAMPANYE, {"status": "Menunggu dana"})
        self.gagal(400, bos, "PATCH", KAMPANYE, {"status": SETUJU})


if __name__ == "__main__":
    unittest.main()
