"""Angka dari API terkunci; kolom yang tidak diambil otomatis tetap bisa diisi."""

import unittest

from test_tarik import KasusTarik
from tiruan_layanan import KODE_IG, VIDEO, pasang_instagram, pasang_youtube
from konten import db, layanan_insight, waktu


class TesKunciInsight(KasusTarik):
    def satu(self, nomor: int, pf: str) -> dict:
        return next(k for k in self.ok(self.bos, "GET", "/api/semua")["konten"] if k["id"] == nomor)["tayang"][pf]

    def isi(self, nomor: int, pf: str, nilai: dict) -> dict:
        return {"jenis": "konten", "ref": nomor, "platform": pf, "nilai": nilai}

    def youtube(self) -> int:
        pasang_youtube(self.tiruan)
        nomor = self.tayang("yt", f"https://youtu.be/{VIDEO}")
        self.ambil(self.bos, "youtube")
        return nomor

    def test_angka_api_ditolak_untuk_pemilik_dan_tim(self):
        nomor = self.youtube()
        awal = self.satu(nomor, "yt")
        self.assertEqual({"view", "like", "komen"}, set(awal["insight_api"]))
        self.assertEqual({waktu.hari_ini()}, set(awal["insight_api"].values()))
        for klien in (self.bos, self.tim()):
            self.gagal(409, klien, "PUT", "/api/insight", self.isi(nomor, "yt", {"view": awal["insight"]["view"] + 1}))
        self.assertEqual(awal, self.satu(nomor, "yt"))

    def test_kolom_manual_tetap_bisa_dan_angka_api_bertahan(self):
        nomor = self.youtube()
        api = self.satu(nomor, "yt")["insight"]
        self.catat(nomor, "yt", {"tonton": 40, "subs": 2})
        self.assertEqual({**api, "tonton": 40, "subs": 2}, self.satu(nomor, "yt")["insight"])
        self.catat(nomor, "yt", {**api, "subs": 3})  # nilai API yang sama boleh ikut terkirim
        self.assertEqual({**api, "subs": 3}, self.satu(nomor, "yt")["insight"])
        self.ambil(self.bos, "youtube")
        self.assertEqual({**api, "subs": 3}, self.satu(nomor, "yt")["insight"])
        self.gagal(409, self.bos, "PUT", "/api/insight", self.isi(nomor, "yt", {"like": 999999}))

    def test_isian_manual_lama_terkunci_sesudah_diambil(self):
        pasang_instagram(self.tiruan)
        nomor = self.tayang("ig", f"https://www.instagram.com/reel/{KODE_IG}/")
        self.catat(nomor, "ig", {"reach": 1})
        self.assertEqual({}, self.satu(nomor, "ig")["insight_api"])
        self.ambil(self.bos, "instagram")
        self.assertIn("reach", self.satu(nomor, "ig")["insight_api"])
        self.gagal(409, self.bos, "PUT", "/api/insight", self.isi(nomor, "ig", {"reach": 1}))

    def test_nol_dari_api_tidak_mengunci_angka_manual(self):
        nomor = self.tayang("ig", "")
        self.catat(nomor, "ig", {"reach": 5})
        with db.sambungan(self.konfig.jalur_db) as con:
            layanan_insight.gabung_konten(con, nomor, "ig", {"reach": 0, "view": 0})
        self.assertEqual(({"reach": 5, "view": 0}, {"view"}),
                         (self.satu(nomor, "ig")["insight"], set(self.satu(nomor, "ig")["insight_api"])))
        self.catat(nomor, "ig", {"reach": 6})

    def test_belum_tayang_ditolak(self):
        nomor = self.tayang("tt", "", status="Draf")
        self.gagal(409, self.bos, "PUT", "/api/insight", self.isi(nomor, "tt", {"view": 1}))
        self.assertIsNone(self.satu(nomor, "tt")["insight"])

    def test_story_terkunci_kecuali_ketuk(self):
        tgl = waktu.hari_ini()
        with db.sambungan(self.konfig.jalur_db) as con:
            layanan_insight.gabung_story(con, tgl, {"view": 30, "balas": 2})
        dasar = {"jenis": "story", "ref": tgl}
        self.gagal(409, self.bos, "PUT", "/api/insight", {**dasar, "nilai": {"view": 31}})
        story = self.ok(self.bos, "PUT", "/api/insight", {**dasar, "nilai": {"ketuk": 4}})["story"][0]
        self.assertEqual({"view": 30, "balas": 2, "ketuk": 4}, story["insight"])
        self.assertEqual({"view", "balas"}, set(story["insight_api"]))


if __name__ == "__main__":
    unittest.main()
