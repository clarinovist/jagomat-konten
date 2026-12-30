"""Gambar kecil yang terikat ke berkas fisik."""

import io
import unittest

from bantu import JPG, MP4, PNG, KasusServer
from konten import db, layanan_mini
from konten.galat import Galat

WEBP = b"RIFF\x10\x00\x00\x00WEBPVP8 " + b"w" * 40
BATAS = 300 * 1024


class Aliran(io.BytesIO):
    """Badan permintaan tiruan; saat_baca dijalankan sekali di tengah pembacaan."""

    def __init__(self, isi, saat_baca=None):
        super().__init__(isi)
        self.panjang = len(isi)
        self._saat_baca = saat_baca

    def read(self, jumlah=-1):
        if self._saat_baca:
            self._saat_baca, aksi = None, self._saat_baca
            aksi()
        return super().read(jumlah)


class TesMini(KasusServer):
    def setUp(self):
        super().setUp()
        self.sari = self.tim()
        self.nomor = self.konten_baru(self.sari)["id"]
        jalur = f"/api/berkas?jenis=konten&ref={self.nomor}&nama=v.mp4"
        self.berkas = self.sari.minta("POST", jalur, badan=MP4).json["konten"][0]["berkas"][0]
        self.jalur = f"/api/berkas/{self.berkas['id']}/mini"

    def baris_mini(self) -> int:
        with db.sambungan(self.konfig.jalur_db) as con:
            return con.execute("SELECT COUNT(*) FROM mini").fetchone()[0]

    def kirim(self, isi, klien=None):
        return (klien or self.sari).minta("POST", self.jalur, badan=isi)

    def pertama(self) -> dict:
        return self.ok(self.sari, "GET", "/api/semua")["konten"][0]["berkas"][0]

    def test_pasang_lalu_ambil_dan_ganti(self):
        self.assertIsNone(self.berkas["mini"])
        self.gagal(404, self.sari, "GET", f"/berkas/{self.berkas['id']}/mini")
        for isi, tipe in ((PNG, "image/png"), (JPG, "image/jpeg"), (WEBP, "image/webp")):
            jawab = self.kirim(isi)
            self.assertEqual((200, {"ok": True}), (jawab.status, jawab.json))
            url = self.pertama()["mini"]
            self.assertEqual(f"/berkas/{self.berkas['id']}/mini", url)
            ambil = self.sari.minta("GET", url)
            self.assertEqual((200, isi, tipe, "nosniff"),
                             (ambil.status, ambil.isi, ambil.kepala["Content-Type"],
                              ambil.kepala["X-Content-Type-Options"]))
        self.assertEqual(1, self.baris_mini())
        self.assertEqual(1, len(self.berkas_disk()))

    def test_wajib_masuk_dan_csrf(self):
        self.assertEqual(401, self.kirim(PNG, self.anonim).status)
        self.assertEqual(403, self.sari.minta("POST", self.jalur, badan=PNG, csrf=False).status)
        self.kirim(PNG)
        self.gagal(401, self.anonim, "GET", f"/berkas/{self.berkas['id']}/mini")
        self.assertEqual(200, self.kirim(JPG, self.token()).status)

    def test_tepat_batas_diterima_lebih_ditolak(self):
        self.assertEqual(413, self.kirim(PNG + b"0" * (BATAS - len(PNG) + 1)).status)
        self.assertEqual(0, self.baris_mini())
        self.assertEqual(200, self.kirim(PNG + b"0" * (BATAS - len(PNG))).status)

    def test_hanya_gambar(self):
        for isi in (MP4, b"<svg></svg>", b"GIF89a" + b"0" * 40, b""):
            with self.subTest(isi=isi[:8]):
                self.assertEqual(400, self.kirim(isi).status)
        self.assertEqual(0, self.baris_mini())
        self.gagal(404, self.sari, "POST", "/api/berkas/999/mini", badan=PNG)

    def test_salinan_ikut_memakai_dan_terhapus_bersama_berkas_fisik(self):
        self.kirim(PNG)
        self.ok(self.sari, "PUT", f"/api/konten/{self.nomor}/tayang/ig", {"status": "Sudah tayang"})
        hasil = self.ok(self.sari, "POST", f"/api/konten/{self.nomor}/ulang", {"tgl": None})
        salinan = max(hasil["konten"], key=lambda k: k["id"])["berkas"][0]
        self.assertEqual(f"/berkas/{salinan['id']}/mini", salinan["mini"])
        self.ok(self.sari, "DELETE", f"/api/berkas/{self.berkas['id']}")
        self.assertEqual(PNG, self.sari.minta("GET", salinan["mini"]).isi)
        self.ok(self.sari, "DELETE", f"/api/berkas/{salinan['id']}")
        self.assertEqual((0, []), (self.baris_mini(), self.berkas_disk()))

    def test_berkas_dilepas_saat_mini_dikirim_tidak_meninggalkan_yatim(self):
        def lepas():
            self.ok(self.sari, "DELETE", f"/api/berkas/{self.berkas['id']}")

        with db.sambungan(self.konfig.jalur_db) as con:
            with self.assertRaises(Galat) as tangkap:
                layanan_mini.pasang(con, self.berkas["id"], Aliran(PNG, lepas))
        self.assertEqual(404, tangkap.exception.status)
        self.assertEqual(0, self.baris_mini())


if __name__ == "__main__":
    unittest.main()
