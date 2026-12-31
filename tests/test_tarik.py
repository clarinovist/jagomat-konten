"""YouTube, Instagram, dan Meta: angka digabung tanpa menghapus yang diisi manual."""

import json
import time
import unittest

from tiruan import ENV, KasusSambungan
from tiruan_layanan import (IG, KODE_IG, META, VIDEO, YT, cap_graph, metrik, pasang_instagram, pasang_instagram_terpadu,
                            pasang_meta, pasang_youtube)
from konten import db, layanan_insight, sambung_instagram, sambung_youtube, token_ig, waktu


class KasusTarik(KasusSambungan):
    def setUp(self):
        super().setUp()
        self.bos = self.pemilik()

    def tayang(self, platform: str, link: str, tgl: str | None = None, status="Sudah tayang") -> int:
        bentuk = "soal" if platform == "yt" else "reels"
        konten = self.konten_baru(self.bos, bentuk=bentuk, platform=[platform], tgl=tgl or waktu.hari_ini())
        self.ok(self.bos, "PUT", f"/api/konten/{konten['id']}/tayang/{platform}",
                {"status": status, "link": link})
        return konten["id"]

    def angka(self, konten_id: int, platform: str) -> dict | None:
        with db.sambungan(self.konfig.jalur_db) as con:
            baris = con.execute("SELECT nilai FROM insight WHERE konten_id = ? AND platform = ? "
                                "ORDER BY dicatat DESC, id DESC", (konten_id, platform)).fetchone()
        return layanan_insight.pisah(baris["nilai"])[0] if baris else None

    def catat(self, konten_id: int, platform: str, nilai: dict) -> None:
        self.ok(self.bos, "PUT", "/api/insight",
                {"jenis": "konten", "ref": konten_id, "platform": platform, "nilai": nilai})

    def pengikut(self, platform: str) -> list:
        return [p["jumlah"] for p in self.ok(self.bos, "GET", "/api/semua")["pengikut"][platform]]


class TesUraiLink(unittest.TestCase):
    def test_youtube(self):
        for link in (f"https://youtu.be/{VIDEO}", f"https://www.youtube.com/watch?v={VIDEO}&t=1",
                     f"https://youtube.com/shorts/{VIDEO}?si=x", f"https://m.youtube.com/live/{VIDEO}"):
            self.assertEqual(VIDEO, sambung_youtube.id_video(link), link)
        for link in ("", f"https://contoh.com/watch?v={VIDEO}", "https://youtube.com/@kanal",
                     "https://youtu.be/pendek", "http://[", f"https://youtu.be.contoh.com/{VIDEO}"):
            self.assertIsNone(sambung_youtube.id_video(link), link)

    def test_instagram(self):
        for link in (f"https://www.instagram.com/reel/{KODE_IG}/", f"https://instagram.com/p/{KODE_IG}",
                     f"https://www.instagram.com/akunuji/reel/{KODE_IG}/?igsh=x"):
            self.assertEqual(KODE_IG, sambung_instagram.kode_media(link), link)
        for link in ("", "https://www.instagram.com/akunuji/", f"https://contoh.com/p/{KODE_IG}", "http://["):
            self.assertIsNone(sambung_instagram.kode_media(link), link)


