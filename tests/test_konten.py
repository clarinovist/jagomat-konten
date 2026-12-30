"""Siklus konten, tayang, insight, story, bank, evaluasi, dan angka."""

import unittest

from bantu import KasusServer


class TesKonten(KasusServer):
    def test_siklus_konten_tayang_insight(self):
        sari = self.tim()
        konten = self.konten_baru(sari, tgl="2027-01-05", jam="19.00", caption="Halo", pin="Pin")
        self.assertEqual("R1", konten["kode"])
        self.assertEqual({"ig", "tt"}, set(konten["tayang"]))
        jalur = f"/api/konten/{konten['id']}"
        hasil = self.ok(sari, "PATCH", jalur, {"judul": "Judul baru", "tgl": None})
        self.assertEqual(("Judul baru", None), (hasil["konten"][0]["judul"], hasil["konten"][0]["tgl"]))
        isi = {"status": "Sudah tayang", "link": "https://contoh.test/p/1", "caption": "Khusus IG", "pin": ""}
        ig = self.ok(sari, "PUT", f"{jalur}/tayang/ig", isi)["konten"][0]["tayang"]["ig"]
        self.assertEqual(("Sudah tayang", "Khusus IG", None), (ig["status"], ig["caption"], ig["pin"]))
        self._insight(sari, konten["id"])
        self.ok(sari, "DELETE", jalur)
        self.assertEqual([], self.ok(sari, "GET", "/api/semua")["konten"])
        self.gagal(404, sari, "PATCH", jalur, {"judul": "x"})

    def _insight(self, klien, konten_id):
        data = {"jenis": "konten", "ref": konten_id, "platform": "ig", "nilai": {"reach": 10, "like": 0, "view": None}}
        hasil = self.ok(klien, "PUT", "/api/insight", data)
        self.assertEqual({"reach": 10, "like": 0}, hasil["konten"][0]["tayang"]["ig"]["insight"])
        hasil = self.ok(klien, "PUT", "/api/insight", {**data, "nilai": {"reach": 25}})
        self.assertEqual({"reach": 25}, hasil["konten"][0]["tayang"]["ig"]["insight"])
        self.assertIsNone(hasil["konten"][0]["tayang"]["tt"]["insight"])

    def test_kode_unik_per_bentuk_termasuk_yang_diarsipkan(self):
        sari = self.tim()
        pertama = self.konten_baru(sari)
        self.ok(sari, "DELETE", f"/api/konten/{pertama['id']}")
        self.assertEqual("R2", self.konten_baru(sari)["kode"])
        self.assertEqual("F1", self.konten_baru(sari, bentuk="feed")["kode"])
        self.assertEqual("Y1", self.konten_baru(sari, bentuk="soal", platform=["yt"])["kode"])

    def test_lepas_platform(self):
        sari = self.tim()
        konten = self.konten_baru(sari)
        jalur = f"/api/konten/{konten['id']}/tayang"
        self.ok(sari, "PUT", f"{jalur}/tt", {"status": "Sudah tayang"})
        self.gagal(409, sari, "DELETE", f"{jalur}/tt")
        self.ok(sari, "DELETE", f"{jalur}/ig")
        self.gagal(404, sari, "DELETE", f"{jalur}/ig")
        self.gagal(409, sari, "DELETE", f"{jalur}/tt")
        baru = self.ok(sari, "PUT", f"{jalur}/ig", {})["konten"][0]["tayang"]["ig"]
        self.assertEqual("Draf", baru["status"])

    def test_youtube_hanya_untuk_video_soal(self):
        sari = self.tim()
        for bentuk in ("reels", "feed"):
            data = {"judul": "J", "bentuk": bentuk, "platform": ["ig", "yt"]}
            self.gagal(400, sari, "POST", "/api/konten", data)
        reels = self.konten_baru(sari)
        self.gagal(400, sari, "PUT", f"/api/konten/{reels['id']}/tayang/yt", {})
        soal = self.konten_baru(sari, bentuk="soal", platform=["yt"])
        self.gagal(400, sari, "PATCH", f"/api/konten/{soal['id']}", {"bentuk": "reels"})
        self.ok(sari, "PATCH", f"/api/konten/{soal['id']}", {"judul": "Lain"})
        self.ok(sari, "PATCH", f"/api/konten/{reels['id']}", {"bentuk": "feed"})

    def test_bank_dipakai_menjadi_konten(self):
        sari = self.tim()
        self.ok(sari, "POST", "/api/bank", {"jenis": "ref", "judul": "Acuan", "link": "http://contoh.test"})
        bank = self.ok(sari, "POST", "/api/bank", {"jenis": "ide", "judul": "Ide"})["bank"]
        self.assertEqual(["Ide", "Acuan"], [b["judul"] for b in bank])
        self.assertEqual("Tim", bank[0]["asal"])
        for butir in bank:
            self.konten_baru(sari, bank_id=butir["id"])
        sisa = self.ok(sari, "GET", "/api/semua")["bank"]
        self.assertEqual(["Acuan"], [b["judul"] for b in sisa])
        data = {"judul": "x", "bentuk": "reels", "platform": ["ig"], "bank_id": 999}
        self.gagal(404, sari, "POST", "/api/konten", data)
        self.assertEqual(2, len(self.ok(sari, "GET", "/api/semua")["konten"]))
        nomor = sisa[0]["id"]
        ubah = self.ok(sari, "PATCH", f"/api/bank/{nomor}", {"catatan": "c", "platform": "yt"})["bank"][0]
        self.assertEqual(("c", "yt"), (ubah["catatan"], ubah["platform"]))
        self.assertEqual([], self.ok(sari, "DELETE", f"/api/bank/{nomor}")["bank"])
        self.assertEqual("Claude", self.ok(self.token(), "POST", "/api/bank", {"jenis": "ide", "judul": "T"})["bank"][0]["asal"])

    def test_validasi_buruk(self):
        sari = self.tim()
        dasar = {"judul": "J", "bentuk": "reels", "platform": ["ig"]}
        for salah in ({"judul": ""}, {"judul": 5}, {"bentuk": "x"}, {"platform": []}, {"platform": ["fb"]},
                      {"platform": "ig"}, {"tgl": "2027-02-30"}, {"tgl": "20270101"}, {"jam": "19:00"},
                      {"jam": "24.00"}, {"caption": "x" * 5001}, {"arsip": 1}, {"kode": "Z"}, {"bank_id": "1"}):
            with self.subTest(salah=salah):
                self.gagal(400, sari, "POST", "/api/konten", {**dasar, **salah})
        konten = self.konten_baru(sari)
        jalur = f"/api/konten/{konten['id']}/tayang/ig"
        for salah in ({"status": "Cek Guru"}, {"link": "javascript:alert(1)"}, {"link": "http://"}):
            self.gagal(400, sari, "PUT", jalur, salah)
        self.gagal(404, sari, "PUT", f"/api/konten/{konten['id']}/tayang/fb", {})
        self.assertEqual(1, len(self.ok(sari, "GET", "/api/semua")["konten"]))

    def test_insight_buruk(self):
        sari = self.tim()
        konten = self.konten_baru(sari, bentuk="soal", platform=["yt"])
        dasar = {"jenis": "konten", "ref": konten["id"], "platform": "yt"}
        for nilai in ({"like": -1}, {"like": 1.5}, {"like": True}, {"like": "3"}, {"tonton": 101}, {"reach": 1}, []):
            with self.subTest(nilai=nilai):
                self.gagal(400, sari, "PUT", "/api/insight", {**dasar, "nilai": nilai})
        self.gagal(404, sari, "PUT", "/api/insight", {**dasar, "platform": "ig", "nilai": {}})
        hasil = self.ok(sari, "PUT", "/api/insight", {**dasar, "nilai": {"tonton": 45.5}})
        self.assertEqual({"tonton": 45.5}, hasil["konten"][0]["tayang"]["yt"]["insight"])

    def test_badan_json_buruk(self):
        sari = self.tim()
        for badan in (b"bukan json", b"[1]", b'{"jenis": NaN}', b"\xff\xfe", b"[" * 100000):
            with self.subTest(badan=badan[:10]):
                self.gagal(400, sari, "POST", "/api/bank", badan=badan)
        self.gagal(413, sari, "POST", "/api/bank", badan=b"x" * (1024 * 1024 + 1))


