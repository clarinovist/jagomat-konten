"""Masuk, keluar, penangkal CSRF, pembatas, dan log."""

import contextlib
import io
import unittest
from dataclasses import replace

from bantu import SANDI, KasusServer
from konten.galat import Galat
from konten.pembatas import Pembatas


class TesMasuk(KasusServer):
    def test_masuk_lalu_keluar_mencabut_sesi(self):
        klien = self.pemilik()
        self.assertEqual("pemilik", self.ok(klien, "GET", "/api/semua")["saya"]["peran"])
        jawab = klien.minta("POST", "/api/keluar")
        self.assertEqual(200, jawab.status)
        self.assertIn("Max-Age=0", jawab.kepala["Set-Cookie"])
        self.gagal(401, klien, "GET", "/api/semua")

    def test_cookie_httponly_samesite_tanpa_secure_bila_bukan_https(self):
        self.buat_akun("Sari")
        jawab = self.anonim.minta("POST", "/api/masuk", {"nama": "sARI", "sandi": SANDI})
        cookie = jawab.kepala["Set-Cookie"]
        for bagian in ("HttpOnly", "SameSite=Strict", "Path=/", "Max-Age=2592000"):
            self.assertIn(bagian, cookie)
        self.assertNotIn("Secure", cookie)

    def test_tanpa_sesi_ditolak_401(self):
        for metode, jalur in (("GET", "/api/semua"), ("POST", "/api/konten"), ("GET", "/berkas/1"),
                              ("GET", "/api/akun"), ("GET", "/api/tidak-ada"), ("POST", "/api/keluar")):
            with self.subTest(jalur=jalur):
                self.gagal(401, self.anonim, metode, jalur)

    def test_tanpa_header_x_konten_ditolak(self):
        klien = self.pemilik()
        self.gagal(403, klien, "POST", "/api/keluar", csrf=False)
        self.gagal(403, self.anonim, "POST", "/api/masuk", {"nama": "Bos", "sandi": SANDI}, csrf=False)
        self.ok(klien, "GET", "/api/semua")

    def test_origin_asing_ditolak_dan_origin_sendiri_diterima(self):
        klien = self.pemilik()
        data = {"jenis": "ide", "judul": "A"}
        for asal in ("http://jahat.example", "null", "http://[rusak", f"http://127.0.0.1:{klien.port + 1}"):
            with self.subTest(asal=asal):
                self.gagal(403, klien, "POST", "/api/bank", data, kepala={"Origin": asal})
        self.ok(klien, "POST", "/api/bank", data, kepala={"Origin": f"http://127.0.0.1:{klien.port}"})

    def test_pesan_gagal_sama_untuk_nama_dan_sandi_salah(self):
        self.buat_akun("Sari")
        salah_sandi = self.gagal(401, self.anonim, "POST", "/api/masuk", {"nama": "Sari", "sandi": "x" * 12})
        salah_nama = self.gagal(401, self.anonim, "POST", "/api/masuk", {"nama": "Tidak", "sandi": SANDI})
        self.assertEqual(salah_sandi, salah_nama)
        self.gagal(400, self.anonim, "POST", "/api/masuk", {"nama": 1, "sandi": SANDI})

    def test_pembatas_lima_gagal_lalu_429_walau_sandi_benar(self):
        self.buat_akun("Sari")
        for _ in range(5):
            self.gagal(401, self.anonim, "POST", "/api/masuk", {"nama": "Sari", "sandi": "x" * 12})
        self.gagal(429, self.anonim, "POST", "/api/masuk", {"nama": "Sari", "sandi": SANDI})

    def test_berhasil_masuk_tidak_dihitung_gagal(self):
        self.buat_akun("Sari")
        for _ in range(7):
            self.masuk("Sari")

    def test_token_api_dan_token_salah(self):
        klien = self.token()
        self.assertEqual({"nama": "claude", "peran": "token"}, self.ok(klien, "GET", "/api/semua")["saya"])
        self.gagal(401, self.anonim.dengan(Authorization="Bearer salah"), "GET", "/api/semua")
        sesi = self.pemilik()
        self.gagal(401, sesi.dengan(Authorization="Basic abc"), "GET", "/api/semua")

    def test_log_tidak_memuat_sandi_atau_query(self):
        self.buat_akun("Sari")
        self.server.aplikasi = replace(self.server.aplikasi, konfig=replace(self.konfig, catat_log=True))
        catatan = io.StringIO()
        with contextlib.redirect_stderr(catatan):
            klien = self.masuk("Sari")
            self.anonim.minta("POST", "/api/masuk", {"nama": "Sari", "sandi": SANDI + "x"})
            klien.minta("GET", "/api/semua?rahasia=abc123")
        self.assertIn("/api/masuk", catatan.getvalue())
        self.assertNotIn(SANDI, catatan.getvalue())
        self.assertNotIn("abc123", catatan.getvalue())


class TesBelakangProksi(KasusServer):
    pengaturan_konfig = {"proxy": True, "https": True}

    def _coba(self, nama, ip):
        data = {"nama": nama, "sandi": "x" * 12}
        return self.anonim.minta("POST", "/api/masuk", data, kepala={"X-Real-IP": ip}).status

    def test_pembatas_ip_memakai_x_real_ip(self):
        self.assertEqual([401] * 5, [self._coba(f"n{i}", "203.0.113.7") for i in range(5)])
        self.assertEqual(429, self._coba("lain", "203.0.113.7"))
        self.assertEqual(401, self._coba("lain", "203.0.113.8"))

    def test_cookie_secure(self):
        self.buat_akun("Sari")
        jawab = self.anonim.minta("POST", "/api/masuk", {"nama": "Sari", "sandi": SANDI})
        self.assertIn("; Secure", jawab.kepala["Set-Cookie"])


class TesTanpaProksi(KasusServer):
    def test_x_real_ip_diabaikan(self):
        for i in range(5):
            data = {"nama": f"n{i}", "sandi": "x" * 12}
            self.anonim.minta("POST", "/api/masuk", data, kepala={"X-Real-IP": f"203.0.113.{i}"})
        data = {"nama": "lain", "sandi": "x" * 12}
        self.gagal(429, self.anonim, "POST", "/api/masuk", data, kepala={"X-Real-IP": "198.51.100.1"})


class TesPembatas(unittest.TestCase):
    def test_jendela_15_menit_lewat_lalu_boleh_lagi(self):
        waktu = [1000.0]
        pembatas = Pembatas(jam=lambda: waktu[0])
        for _ in range(5):
            pembatas.ambil("a", "ip")
        with self.assertRaises(Galat) as tangkap:
            pembatas.ambil("A", "ip-lain")
        self.assertEqual(429, tangkap.exception.status)
        waktu[0] += 15 * 60 + 1
        pembatas.ambil("a", "ip")


if __name__ == "__main__":
    unittest.main()