class TesYoutube(KasusTarik):
    def test_digabung_dengan_isian_manual(self):
        pasang_youtube(self.tiruan)
        nomor = self.tayang("yt", f"https://youtu.be/{VIDEO}")
        self.catat(nomor, "yt", {"view": 10, "tonton": 55.5, "subs": 4})
        self.ambil(self.bos, "youtube")
        self.assertEqual({"view": 900, "like": 40, "komen": 3, "tonton": 55.5, "subs": 4},
                         self.angka(nomor, "yt"))
        self.assertEqual([1230], self.pengikut("yt"))
        panggilan = self.tiruan.ke(YT)
        self.assertEqual({ENV["KONTEN_YT_KUNCI"]}, {p.header["x-goog-api-key"] for p in panggilan})
        self.assertNotIn(ENV["KONTEN_YT_KUNCI"], str([p.query for p in panggilan]))
        self.assertEqual("@kanaluji", panggilan[0].query["forHandle"])

    def test_kosong_nol_dan_gagal_tidak_menimpa(self):
        pasang_youtube(self.tiruan, {"viewCount": "0", "likeCount": "bukan angka"})
        nomor = self.tayang("yt", f"https://youtu.be/{VIDEO}")
        awal = {"view": 700, "like": 9, "komen": 2}
        self.catat(nomor, "yt", awal)
        self.ambil(self.bos, "youtube")
        self.assertEqual(awal, self.angka(nomor, "yt"))
        for jawaban in ((500, b""), (200, b"<html>"), (200, [1]), {"items": "rusak"}, (302, b"")):
            self.tiruan.pasang(YT, "/youtube/v3/videos", jawaban)
            self.ambil(self.bos, "youtube")
            self.assertEqual(awal, self.angka(nomor, "yt"), jawaban)

    def test_hanya_yang_sudah_tayang_semua_umur(self):
        pasang_youtube(self.tiruan)
        lama = self.tayang("yt", "https://youtu.be/vidUJI00002", tgl="2020-01-01")
        draf = self.tayang("yt", "https://youtu.be/vidUJI00003", status="Draf")
        asing = self.tayang("yt", "https://contoh.com/vidUJI00004")
        self.ambil(self.bos, "youtube")
        self.assertEqual(900, self.angka(lama, "yt")["view"])
        self.assertEqual([None] * 2, [self.angka(n, "yt") for n in (draf, asing)])
        self.assertEqual(["vidUJI00002"], [p.query["id"] for p in self.tiruan.ke(YT) if "id" in p.query])

    def test_maksimal_50_id_per_panggilan(self):
        pasang_youtube(self.tiruan)
        for nomor in range(51):
            self.tayang("yt", f"https://youtu.be/vidUJI{nomor:05d}")
        self.ambil(self.bos, "youtube")
        gugus = [len(p.query["id"].split(",")) for p in self.tiruan.ke(YT) if p.jalur.endswith("videos")]
        self.assertEqual([50, 1], gugus)

    def test_kanal_tidak_ditemukan(self):
        self.tiruan.pasang(YT, "/youtube/v3/channels", {"pageInfo": {"totalResults": 0}})
        hasil = self.ambil(self.bos, "youtube")
        self.assertEqual("menunggu", hasil["status"])
        self.assertIn("tidak ditemukan", hasil["galat"])


