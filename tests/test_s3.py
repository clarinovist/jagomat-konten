"""Tanda tangan SigV4 dan penguraian daftar objek."""

import hashlib
import unittest

from tiruan import ENV, Tiruan
from konten.galat import GalatLayanan
from konten.kunci_env import dari_env
from konten.s3 import KlienS3, _urai_daftar, tandatangani

HOST = "a" * 32 + ".r2.cloudflarestorage.com"


class TesS3(unittest.TestCase):
    def test_tanda_tangan_sama_dengan_acuan(self):
        """Nilai acuan dihitung dengan klien R2 yang sudah dipakai di aplikasi Jagomat."""
        sidik = hashlib.sha256(b"isi").hexdigest()
        header = {"host": HOST, "x-amz-content-sha256": sidik, "x-amz-date": "20270102T030405Z"}
        query = (("list-type", "2"), ("prefix", "berkas/a b~+"))
        for metode, jalur, kueri, tanda in (
            ("PUT", "/jagomat-konten/berkas/abc", (),
             "33c789578ee4203d72ff75d3f2da39b9a7ceb25de74cfaad18ec1ed549d0aa2c"),
            ("GET", "/jagomat-konten", query,
             "723c6e072512b0b498cd37c6113bda4e983d8a023a025b2da39feb8a4aac497a"),
        ):
            hasil = tandatangani(metode, jalur, kueri, header, sidik, "id-uji", "rahasia-uji")
            self.assertEqual(
                "AWS4-HMAC-SHA256 Credential=id-uji/20270102/auto/s3/aws4_request, "
                f"SignedHeaders=host;x-amz-content-sha256;x-amz-date, Signature={tanda}", hasil)

    def test_daftar_berhalaman(self):
        tiruan = Tiruan()
        tiruan.r2.per_halaman = 2
        tiruan.r2.objek = {f"berkas/{n}": b"x" * n for n in range(1, 6)}
        klien = KlienS3(tiruan, dari_env(ENV)["r2"].nilai)
        self.assertEqual({f"berkas/{n}": n for n in range(1, 6)}, klien.daftar("berkas/"))
        self.assertEqual(3, len(tiruan.panggilan))

    def test_daftar_rusak_atau_berbahaya_ditolak(self):
        for isi in (b"<!DOCTYPE a [<!ENTITY b 'c'>]><a>&b;</a>", "<a/>".encode("utf-16"), b"bukan xml",
                    b"<a><Contents><Key>k</Key></Contents></a>"):
            with self.subTest(isi=isi[:20]), self.assertRaises(GalatLayanan):
                _urai_daftar(isi)

    def test_penolakan(self):
        tiruan = Tiruan()
        klien = KlienS3(tiruan, dari_env(ENV)["r2"].nilai)
        for status, kode in ((403, "ditolak"), (404, "tidak_ketemu"), (500, "jaringan"), (429, "kuota")):
            tiruan.r2.status = status
            with self.subTest(status=status), self.assertRaises(GalatLayanan) as tangkap:
                klien.daftar("berkas/")
            self.assertEqual(kode, tangkap.exception.kode)


if __name__ == "__main__":
    unittest.main()
