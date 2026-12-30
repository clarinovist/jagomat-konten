"""Unggah, lepas, Range, dan berkas statis."""

import socket
import unittest

from bantu import JPG, MP4, PNG, KasusServer


class TesUnggah(KasusServer):
    def _unggah(self, klien, isi, **query):
        dasar = {"jenis": "konten", "nama": "gambar.png", **query}
        jalur = "/api/berkas?" + "&".join(f"{k}={v}" for k, v in dasar.items())
        return klien.minta("POST", jalur, badan=isi)

    def test_unggah_sah_lalu_lepas(self):
        sari = self.tim()
        konten = self.konten_baru(sari)
        jawab = self._unggah(sari, PNG, ref=konten["id"], nama="..%2F..%2Fetc%2Fsaya.png")
        self.assertEqual(200, jawab.status, jawab.isi)
        butir = jawab.json["konten"][0]["berkas"][0]
        self.assertEqual(("saya.png", "image/png", len(PNG)), (butir["nama"], butir["tipe"], butir["ukuran"]))
        self.assertEqual({"terpakai_byte": len(PNG), "jumlah": 1}, jawab.json["penyimpanan"])
        ambil = sari.minta("GET", butir["url"])
        self.assertEqual((200, PNG, "image/png"), (ambil.status, ambil.isi, ambil.kepala["Content-Type"]))
        self.assertTrue(ambil.kepala["Content-Disposition"].startswith("inline"))
        unduh = sari.minta("GET", butir["url"] + "?unduh=1")
        self.assertTrue(unduh.kepala["Content-Disposition"].startswith("attachment"))
        self.gagal(401, self.anonim, "GET", butir["url"])
        self.ok(sari, "DELETE", f"/api/berkas/{butir['id']}")
        self.assertEqual([], self.berkas_disk())
        self.gagal(404, sari, "GET", butir["url"])

    def test_tipe_palsu_dan_kosong_ditolak_tanpa_sisa(self):
        sari = self.tim()
        konten = self.konten_baru(sari)
        heic = b"\x00\x00\x00\x18ftypheic" + b"0" * 50
        for isi in (b"<html><script>alert(1)</script>", heic, b"GIF89a" + b"0" * 40, b""):
            with self.subTest(isi=isi[:12]):
                self.assertEqual(400, self._unggah(sari, isi, ref=konten["id"]).status)
        self.assertEqual([], self.berkas_disk())

    def test_terlalu_besar_413_dan_koneksi_ditutup(self):
        sari = self.tim()
        konten = self.konten_baru(sari)
        jawab = self._unggah(sari, PNG + b"0" * (200 * 1024), ref=konten["id"])
        self.assertEqual(413, jawab.status, jawab.isi)
        self.assertEqual("close", jawab.kepala["Connection"])
        self.assertEqual([], self.berkas_disk())

    def test_tujuan_salah(self):
        sari = self.tim()
        konten = self.konten_baru(sari)
        for status, query in (
            (404, {"ref": 999}), (404, {"ref": konten["id"], "platform": "yt"}), (400, {"ref": "abc"}),
            (400, {"ref": konten["id"], "jenis": "x"}), (404, {"ref": 9, "jenis": "iklan", "slot": "feed"}),
            (400, {"ref": 1, "jenis": "iklan", "slot": "x"}), (400, {"ref": "2027-99-99", "jenis": "story"}),
        ):
            with self.subTest(query=query):
                self.assertEqual(status, self._unggah(sari, PNG, **query).status)
        self.assertEqual([], self.berkas_disk())

    def test_tanpa_content_length_ditolak(self):
        sari = self.tim()
        cookie = dict(sari.kepala)["Cookie"]
        permintaan = (f"POST /api/berkas?jenis=story&ref=2027-01-01 HTTP/1.1\r\nHost: x\r\n"
                      f"Cookie: {cookie}\r\nX-Konten: 1\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n")
        with socket.create_connection(("127.0.0.1", sari.port), timeout=5) as s:
            s.sendall(permintaan.encode())
            self.assertTrue(s.recv(100).startswith(b"HTTP/1.1 400"))

    def test_unggahan_terputus_dibersihkan(self):
        sari = self.tim()
        cookie = dict(sari.kepala)["Cookie"]
        kepala = (f"POST /api/berkas?jenis=story&ref=2027-01-01 HTTP/1.1\r\nHost: x\r\n"
                  f"Cookie: {cookie}\r\nX-Konten: 1\r\nContent-Length: 5000\r\n\r\n")
        with socket.create_connection(("127.0.0.1", sari.port), timeout=5) as s:
            s.sendall(kepala.encode() + PNG)
            s.shutdown(socket.SHUT_WR)
            self.assertTrue(s.recv(100).startswith(b"HTTP/1.1 400"))
        self.assertEqual([], self.berkas_disk())
        self.assertEqual([], self.ok(sari, "GET", "/api/semua")["story"])

    def test_platform_story_dan_slot_iklan(self):
        sari = self.tim()
        konten = self.konten_baru(sari)
        hasil = self._unggah(sari, MP4, ref=konten["id"], platform="tt").json
        self.assertEqual("video/mp4", hasil["konten"][0]["tayang"]["tt"]["berkas"][0]["tipe"])
        self.assertEqual([], hasil["konten"][0]["berkas"])
        self.ok(sari, "DELETE", f"/api/konten/{konten['id']}/tayang/tt")
        self.assertEqual([], self.berkas_disk())
        story = self._unggah(sari, JPG, ref="2027-01-04", jenis="story").json["story"][0]
        self.assertEqual(("Soal 1 menit", "image/jpeg"), (story["tema"], story["berkas"][0]["tipe"]))
        self._slot_iklan(sari)

    def _slot_iklan(self, klien):
        iklan = self.ok(klien, "POST", "/api/iklan", {"judul": "A"})["iklan"][0]
        self.assertEqual({"feed": None, "tegak": None}, iklan["berkas"])
        sebelum = set(self.berkas_disk())
        for isi in (PNG, JPG):
            hasil = self._unggah(klien, isi, ref=iklan["id"], jenis="iklan", slot="feed").json
        self.assertEqual("image/jpeg", hasil["iklan"][0]["berkas"]["feed"]["tipe"])
        self.assertEqual(1, len(set(self.berkas_disk()) - sebelum))
        self.ok(klien, "DELETE", f"/api/iklan/{iklan['id']}")
        self.assertEqual(sebelum, set(self.berkas_disk()))