class TesInstagram(KasusTarik):
    def setUp(self):
        super().setUp()
        pasang_instagram(self.tiruan)
        self.nomor = self.tayang("ig", f"https://www.instagram.com/reel/{KODE_IG}/")

    def _token(self) -> dict:
        return json.loads((self.konfig.data / token_ig.NAMA).read_text())

    def _tuakan(self, hari: int) -> None:
        token_ig.muat(self.konfig.data, ENV["KONTEN_IG_TOKEN"], int(time.time()) - hari * 86400)

    def test_insight_dan_pengikut(self):
        hasil = self.ambil(self.bos, "instagram")
        self.assertEqual(("tersambung", "@akunuji", ""),
                         (hasil["status"], hasil["identitas"], hasil["galat"]))
        self.assertEqual({"reach": 500, "view": 800, "like": 30, "komen": 2, "simpan": 7, "bagi": 4},
                         self.angka(self.nomor, "ig"))
        self.assertEqual([321], self.pengikut("ig"))
        self.assertEqual({"GET"}, {p.metode for p in self.tiruan.panggilan})

    def test_lebih_dari_90_hari_tidak_diambil(self):
        lama = self.tayang("ig", f"https://www.instagram.com/p/{KODE_IG}/", tgl="2020-01-01")
        self.ambil(self.bos, "instagram")
        self.assertIsNone(self.angka(lama, "ig"))

    def test_metrik_yang_ditolak_dilewati_satu_per_satu(self):
        def jawab(panggilan):
            nama = panggilan.query["metric"].split(",")
            if "shares" in nama:
                return 400, {"error": {"code": 100}}
            return metrik(**dict.fromkeys(nama, 6))

        self.tiruan.pasang(IG, "/v27.0/1790001/insights", jawab)
        self.catat(self.nomor, "ig", {"bagi": 11})
        hasil = self.ambil(self.bos, "instagram")
        self.assertEqual("", hasil["galat"])
        self.assertEqual({"reach": 6, "view": 6, "like": 6, "komen": 6, "simpan": 6, "bagi": 11},
                         self.angka(self.nomor, "ig"))

    def test_media_berhalaman_tanpa_mengikuti_url_jawaban(self):
        def media(panggilan):
            if "after" not in panggilan.query:
                return {"data": [{"id": "1", "shortcode": "lainlain", "timestamp": cap_graph()}],
                        "paging": {"cursors": {"after": "p2"}, "next": "https://contoh.com/curi"}}
            return {"data": [{"id": "1790001", "permalink": f"https://www.instagram.com/p/{KODE_IG}/"}]}

        self.tiruan.pasang(IG, "/v27.0/17800000000001/media", media)
        self.ambil(self.bos, "instagram")
        self.assertEqual(800, self.angka(self.nomor, "ig")["view"])
        self.assertEqual({IG}, {p.host for p in self.tiruan.panggilan})

    def test_id_dari_jawaban_tidak_dipakai_bila_bukan_angka(self):
        self.tiruan.pasang(IG, "/v27.0/me", {"user_id": "../../oauth", "username": "x"})
        hasil = self.ambil(self.bos, "instagram")
        self.assertIn("tidak terbaca", hasil["galat"])
        self.assertEqual(["/v27.0/me"], [p.jalur for p in self.tiruan.panggilan])

    def test_story_hari_ini_dijumlahkan(self):
        self.tiruan.pasang(IG, "/v27.0/17800000000001/stories", {"data": [
            {"id": "5", "timestamp": cap_graph()}, {"id": "6", "timestamp": cap_graph()},
            {"id": "7", "timestamp": "2020-01-01T00:00:00+0000"}]})
        for nomor, view in (("5", 40), ("6", 2)):
            self.tiruan.pasang(IG, f"/v27.0/{nomor}/insights", metrik(views=view, replies=1))
        self.ambil(self.bos, "instagram")
        story = self.ok(self.bos, "GET", "/api/semua")["story"]
        self.assertEqual({"view": 42, "balas": 2}, story[-1]["insight"])
        self.tiruan.pasang(IG, "/v27.0/6/insights", (400, {"error": {"code": 10}}))
        self.ambil(self.bos, "instagram")  # jumlah yang hanya sebagian tidak dicatat
        self.assertEqual(42, self.ok(self.bos, "GET", "/api/semua")["story"][-1]["insight"]["view"])

    def test_token_baru_disimpan_0600_tanpa_diperpanjang(self):
        self.ambil(self.bos, "instagram")
        jalur = self.konfig.data / token_ig.NAMA
        self.assertEqual(0o600, jalur.stat().st_mode & 0o777)
        self.assertEqual(ENV["KONTEN_IG_TOKEN"], self._token()["token"])
        self.assertNotIn("/refresh_access_token", [p.jalur for p in self.tiruan.panggilan])

    def test_diperpanjang_sesudah_7_hari_dan_dipakai(self):
        baru = "tokenIG-UJI-hasil-perpanjangan-0"
        self.tiruan.pasang(IG, "/refresh_access_token", {"access_token": baru, "expires_in": 5184000})
        self._tuakan(8)
        hasil = self.ambil(self.bos, "instagram")
        self.assertEqual("", hasil["peringatan"])
        self.assertEqual(baru, self._token()["token"])
        self.assertEqual(baru, self.tiruan.panggilan[-1].query["access_token"])
        self.ambil(self.bos, "instagram")  # token env sama: simpanan tetap dipakai
        self.assertEqual(baru, self.tiruan.panggilan[-1].query["access_token"])

    def test_gagal_perpanjang_memberi_peringatan(self):
        self.tiruan.pasang(IG, "/refresh_access_token", (400, {"error": {"code": 190}}))
        self._tuakan(8)
        hasil = self.ambil(self.bos, "instagram")
        self.assertEqual("tersambung", hasil["status"])
        self.assertRegex(hasil["peringatan"], r"^Token habis tanggal \d+ \w+ \d{4}\.")
        self.assertEqual(ENV["KONTEN_IG_TOKEN"], self._token()["token"])

    def test_token_env_diganti_membuang_simpanan(self):
        token_ig.muat(self.konfig.data, "tokenIG-UJI-yang-lama-sekali-00", 0)
        self.ambil(self.bos, "instagram")
        self.assertEqual(ENV["KONTEN_IG_TOKEN"], self._token()["token"])
        self.assertEqual(ENV["KONTEN_IG_TOKEN"], self.tiruan.panggilan[0].query["access_token"])
        (self.konfig.data / token_ig.NAMA).write_text("rusak")
        self.assertEqual("", self.ambil(self.bos, "instagram")["galat"])


