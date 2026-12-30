"""Kelompok konten, pakai ulang, arsip, dan buka satu konten."""

import unittest

from bantu import JPG, MP4, PNG, KasusServer


class KasusUlang(KasusServer):
    def setUp(self):
        super().setUp()
        self.sari = self.tim()

    def unggah(self, nomor, isi=PNG, platform="", nama="a.png"):
        jalur = f"/api/berkas?jenis=konten&ref={nomor}&platform={platform}&nama={nama}"
        jawab = self.sari.minta("POST", jalur, badan=isi)
        self.assertEqual(200, jawab.status, jawab.isi)

    def semua(self) -> dict:
        return self.ok(self.sari, "GET", "/api/semua")

    def konten(self, nomor) -> dict:
        return next(k for k in self.semua()["konten"] if k["id"] == nomor)

    def lama(self, **isi) -> int:
        """Konten lengkap yang sudah tayang di Instagram."""
        dasar = {"judul": "Asli", "tgl": "2027-01-05", "jam": "08.00", "caption": "Cap", "pin": "Pin",
                 "tags": "#a", "catatan": "Cat", "kelompok": "SASMO", **isi}
        nomor = self.konten_baru(self.sari, **dasar)["id"]
        self.unggah(nomor, PNG, nama="umum.png")
        self.unggah(nomor, JPG, platform="ig", nama="ig.jpg")
        self.unggah(nomor, MP4, platform="tt", nama="tt.mp4")
        jalur = f"/api/konten/{nomor}/tayang"
        self.ok(self.sari, "PUT", f"{jalur}/ig", {"status": "Sudah tayang", "link": "https://contoh.test/1",
                                                  "caption": "Khusus IG", "alasan": "bagus"})
        self.ok(self.sari, "PUT", "/api/insight",
                {"jenis": "konten", "ref": nomor, "platform": "ig", "nilai": {"view": 900}})
        return nomor

    def ulang(self, nomor, **data) -> dict:
        hasil = self.ok(self.sari, "POST", f"/api/konten/{nomor}/ulang", {"tgl": None, **data})
        return max(hasil["konten"], key=lambda k: k["id"])


class TesKelompok(KasusUlang):
    def test_kelompok_dibuat_dan_diubah(self):
        konten = self.konten_baru(self.sari, kelompok="OSN")
        self.assertEqual("OSN", konten["kelompok"])
        self.assertEqual("", self.konten_baru(self.sari)["kelompok"])
        self.ok(self.sari, "PATCH", f"/api/konten/{konten['id']}", {"kelompok": "SASMO"})
        self.assertEqual("SASMO", self.konten(konten["id"])["kelompok"])
        self.gagal(400, self.sari, "PATCH", f"/api/konten/{konten['id']}", {"kelompok": "x" * 51})

    def test_kelompok_dari_bank(self):
        for dikirim, harapan in (({}, "Soal tebak"), ({"kelompok": "OSN"}, "OSN"), ({"kelompok": ""}, "")):
            with self.subTest(dikirim=dikirim):
                data = {"jenis": "ide", "judul": "I", "kelompok": "Soal tebak"}
                bank_id = self.ok(self.sari, "POST", "/api/bank", data)["bank"][0]["id"]
                self.assertEqual(harapan, self.konten_baru(self.sari, bank_id=bank_id, **dikirim)["kelompok"])

    def test_aturan_bank_baru(self):
        aturan = self.semua()["aturan"]["bank"]
        self.assertEqual(60, aturan["jeda_ulang"])
        self.assertEqual(["SASMO", "OSN"], aturan["kelompok"][-2:])
        for salah in (0, 366, "1"):
            self.gagal(400, self.sari, "PATCH", "/api/aturan/bank", {"jeda_ulang": salah})