class TesRange(KasusServer):
    def setUp(self):
        super().setUp()
        self.sari = self.tim()
        hasil = self.sari.minta("POST", "/api/berkas?jenis=story&ref=2027-01-04&nama=v.mp4", badan=MP4).json
        self.url = hasil["story"][0]["berkas"][0]["url"]

    def test_rentang_sah(self):
        n = len(MP4)
        for minta, awal, akhir in (("0-1", 0, 1), ("10-", 10, n - 1), ("-5", n - 5, n - 1),
                                   ("5-999999", 5, n - 1), (f"{n - 1}-{n - 1}", n - 1, n - 1)):
            with self.subTest(minta=minta):
                jawab = self.sari.minta("GET", self.url, kepala={"Range": f"bytes={minta}"})
                self.assertEqual(206, jawab.status)
                self.assertEqual(f"bytes {awal}-{akhir}/{n}", jawab.kepala["Content-Range"])
                self.assertEqual(MP4[awal:akhir + 1], jawab.isi)

    def test_rentang_tidak_sah_416(self):
        for minta in (f"{len(MP4)}-", "5-2", "abc", "-0", "-"):
            with self.subTest(minta=minta):
                jawab = self.sari.minta("GET", self.url, kepala={"Range": f"bytes={minta}"})
                self.assertEqual(416, jawab.status)
                self.assertEqual(f"bytes */{len(MP4)}", jawab.kepala["Content-Range"])

    def test_tanpa_atau_banyak_rentang_dikirim_utuh(self):
        for kepala in ({}, {"Range": "bytes=0-1,3-4"}, {"Range": "items=0-1"}):
            jawab = self.sari.minta("GET", self.url, kepala=kepala)
            self.assertEqual((200, MP4, "bytes"), (jawab.status, jawab.isi, jawab.kepala["Accept-Ranges"]))


class TesStatis(KasusServer):
    def test_tanpa_masuk_dengan_kepala_keamanan(self):
        jawab = self.anonim.minta("GET", "/")
        self.assertEqual(200, jawab.status)
        self.assertIn(b"Masuk", jawab.isi)
        self.assertIn("default-src 'self'", jawab.kepala["Content-Security-Policy"])
        self.assertEqual("nosniff", jawab.kepala["X-Content-Type-Options"])
        self.assertEqual("no-referrer", jawab.kepala["Referrer-Policy"])
        js = self.anonim.minta("GET", "/js/app.js?v=1")
        self.assertEqual((200, "text/javascript; charset=utf-8"), (js.status, js.kepala["Content-Type"]))

    def test_traversal_dan_ekstensi_terlarang(self):
        (self.konfig.statis / "catatan.txt").write_text("x")
        (self.konfig.statis / ".env.js").write_text("x")
        (self.konfig.statis / "taut.js").symlink_to(self.dasar / "rahasia.js")
        for jalur in ("/../rahasia.js", "/%2e%2e/rahasia.js", "/js/..%2f..%2frahasia.js", "/..%5crahasia.js",
                      "/taut.js", "/catatan.txt", "/.env.js", "/js", "/js/%00.js", "/tidak-ada.js",
                      "//etc/passwd", "/berkas/../rahasia.js", "/data/konten.db"):
            with self.subTest(jalur=jalur):
                jawab = self.anonim.minta("GET", jalur)
                self.assertIn(jawab.status, (401, 404))
                self.assertNotIn(b"RAHASIA", jawab.isi)

    def test_metode_lain_ke_statis_ditolak(self):
        self.assertEqual(404, self.anonim.minta("POST", "/index.html").status)


if __name__ == "__main__":
    unittest.main()