class TesInstagramTerpadu(KasusTarik):
    """Token login terpadu (aplikasi Meta baru): host Facebook, tanpa perpanjangan."""

    env = {**ENV, "KONTEN_IG_TOKEN": "EAAtokenTerpadu-UJI-palsu-0000"}

    def setUp(self):
        super().setUp()
        pasang_instagram_terpadu(self.tiruan)

    def test_insight_dan_pengikut(self):
        nomor = self.tayang("ig", f"https://www.instagram.com/reel/{KODE_IG}/")
        hasil = self.ambil(self.bos, "instagram")
        self.assertEqual(("tersambung", "@akunuji", "", ""),
                         (hasil["status"], hasil["identitas"], hasil["galat"], hasil["peringatan"]))
        self.assertEqual({"reach": 500, "view": 800, "like": 30, "komen": 2, "simpan": 7, "bagi": 4},
                         self.angka(nomor, "ig"))
        self.assertEqual([321], self.pengikut("ig"))
        self.assertEqual({META}, {p.host for p in self.tiruan.panggilan})
        self.assertFalse((self.konfig.data / token_ig.NAMA).exists())

    def test_belum_ada_akun_yang_dipilih(self):
        self.tiruan.pasang(META, "/v27.0/me/assigned_instagram_accounts", {"data": []})
        self.assertIn("tidak ditemukan", self.ambil(self.bos, "instagram")["galat"])


class TesMeta(KasusTarik):
    def test_hasil_30_hari_hanya_baca(self):
        pasang_meta(self.tiruan)
        hasil = self.ambil(self.bos, "meta")
        self.assertEqual({"biaya": 15000.5, "tayangan": 2000, "jangkauan": 1500, "klik": 25}, hasil["iklan"])
        self.assertEqual(("IDR", "Akun Iklan Uji"), (hasil["mata_uang"], hasil["identitas"]))
        self.assertEqual({"GET"}, {p.metode for p in self.tiruan.ke(META)})
        self.assertEqual("last_30d", self.tiruan.panggilan[-1].query["date_preset"])

    def test_belum_ada_iklan_bukan_nol(self):
        for baris in ([], [{"spend": "0", "impressions": "0"}]):
            pasang_meta(self.tiruan, baris)
            hasil = self.ambil(self.bos, "meta")
            self.assertEqual(("tersambung", None), (hasil["status"], hasil["iklan"]))

    def test_izin_kurang(self):
        self.tiruan.pasang(META, "/v27.0/act_1234567", (403, {"error": {"code": 200}}))
        hasil = self.ambil(self.bos, "meta")
        self.assertEqual("ditolak", hasil["status"])
        self.assertIn("Izin kunci kurang", hasil["galat"])


if __name__ == "__main__":
    unittest.main()
