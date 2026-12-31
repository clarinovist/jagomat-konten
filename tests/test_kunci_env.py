"""Kunci dari environment: kosong, sebagian, bentuk salah, dan repr yang tersamar."""

import unittest

from tiruan import ENV, RAHASIA
from konten.kunci_env import ADA, KOSONG, TIDAK_LENGKAP, dari_env

LAYANAN = ("r2", "youtube", "instagram", "tiktok", "analitik", "meta")


class TesKunci(unittest.TestCase):
    def test_kosong_dan_lengkap(self):
        self.assertEqual({KOSONG}, {i.keadaan for i in dari_env({}).values()})
        self.assertEqual({KOSONG}, {i.keadaan for i in dari_env(dict.fromkeys(ENV, "  ")).values()})
        isian = dari_env(ENV)
        self.assertEqual(set(LAYANAN), set(isian))
        self.assertEqual({ADA}, {i.keadaan for i in isian.values()})
        self.assertEqual("jagomat-konten", isian["r2"].nilai.bucket)

    def test_sebagian_atau_bentuk_salah(self):
        for nama, env in (
            ("r2", {"KONTEN_R2_BUCKET": "jagomat-konten"}),
            ("r2", {**ENV, "KONTEN_R2_RAHASIA": ""}),
            ("r2", {**ENV, "KONTEN_R2_ID_AKUN": "contoh.com/#"}),
            ("r2", {**ENV, "KONTEN_R2_ID_AKUN": "A" * 32}),
            ("r2", {**ENV, "KONTEN_R2_BUCKET": "Bucket_Besar"}),
            ("youtube", {"KONTEN_YT_KANAL": "@kanaluji"}),
            ("youtube", {**ENV, "KONTEN_YT_KANAL": "https://youtube.com/@x"}),
            ("instagram", {"KONTEN_IG_TOKEN": "token dengan spasi panjang sekali"}),
            ("instagram", {"KONTEN_IG_TOKEN": "pendek"}),
            ("instagram", {"KONTEN_IG_TOKEN": "baris-satu-panjang\r\nX-Sisip: 1 panjang"}),
            ("meta", {**ENV, "KONTEN_META_AKUN": "1234567"}),
            ("analitik", {**ENV, "KONTEN_YA_RAHASIA": ""}),
            ("analitik", {**ENV, "KONTEN_YA_ID": "123456789012-uji.contoh.com"}),
            ("tiktok", {**ENV, "KONTEN_TT_RAHASIA": ""}),
            ("tiktok", {**ENV, "KONTEN_TT_KUNCI": "pendek"}),
            ("tiktok", {**ENV, "KONTEN_TT_KUNCI": "ada-tanda-hubung"}),
            ("tiktok", {**ENV, "KONTEN_TT_RAHASIA": "baris-satu-panjang\r\nX-Sisip: 1"}),
        ):
            with self.subTest(nama=nama, env=sorted(env)):
                isian = dari_env(env)[nama]
                self.assertEqual((TIDAK_LENGKAP, None), (isian.keadaan, isian.nilai))

    def test_repr_tidak_memuat_nilai(self):
        isian = dari_env(ENV)
        teks = repr(isian) + str(isian) + "".join(repr(i.nilai) + f"{i.nilai}" for i in isian.values())
        for nilai in (*ENV.values(),):
            self.assertNotIn(nilai, teks)
        self.assertEqual(8, len(RAHASIA))


if __name__ == "__main__":
    unittest.main()
