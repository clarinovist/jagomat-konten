"""Syarat yang ditegakkan server: Terjadwal, Sudah tayang, dan bank konten."""

import unittest

from bantu import PNG, KasusServer
from konten.waktu import hari_ini


class KasusSyarat(KasusServer):
    def setUp(self):
        super().setUp()
        self.sari = self.tim()

    def aturan(self, data, fitur="jadwal"):
        self.ok(self.sari, "PATCH", f"/api/aturan/{fitur}", data)

    def unggah(self, konten_id, platform=""):
        jalur = f"/api/berkas?jenis=konten&ref={konten_id}&platform={platform}&nama=a.png"
        self.assertEqual(200, self.sari.minta("POST", jalur, badan=PNG).status)

    def siap(self, **isi) -> dict:
        """Konten yang memenuhi semua syarat bawaan."""
        konten = self.konten_baru(self.sari, **{"caption": "Halo Bunda", **isi})
        self.unggah(konten["id"])
        return konten

    def jalur(self, konten, pf="ig"):
        return f"/api/konten/{konten['id']}/tayang/{pf}"

    def jadwalkan(self, konten, pf="ig", **isi) -> dict:
        hasil = self.ok(self.sari, "PUT", self.jalur(konten, pf), {"status": "Terjadwal", **isi})
        return next(k for k in hasil["konten"] if k["id"] == konten["id"])["tayang"][pf]

    def tolak(self, konten, pf="ig", **isi) -> str:
        return self.gagal(400, self.sari, "PUT", self.jalur(konten, pf), {"status": "Terjadwal", **isi})

    def status(self, konten, pf="ig") -> str:
        hasil = self.ok(self.sari, "GET", "/api/semua")
        return next(k for k in hasil["konten"] if k["id"] == konten["id"])["tayang"][pf]["status"]


class TesTerjadwal(KasusSyarat):
    def test_memenuhi_syarat(self):
        self.assertEqual("Terjadwal", self.jadwalkan(self.siap())["status"])

    def test_tanpa_berkas(self):
        konten = self.konten_baru(self.sari, caption="Halo")
        self.assertIn("berkas", self.tolak(konten))
        self.assertEqual("Draf", self.status(konten))
        self.aturan({"syarat": {"berkas": False}})
        self.jadwalkan(konten)

    def test_berkas_milik_platform_cukup_untuk_platform_itu_saja(self):
        konten = self.konten_baru(self.sari, caption="Halo")
        self.unggah(konten["id"], "tt")
        self.assertIn("berkas", self.tolak(konten, "ig"))
        self.jadwalkan(konten, "tt")

    def test_tanpa_caption_dan_caption_dari_permintaan_dihitung(self):
        konten = self.siap(caption="")
        self.assertIn("caption", self.tolak(konten))
        self.assertEqual("Terjadwal", self.jadwalkan(konten, caption="Khusus IG")["status"])
        self.assertIn("caption", self.tolak(konten, "tt"))

    def test_caption_khusus_yang_dikosongkan_kembali_ke_konten(self):
        konten = self.siap(caption="")
        self.ok(self.sari, "PUT", self.jalur(konten), {"caption": "Ada"})
        self.assertIn("caption", self.tolak(konten, caption=""))

    def test_pin(self):
        self.aturan({"syarat": {"pin": True}})
        konten = self.siap()
        self.assertIn("pin", self.tolak(konten))
        self.jadwalkan(konten, pin="Tanya apa?")

    def test_hashtag(self):
        konten = self.siap(tags="#a #b #c", caption="Isi #d #e #f")
        self.assertIn("hashtag", self.tolak(konten))
        self.jadwalkan(konten, caption="Isi #d #e")
        self.aturan({"maks_hashtag": 0})
        self.assertIn("hashtag", self.tolak(konten, "tt"))

    def test_hashtag_menempel_dihitung_dan_jangkar_tautan_tidak(self):
        konten = self.siap(tags="", caption="#a#b#c#d#e#f")
        self.assertIn("hashtag", self.tolak(konten))
        self.jadwalkan(konten, caption="#a #b #c #d #e https://contoh.test/p#bagian")

    def test_kata_dihindari_utuh_tanpa_beda_huruf(self):
        konten = self.siap(caption="Cara memastikan hasilnya")
        self.jadwalkan(konten)
        for caption in ("Anak PASTI bisa", "pasti!", "Kami  Mendiagnosis\nLengkap", "Sudah ditinjau guru."):
            with self.subTest(caption=caption):
                self.tolak(konten, "tt", caption=caption)
        self.assertIn("pasti", self.tolak(konten, "tt", pin="Hasil pasti"))
        self.jadwalkan(konten, "tt", caption="Kepastian dan pastinya")

    def test_kata_dengan_karakter_khusus_dicocokkan_harfiah(self):
        self.aturan({"kata_dihindari": ["100%", "a.b"]})
        konten = self.siap(caption="axb 1000")
        self.jadwalkan(konten)
        self.tolak(konten, "tt", caption="Pasti 100% benar")

    def test_pesan_menyebut_semua_yang_kurang(self):
        self.aturan({"syarat": {"pin": True}, "maks_hashtag": 0})
        konten = self.konten_baru(self.sari, tags="#a")
        pesan = self.tolak(konten)
        for bagian in ("berkas", "caption", "pin", "hashtag"):
            self.assertIn(bagian, pesan)

    def test_sudah_terjadwal_tidak_diperiksa_ulang(self):
        konten = self.siap()
        self.jadwalkan(konten)
        self.jadwalkan(konten, caption="pasti")

    def test_ditolak_tidak_menyimpan_apa_pun(self):
        konten = self.siap()
        self.tolak(konten, caption="pasti", link="https://contoh.test/x")
        hasil = self.ok(self.sari, "GET", "/api/semua")["konten"][0]["tayang"]["ig"]
        self.assertEqual(("Draf", None, ""), (hasil["status"], hasil["caption"], hasil["link"]))


