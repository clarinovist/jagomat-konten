"""API sambungan: izin, status, dan tidak ada rahasia yang keluar."""

import contextlib
import io
import threading
import unittest

from bantu import PNG
from tiruan import ENV, RAHASIA, TOKEN_TT, TOKEN_YA, KasusSambungan
from tiruan_layanan import META, TT, TT_AKUN, YT, pasang_semua

LAYANAN = ("r2", "youtube", "analitik", "instagram", "tiktok", "meta")


class TesIzin(KasusSambungan):
    def test_hanya_pemilik_lewat_sesi(self):
        pasang_semua(self.tiruan)
        bos = self.pemilik()
        for klien, status in ((self.anonim, 401), (self.tim(), 403), (self.token(), 403)):
            self.gagal(status, klien, "GET", "/api/sambungan")
            for nama in LAYANAN:
                self.gagal(status, klien, "POST", f"/api/sambungan/{nama}/ambil")
        self.assertEqual([], self.tiruan.panggilan)
        self.assertEqual(set(LAYANAN), set(self.ok(bos, "GET", "/api/sambungan")["sambungan"]))

    def test_tidak_ada_jalur_memasang_atau_memutus(self):
        bos = self.pemilik()
        for metode in ("PUT", "DELETE", "POST"):
            self.gagal(404, bos, metode, "/api/sambungan/youtube")
        self.gagal(404, bos, "POST", "/api/sambungan/threads/ambil")

    def test_ambil_tanpa_header_csrf_ditolak(self):
        bos = self.pemilik()
        jawab = bos.minta("POST", "/api/sambungan/youtube/ambil", csrf=False)
        self.assertEqual(403, jawab.status)


class TesStatus(KasusSambungan):
    def test_menunggu_lalu_tersambung_hanya_sesudah_berhasil(self):
        pasang_semua(self.tiruan)
        self.izinkan_tiktok()
        self.izinkan_analitik()
        bos, sari = self.pemilik(), self.tim()
        self.assertEqual("menunggu", self.status(bos, "youtube")["status"])
        self.assertEqual("menunggu", self.status(bos, "tiktok")["status"])
        self.assertFalse(any(self.ok(bos, "GET", "/api/semua")["sambungan"].values()))
        for nama in LAYANAN:
            hasil = self.ambil(bos, nama)
            self.assertEqual(("tersambung", ""), (hasil["status"], hasil["galat"]), nama)
            self.assertTrue(hasil["berhasil"])
        for klien in (bos, sari, self.token()):
            sambungan = self.ok(klien, "GET", "/api/semua")["sambungan"]
            self.assertEqual(dict.fromkeys(LAYANAN, True), sambungan)

    def test_ditolak(self):
        self.tiruan.pasang(YT, "/youtube/v3/channels",
                           (400, {"error": {"details": [{"reason": "API_KEY_INVALID"}]}}))
        self.tiruan.pasang(META, "/v27.0/act_1234567", (400, {"error": {"code": 190}}))
        self.tiruan.r2.status = 403
        bos = self.pemilik()
        for nama in ("youtube", "meta", "r2"):
            hasil = self.ambil(bos, nama)
            self.assertEqual(("ditolak", "Kunci ditolak layanan."), (hasil["status"], hasil["galat"]), nama)
            self.assertIsNone(hasil["berhasil"])
        self.assertFalse(any(self.ok(bos, "GET", "/api/semua")["sambungan"].values()))
        self.assertEqual({}, self.tiruan.r2.objek)

    def test_gangguan_tidak_memutus_yang_sudah_tersambung(self):
        pasang_semua(self.tiruan)
        bos = self.pemilik()
        self.ambil(bos, "youtube")
        self.tiruan.pasang(YT, "/youtube/v3/channels", (503, b"<html>"))
        hasil = self.ambil(bos, "youtube")
        self.assertEqual("tersambung", hasil["status"])
        self.assertIn("tidak bisa dihubungi", hasil["galat"])

    def test_galat_tak_terduga_dicatat_tanpa_isinya(self):
        def meledak(panggilan):
            raise RuntimeError(f"gagal dengan {panggilan.header['x-goog-api-key']}")

        self.tiruan.pasang(YT, "/youtube/v3/channels", meledak)
        bos = self.pemilik()
        with contextlib.redirect_stderr(io.StringIO()) as log:
            hasil = self.ambil(bos, "youtube")
        self.assertIn("kesalahan di server", hasil["galat"])
        self.assertIn("RuntimeError", log.getvalue())
        self.assertNotIn(ENV["KONTEN_YT_KUNCI"], log.getvalue())

    def test_status_diuji_lagi_sesudah_server_mulai_ulang(self):
        pasang_semua(self.tiruan)
        bos = self.pemilik()
        self.ambil(bos, "youtube")
        self.layanan.siapkan()  # yang dilakukan buat_server
        hasil = self.status(bos, "youtube")
        self.assertEqual("menunggu", hasil["status"])
        self.assertTrue(hasil["berhasil"])

    def test_tarikan_lama_tidak_menahan_permintaan(self):
        lepas = threading.Event()
        self.addCleanup(lepas.set)
        pasang_semua(self.tiruan)
        self.tiruan.pasang(YT, "/youtube/v3/channels", lambda p: lepas.wait(5) and {"items": []})
        self.layanan.ambil_sekarang("youtube", tunggu=0.05)
        bos = self.pemilik()
        self.assertTrue(self.status(bos, "youtube")["sedang"])
        jumlah = len(self.tiruan.panggilan)
        self.layanan.ambil_sekarang("youtube", tunggu=0.05)  # tidak menumpuk
        self.assertEqual(jumlah, len(self.tiruan.panggilan))


    def test_selain_pemilik_hanya_boolean(self):
        pasang_semua(self.tiruan)
        self.izinkan_tiktok()
        self.izinkan_analitik()
        bos = self.pemilik()
        for nama in LAYANAN:
            self.ambil(bos, nama)
        for klien in (self.tim(), self.token()):
            isi = klien.minta("GET", "/api/semua").isi
            for publik in (b"Kanal Uji", b"akunuji", b"Akun TikTok Uji", b"Akun Iklan Uji",
                           b"jagomat-konten", b"15000.5"):
                self.assertNotIn(publik, isi)



