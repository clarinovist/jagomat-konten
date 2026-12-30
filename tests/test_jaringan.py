"""Pemanggil HTTPS terhadap server lokal: host, pengalihan, ukuran, waktu, dan jawaban rusak."""

import http.client
import io
import threading
import time
import traceback
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from konten import jaringan as j
from konten.galat import GalatLayanan

HOST = "graph.instagram.com"


class Penangan(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    terpanggil: list = []

    def log_message(self, *args):
        pass

    def do_GET(self):
        Penangan.terpanggil.append(self.path)
        jalur = self.path.partition("?")[0]
        if jalur == "/alih":
            self.send_response(302)
            self.send_header("Location", "/tujuan")
            self.end_headers()
            return
        if jalur == "/lambat":
            time.sleep(0.6)
        isi = {"/besar": b"x" * 5000, "/rusak": b"<html>", "/larik": b"[1]"}.get(jalur, b'{"a":1}')
        self.send_response(200)
        self.send_header("Content-Length", str(100 if jalur == "/potong" else len(isi)))
        self.end_headers()
        try:
            self.wfile.write(isi)
        except OSError:
            pass


class TesJaringan(unittest.TestCase):
    def setUp(self):
        Penangan.terpanggil = []
        server = ThreadingHTTPServer(("127.0.0.1", 0), Penangan)
        utas = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        utas.start()
        self.addCleanup(utas.join, 5)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.diminta = []

        def sambungkan(host, timeout):
            self.diminta.append(host)
            return http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=timeout)

        self.jaringan = j.Jaringan(sambungkan)

    def gagal(self, kode, jalur, **lain) -> GalatLayanan:
        with self.assertRaises(GalatLayanan) as tangkap:
            self.jaringan.minta("GET", HOST, jalur, **lain)
        self.assertEqual(kode, tangkap.exception.kode)
        return tangkap.exception

    def test_berhasil_dan_query_dienkode(self):
        jawaban = self.jaringan.minta("GET", HOST, "/ok", query=(("b", "x y&z"), ("a", "1,2")))
        self.assertEqual({"a": 1}, jawaban.objek())
        self.assertEqual(["/ok?a=1%2C2&b=x%20y%26z"], Penangan.terpanggil)

    def test_bawaan_selalu_https(self):
        sambungan = j._https(HOST, 1)
        self.assertIsInstance(sambungan, http.client.HTTPSConnection)

    def test_host_di_luar_daftar_tidak_pernah_dihubungi(self):
        for host in ("contoh.com", "127.0.0.1", "abc.r2.cloudflarestorage.com",
                     "0" * 32 + ".r2.cloudflarestorage.com.contoh.com", "evil.graph.instagram.com"):
            with self.subTest(host=host), self.assertRaises(GalatLayanan):
                self.jaringan.minta("GET", host, "/ok")
        self.assertEqual([], self.diminta)
        self.jaringan.minta("GET", "0" * 32 + ".r2.cloudflarestorage.com", "/ok")
        self.assertEqual(1, len(self.diminta))

    def test_pengalihan_ditolak_dan_tidak_diikuti(self):
        self.gagal("pengalihan", "/alih")
        self.assertEqual(["/alih"], Penangan.terpanggil)

    def test_terlalu_besar_terpotong_dan_lambat(self):
        self.gagal("jawaban", "/besar", batas=1000)
        self.gagal("jawaban", "/besar", batas=1000, ke=io.BytesIO())
        self.gagal("jawaban", "/potong")
        self.gagal("jaringan", "/lambat", timeout=0.1)

    def test_jawaban_bukan_objek_json(self):
        for jalur in ("/rusak", "/larik"):
            with self.subTest(jalur=jalur), self.assertRaises(GalatLayanan) as tangkap:
                self.jaringan.minta("GET", HOST, jalur).objek()
            self.assertEqual("jawaban", tangkap.exception.kode)

    def test_dialirkan_ke_berkas(self):
        tujuan = io.BytesIO()
        jawaban = self.jaringan.minta("GET", HOST, "/besar", ke=tujuan)
        self.assertEqual((b"", 5000), (jawaban.isi, len(tujuan.getvalue())))

    def test_galat_tidak_memuat_url_atau_header(self):
        rahasia = "token-UJI-palsu-sangat-rahasia"
        for header, query in (({"x-kunci": rahasia + "\r\n"}, ()), ({}, (("access_token", rahasia),))):
            galat = self.gagal("jaringan" if header else "pengalihan", "/alih", header=header, query=query)
            self.assertNotIn(rahasia, "".join(traceback.format_exception(galat)))


if __name__ == "__main__":
    unittest.main()