class TesSudahTayang(KasusSyarat):
    def tayang(self, konten, **isi):
        return self.sari.minta("PUT", self.jalur(konten), {"status": "Sudah tayang", **isi})

    def test_boleh_tanpa_berkas_dan_caption(self):
        konten = self.konten_baru(self.sari, caption="pasti")
        self.assertEqual(200, self.tayang(konten).status)

    def test_menuntut_link_bila_syarat_link_aktif(self):
        self.aturan({"syarat": {"link": True}})
        konten = self.konten_baru(self.sari)
        jawab = self.tayang(konten)
        self.assertEqual(400, jawab.status)
        self.assertIn("link", jawab.json["galat"])
        self.assertEqual(200, self.tayang(konten, link="https://contoh.test/p").status)

    def test_link_bukan_syarat_terjadwal(self):
        self.aturan({"syarat": {"link": True}})
        self.jadwalkan(self.siap())


class TesBank(KasusSyarat):
    def bank(self, **isi) -> dict:
        return self.ok(self.sari, "POST", "/api/bank", {"jenis": "ide", "judul": "J", **isi})["bank"][0]

    def test_kelompok_dan_dibuat(self):
        butir = self.bank()
        self.assertEqual(("", hari_ini()), (butir["kelompok"], butir["dibuat"]))
        self.assertEqual("Soal tebak", self.bank(kelompok="Soal tebak")["kelompok"])
        jalur = f"/api/bank/{butir['id']}"
        hasil = self.ok(self.sari, "PATCH", jalur, {"kelompok": "Drama belajar"})["bank"]
        self.assertEqual("Drama belajar", hasil[1]["kelompok"])
        self.gagal(400, self.sari, "PATCH", jalur, {"dibuat": "2020-01-01"})
        self.gagal(400, self.sari, "POST", "/api/bank", {"jenis": "ide", "judul": "J", "kelompok": "x" * 51})

    def test_referensi_wajib_link(self):
        data = {"jenis": "ref", "judul": "Acuan"}
        self.assertIn("link", self.gagal(400, self.sari, "POST", "/api/bank", data))
        self.gagal(400, self.sari, "POST", "/api/bank", {**data, "link": ""})
        self.assertEqual([], self.ok(self.sari, "GET", "/api/semua")["bank"])
        self.aturan({"ref_wajib_link": False}, "bank")
        self.ok(self.sari, "POST", "/api/bank", data)

    def test_ide_wajib_catatan_hanya_bila_diaktifkan(self):
        lama = self.bank()
        self.aturan({"ide_wajib_catatan": True}, "bank")
        data = {"jenis": "ide", "judul": "Baru"}
        self.assertIn("catatan", self.gagal(400, self.sari, "POST", "/api/bank", data))
        self.gagal(400, self.sari, "POST", "/api/bank", {**data, "catatan": "  "})
        self.bank(catatan="ada")
        self.ok(self.sari, "PATCH", f"/api/bank/{lama['id']}", {"judul": "Tetap boleh"})


if __name__ == "__main__":
    unittest.main()
