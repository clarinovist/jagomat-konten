"""Alat bantu tes: server di port 0 dengan folder sementara, dan klien kecil."""

import http.client
import json
import secrets
import tempfile
import threading
import unittest
from dataclasses import dataclass, replace
from pathlib import Path

from konten import auth, db, layanan_akun
from konten.aplikasi import buat_server
from konten.konfig import BatasUnggah, Konfig

SANDI = secrets.token_urlsafe(12)
SANDI_BARU = secrets.token_urlsafe(12)
PNG = b"\x89PNG\r\n\x1a\n" + bytes(range(200))
JPG = b"\xff\xd8\xff\xe0" + b"j" * 100
MP4 = b"\x00\x00\x00\x18ftypisom" + bytes(range(256)) * 4


@dataclass(frozen=True)
class Jawab:
    status: int
    kepala: dict
    isi: bytes

    @property
    def json(self):
        return json.loads(self.isi)


@dataclass(frozen=True)
class Klien:
    port: int
    kepala: tuple = ()

    def dengan(self, **kepala) -> "Klien":
        tambahan = tuple((k.replace("_", "-"), v) for k, v in kepala.items())
        return replace(self, kepala=(*self.kepala, *tambahan))

    def minta(self, metode, jalur, data=None, badan=None, kepala=None, csrf=True) -> Jawab:
        semua = dict(self.kepala)
        if csrf and metode != "GET":
            semua["X-Konten"] = "1"
        if data is not None:
            badan = json.dumps(data).encode()
            semua["Content-Type"] = "application/json"
        semua.update(kepala or {})
        con = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            con.request(metode, jalur, body=badan, headers=semua)
            balas = con.getresponse()
            return Jawab(balas.status, dict(balas.getheaders()), balas.read())
        finally:
            con.close()


class KasusServer(unittest.TestCase):
    pengaturan_konfig: dict = {}

    def setUp(self):
        sementara = tempfile.TemporaryDirectory()
        self.addCleanup(sementara.cleanup)
        self.dasar = Path(sementara.name)
        statis = self.dasar / "statis"
        (statis / "js").mkdir(parents=True)
        (statis / "index.html").write_text("<!doctype html><title>Masuk</title>")
        (statis / "js" / "app.js").write_text("export const a = 1;")
        (self.dasar / "rahasia.js").write_text("RAHASIA")
        isian = {"port": 0, "catat_log": False, "batas_unggah": BatasUnggah(64 * 1024, 64 * 1024), **self.pengaturan_konfig}
        self.konfig = Konfig(data=self.dasar / "data", statis=statis, **isian)
        self.server = buat_server(self.konfig, **self.argumen_server())
        utas = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01})
        utas.start()
        self.addCleanup(self._matikan, utas)
        self.anonim = Klien(self.server.server_address[1])

    def argumen_server(self) -> dict:
        """Argumen tambahan buat_server, mis. kunci sambungan dan jaringan tiruan."""
        return {}

    def _matikan(self, utas):
        self.server.shutdown()
        self.server.server_close()
        utas.join(timeout=5)

    def buat_akun(self, nama, peran="tim", sandi=SANDI):
        with db.sambungan(self.konfig.jalur_db) as con:
            layanan_akun.tambah(con, nama, peran, sandi)

    def masuk(self, nama, sandi=SANDI) -> Klien:
        jawab = self.anonim.minta("POST", "/api/masuk", {"nama": nama, "sandi": sandi})
        self.assertEqual(200, jawab.status, jawab.isi)
        return self.anonim.dengan(Cookie=jawab.kepala["Set-Cookie"].split(";")[0])

    def pemilik(self) -> Klien:
        self.buat_akun("Bos", "pemilik")
        return self.masuk("Bos")

    def tim(self) -> Klien:
        self.buat_akun("Sari", "tim")
        return self.masuk("Sari")

    def token(self) -> Klien:
        with db.sambungan(self.konfig.jalur_db) as con:
            nilai = auth.buat_token_api(con, "claude")
        return self.anonim.dengan(Authorization=f"Bearer {nilai}")

    def ok(self, klien, metode, jalur, data=None, **lain) -> dict:
        jawab = klien.minta(metode, jalur, data, **lain)
        self.assertEqual(200, jawab.status, jawab.isi)
        return jawab.json

    def gagal(self, status, klien, metode, jalur, data=None, **lain) -> str:
        jawab = klien.minta(metode, jalur, data, **lain)
        self.assertEqual(status, jawab.status, jawab.isi)
        return jawab.json["galat"]

    def konten_baru(self, klien, **isi) -> dict:
        data = {"judul": "Judul", "bentuk": "reels", "platform": ["ig", "tt"], **isi}
        hasil = self.ok(klien, "POST", "/api/konten", data)
        return max(hasil["konten"], key=lambda k: k["id"])

    def berkas_disk(self) -> list:
        return sorted(p.name for p in self.konfig.dir_berkas.iterdir())