class TesStoryDanAngka(KasusServer):
    def test_story_dibuat_saat_diubah(self):
        sari = self.tim()
        self.assertEqual([], self.ok(sari, "GET", "/api/semua")["story"])
        story = self.ok(sari, "PATCH", "/api/story/2027-01-15", {"status": "Terjadwal"})["story"][0]
        self.assertEqual(("12.00", "Kuis", "Terjadwal"), (story["jam"], story["tema"], story["status"]))
        data = {"jenis": "story", "ref": "2027-01-16", "nilai": {"view": 3, "ketuk": 1}}
        kedua = self.ok(sari, "PUT", "/api/insight", data)["story"][1]
        self.assertEqual({"view": 3, "ketuk": 1}, kedua["insight"])
        self.assertEqual("Main sambil hitung", kedua["tema"])
        self.gagal(400, sari, "PATCH", "/api/story/2027-13-01", {})
        self.gagal(400, sari, "PATCH", "/api/story/2027-01-15", {"status": "x"})
        self.gagal(400, sari, "PUT", "/api/insight", {**data, "platform": "tt"})

    def test_pengikut_target_evaluasi(self):
        sari, bos = self.tim(), self.pemilik()
        data = {"platform": "tt", "tgl": "2027-01-02", "jumlah": 10}
        self.ok(sari, "PUT", "/api/pengikut", data)
        self.ok(sari, "PUT", "/api/pengikut", {**data, "tgl": "2027-01-01", "jumlah": 5})
        hasil = self.ok(sari, "PUT", "/api/pengikut", {**data, "jumlah": 12})
        self.assertEqual([5, 12], [p["jumlah"] for p in hasil["pengikut"]["tt"]])
        target = {"platform": "ig", "jumlah": 1000}
        self.gagal(403, sari, "PUT", "/api/target", target)
        self.gagal(403, self.token(), "PUT", "/api/target", target)
        self.assertEqual({"ig": 1000, "tt": None, "yt": None}, self.ok(bos, "PUT", "/api/target", target)["target"])
        self._evaluasi(sari)

    def _evaluasi(self, klien):
        konten = self.konten_baru(klien)
        data = {"dari": "2027-01-04", "sampai": "2027-01-10", "kelompok": "umum", "konten_id": konten["id"]}
        butir = self.ok(klien, "POST", "/api/evaluasi", {**data, "alasan": "a", "ide": "i"})["evaluasi"][0]
        self.assertEqual(konten["id"], butir["konten_id"])
        self.gagal(400, klien, "POST", "/api/evaluasi", {**data, "dari": "2027-02-01"})
        self.gagal(404, klien, "POST", "/api/evaluasi", {**data, "konten_id": 999})
        self.assertEqual([], self.ok(klien, "DELETE", f"/api/evaluasi/{butir['id']}")["evaluasi"])
        self.gagal(404, klien, "DELETE", f"/api/evaluasi/{butir['id']}")


if __name__ == "__main__":
    unittest.main()