class TesBelumDipasang(KasusSambungan):
    env: dict = {"KONTEN_YT_KUNCI": RAHASIA["KONTEN_YT_KUNCI"], "KONTEN_IG_TOKEN": "bentuk salah"}

    def test_kosong_dan_sebagian(self):
        bos = self.pemilik()
        semua = self.ok(bos, "GET", "/api/sambungan")["sambungan"]
        self.assertEqual({"r2": "belum", "meta": "belum", "youtube": "tidak_lengkap",
                          "instagram": "tidak_lengkap", "tiktok": "belum", "analitik": "belum"},
                         {nama: isi["status"] for nama, isi in semua.items()})
        for nama in LAYANAN:
            pesan = self.gagal(409, bos, "POST", f"/api/sambungan/{nama}/ambil")
            self.assertNotIn(RAHASIA["KONTEN_YT_KUNCI"], pesan)
        self.assertEqual([], self.tiruan.panggilan)
        self.assertFalse(any(self.ok(bos, "GET", "/api/semua")["sambungan"].values()))


class TesTanpaBocor(KasusSambungan):
    pengaturan_konfig = {"catat_log": True}

    def _kumpulkan(self, bos, tim, token) -> list[bytes]:
        jawaban = []
        for klien in (bos, tim, token, self.anonim):
            for metode, jalur in (("GET", "/api/semua"), ("GET", "/api/sambungan"), ("GET", "/api/pustaka"),
                                  *(("POST", f"/api/sambungan/{n}/ambil") for n in LAYANAN)):
                balas = klien.minta(metode, jalur)
                jawaban.append(balas.isi + str(balas.kepala).encode())
        return jawaban

    def test_rahasia_tidak_muncul_di_mana_pun(self):
        with contextlib.redirect_stderr(io.StringIO()) as log:
            pasang_semua(self.tiruan)
            self.izinkan_tiktok()
            self.izinkan_analitik()
            bos, tim, token = self.pemilik(), self.tim(), self.token()
            konten = self.konten_baru(bos)
            bos.minta("POST", f"/api/berkas?jenis=konten&ref={konten['id']}&nama=a.png", badan=PNG)
            jawaban = self._kumpulkan(bos, tim, token)
            self.tiruan.pasang(META, "/v27.0/act_1234567", (400, {"error": {
                "code": 190, "message": f"token {ENV['KONTEN_META_TOKEN']} salah"}}))
            self.tiruan.pasang(TT, TT_AKUN, (401, {"error": {
                "code": "access_token_invalid", "message": f"token {TOKEN_TT['akses']} salah"}}))
            self.tiruan.r2.status = 403
            jawaban += self._kumpulkan(bos, tim, token)
        disimpan = b"".join(p.read_bytes() for p in self.konfig.data.rglob("*")
                            if p.is_file() and not p.name.startswith("token-"))
        tempat = [*jawaban, log.getvalue().encode(), disimpan, *self.tiruan.r2.objek.values()]
        self.assertIn(b"/api/sambungan", log.getvalue().encode())
        self.assertTrue(any(n.startswith("db/") for n in self.tiruan.r2.objek))
        for nama, nilai in (*RAHASIA.items(), *TOKEN_TT.items(), *TOKEN_YA.items()):
            for isi in tempat:
                self.assertNotIn(nilai.encode(), isi, nama)

if __name__ == "__main__":
    unittest.main()