class TesUlang(KasusUlang):
    def test_salinan_draf_dengan_isi_dan_berkas(self):
        asal = self.lama()
        self.ok(self.sari, "PATCH", "/api/aturan/jadwal", {"bentuk": {"reels": {"jam": "21.00"}}})
        baru = self.ulang(asal)
        self.assertEqual(("R2", "Asli", "reels", None, "21.00", "Cap", "Pin", "#a", "Cat", "SASMO"),
                         tuple(baru[k] for k in ("kode", "judul", "bentuk", "tgl", "jam", "caption", "pin", "tags",
                                                 "catatan", "kelompok")))
        ig = baru["tayang"]["ig"]
        self.assertEqual(("Draf", "", "Khusus IG", "", None, None),
                         (ig["status"], ig["link"], ig["caption"], ig["alasan"], ig["insight"], ig["hasil"]))
        self.assertEqual(["umum.png"], [b["nama"] for b in baru["berkas"]])
        self.assertEqual(["ig.jpg"], [b["nama"] for b in ig["berkas"]])
        self.assertEqual(["tt.mp4"], [b["nama"] for b in baru["tayang"]["tt"]["berkas"]])
        self.assertEqual(3, len(self.berkas_disk()))
        self.assertEqual({"id": asal, "kode": "R1", "tgl": "2027-01-05"}, baru["dari"])
        lama = self.konten(asal)
        self.assertEqual(([{"id": baru["id"], "kode": "R2", "tgl": None}], None), (lama["ulang"], lama["dari"]))

    def test_kolom_yang_dikirim_dan_platform_sebagian(self):
        asal = self.lama()
        baru = self.ulang(asal, judul="Lagi", tgl="2027-03-01", jam="07.00", kelompok="", platform=["ig"])
        self.assertEqual(("Lagi", "2027-03-01", "07.00", ""),
                         (baru["judul"], baru["tgl"], baru["jam"], baru["kelompok"]))
        self.assertEqual({"ig"}, set(baru["tayang"]))
        self.ok(self.sari, "DELETE", f"/api/konten/{asal}")
        self.assertEqual(3, len(self.berkas_disk()))
        self.assertEqual(1, len(self.konten(baru["id"])["berkas"]))

    def test_platform_baru_dan_bentuk(self):
        asal = self.lama(bentuk="soal", platform=["ig", "tt", "yt"])
        jalur = f"/api/konten/{asal}/ulang"
        self.gagal(400, self.sari, "POST", jalur, {"tgl": None, "bentuk": "reels"})
        baru = self.ulang(asal, bentuk="reels", platform=["tt"])
        self.assertEqual(("reels", "R1"), (baru["bentuk"], baru["kode"]))
        self.assertEqual({"tt"}, set(baru["tayang"]))

    def test_hapus_berkas_salinan_tidak_merusak_yang_lama_dan_sebaliknya(self):
        asal = self.lama()
        baru = self.ulang(asal)
        self.ok(self.sari, "DELETE", f"/api/berkas/{baru['berkas'][0]['id']}")
        lama = self.konten(asal)["berkas"][0]
        self.assertEqual(PNG, self.sari.minta("GET", lama["url"]).isi)
        salinan_ig = self.konten(baru["id"])["tayang"]["ig"]["berkas"][0]
        self.ok(self.sari, "DELETE", f"/api/berkas/{self.konten(asal)['tayang']['ig']['berkas'][0]['id']}")
        self.assertEqual(JPG, self.sari.minta("GET", salinan_ig["url"]).isi)
        self.ok(self.sari, "DELETE", f"/api/berkas/{salinan_ig['id']}")
        self.assertEqual(2, len(self.berkas_disk()))

    def test_hanya_yang_sudah_tayang_atau_arsip(self):
        draf = self.konten_baru(self.sari)["id"]
        self.gagal(409, self.sari, "POST", f"/api/konten/{draf}/ulang", {"tgl": None})
        self.ok(self.sari, "DELETE", f"/api/konten/{draf}")
        baru = self.ulang(draf)
        self.assertEqual({"id": draf, "kode": "R1", "tgl": None}, baru["dari"])
        self.gagal(404, self.sari, "POST", "/api/konten/999/ulang", {"tgl": None})
        for salah in ({}, {"tgl": "x"}, {"tgl": None, "caption": "x"}, {"tgl": None, "platform": []}):
            with self.subTest(salah=salah):
                self.gagal(400, self.sari, "POST", f"/api/konten/{draf}/ulang", salah)
        self.assertEqual(1, len(self.semua()["konten"]))

    def test_buka_satu_dan_kembalikan(self):
        nomor = self.konten_baru(self.sari, tgl="2027-01-05")["id"]
        jalur = f"/api/konten/{nomor}"
        self.assertEqual({"id": nomor, "tgl": "2027-01-05", "arsip": False}, self.ok(self.sari, "GET", jalur))
        self.ok(self.sari, "DELETE", jalur)
        self.assertEqual(True, self.ok(self.sari, "GET", jalur)["arsip"])
        self.assertEqual([nomor], [k["id"] for k in self.ok(self.sari, "POST", f"{jalur}/kembalikan")["konten"]])
        self.ok(self.sari, "POST", f"{jalur}/kembalikan")
        self.gagal(404, self.sari, "GET", "/api/konten/999")
        self.gagal(404, self.sari, "POST", "/api/konten/999/kembalikan")
        self.gagal(401, self.anonim, "GET", jalur)

    def test_salinan_arsip_tidak_masuk_daftar_ulang(self):
        asal = self.lama()
        baru = self.ulang(asal)
        self.ok(self.sari, "DELETE", f"/api/konten/{baru['id']}")
        self.assertEqual([], self.konten(asal)["ulang"])


if __name__ == "__main__":
    unittest.main()
