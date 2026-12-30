"""CLI: akun, sandi, token, dan impor benih."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import kelola
from bantu import JPG, MP4, PNG, SANDI, SANDI_BARU
from konten import auth, db, layanan_konten
from konten.semua import semua


class KasusCli(unittest.TestCase):
    def setUp(self):
        sementara = tempfile.TemporaryDirectory()
        self.addCleanup(sementara.cleanup)
        self.dasar = Path(sementara.name)
        self.env = {"KONTEN_DATA": str(self.dasar / "data"), "HOME": str(self.dasar)}

    def jalankan(self, *argumen, masukan=""):
        keluar, galat = io.StringIO(), io.StringIO()
        with mock.patch("sys.stdin", io.StringIO(masukan)), contextlib.redirect_stdout(keluar), \
                contextlib.redirect_stderr(galat):
            kode = kelola.main(list(argumen), self.env)
        return kode, keluar.getvalue() + galat.getvalue()

    def sambung(self):
        return db.sambungan(self.dasar / "data" / "konten.db")


class TesAkunCli(KasusCli):
    def test_akun_sandi_dan_token(self):
        self.assertEqual(0, self.jalankan("siapkan")[0])
        self.assertEqual(0, self.jalankan("siapkan")[0])
        kode, teks = self.jalankan("akun", "Bos", "--peran", "pemilik", masukan=SANDI + "\n")
        self.assertEqual(0, kode, teks)
        self.assertNotIn(SANDI, teks)
        self.assertEqual(1, self.jalankan("akun", "bos", masukan=SANDI + "\n")[0])
        self.assertEqual(1, self.jalankan("akun", "Lain", masukan="pendek\n")[0])
        self.assertEqual(0, self.jalankan("sandi", "BOS", masukan=SANDI_BARU + "\n")[0])
        self.assertEqual(1, self.jalankan("sandi", "hantu", masukan=SANDI_BARU + "\n")[0])
        kode, teks = self.jalankan("token", "claude")
        token = teks.strip().splitlines()[-1] if teks.strip() else ""
        with self.sambung() as con:
            baris = con.execute("SELECT peran, sandi_hash FROM pengguna").fetchall()
            tersimpan = con.execute("SELECT hash FROM token_api").fetchone()["hash"]
        self.assertEqual(["pemilik"], [b["peran"] for b in baris])
        self.assertNotIn(SANDI_BARU, baris[0]["sandi_hash"])
        self.assertEqual(64, len(tersimpan))
        self.assertNotEqual(token, tersimpan)


class TesImpor(KasusCli):
    def setUp(self):
        super().setUp()
        for nama, isi in (("a.png", PNG), ("v.mp4", MP4), ("s.jpg", JPG), ("palsu.png", b"bukan gambar")):
            (self.dasar / nama).write_bytes(isi)
        self.benih = self.dasar / "benih.json"

    def tulis(self, **isi):
        dasar = {
            "konten": [{"kode": "V1", "bentuk": "reels", "judul": "Satu", "tgl": "2027-01-05", "jam": "19.00",
                        "caption": "c", "kelompok": "SASMO", "berkas": [str(self.dasar / "v.mp4")],
                        "tayang": {"ig": {}, "tt": {"pin": "p tt", "berkas": ["a.png"]}}}],
            "story": [{"tgl": "2027-01-15", "jam": "11.00", "tema": "Kuis", "berkas": ["s.jpg"]}],
            "bank": [{"jenis": "ide", "judul": "Ide", "asal": "Claude", "bentuk": "feed",
                      "kelompok": "Soal tebak"}],
            "kampanye": {"nama": "Uji", "tujuan": "t", "pesan": ["a"]},
            "iklan": [{"judul": "Iklan", "pesan_ke": 1, "format": "Gambar", "feed": "a.png", "tegak": None}],
        }
        self.benih.write_text(json.dumps({**dasar, **isi}))

    def keadaan(self):
        with self.sambung() as con:
            return semua(con, auth.Identitas("x", "pemilik"))

    def disk(self):
        return sorted(p.name for p in (self.dasar / "data" / "berkas").iterdir())

    def test_impor_idempoten_dan_tidak_menimpa(self):
        self.tulis()
        kode, teks = self.jalankan("impor", str(self.benih))
        self.assertEqual(0, kode, teks)
        hasil, berkas = self.keadaan(), self.disk()
        konten = hasil["konten"][0]
        self.assertEqual(("V1", "p tt", None), (konten["kode"], konten["tayang"]["tt"]["pin"], konten["tayang"]["ig"]["pin"]))
        self.assertEqual("video/mp4", konten["berkas"][0]["tipe"])
        self.assertEqual("SASMO", konten["kelompok"])
        self.assertEqual("a.png", konten["tayang"]["tt"]["berkas"][0]["nama"])
        self.assertEqual("s.jpg", hasil["story"][0]["berkas"][0]["nama"])
        self.assertEqual("Soal tebak", hasil["bank"][0]["kelompok"])
        self.assertEqual("a.png", hasil["iklan"][0]["berkas"]["feed"]["nama"])
        self.assertIsNone(hasil["iklan"][0]["berkas"]["tegak"])
        self.assertEqual(3, len(berkas), "a.png dipakai dua kali tetapi disalin sekali")
        with self.sambung() as con:
            layanan_konten.ubah(con, konten["id"], {"judul": "Diubah tim"})
            con.execute("UPDATE kampanye SET nama = 'Nama tim'")
        kode, teks = self.jalankan("impor", str(self.benih))
        self.assertEqual(0, kode, teks)
        ulang = self.keadaan()
        self.assertEqual("Diubah tim", ulang["konten"][0]["judul"])
        self.assertEqual("Nama tim", ulang["kampanye"]["nama"])
        self.assertEqual([1, 1, 1, 1], [len(ulang[k]) for k in ("konten", "story", "bank", "iklan")])
        self.assertEqual(berkas, self.disk())

    def test_berkas_hilang_dilaporkan_dan_exit_1(self):
        butir = {"kode": "V2", "bentuk": "reels", "judul": "Dua", "berkas": ["tidak-ada.mp4", "palsu.png", "a.png"]}
        rusak = {"kode": "V3", "bentuk": "x", "judul": "Rusak", "berkas": ["a.png"]}
        self.tulis(konten=[butir, rusak, "bukan objek"], story=[], iklan=[])
        kode, teks = self.jalankan("impor", str(self.benih))
        self.assertEqual(1, kode)
        for bagian in ("tidak-ada.mp4", "palsu.png", "konten ke-2", "konten ke-3"):
            self.assertIn(bagian, teks)
        hasil = self.keadaan()
        self.assertEqual(["V2"], [k["kode"] for k in hasil["konten"]])
        self.assertEqual(["a.png"], [b["nama"] for b in hasil["konten"][0]["berkas"]])
        self.assertEqual(1, len(hasil["bank"]))
        self.assertEqual(1, len(self.disk()))

    def test_butir_gagal_tidak_meninggalkan_salinan(self):
        iklan = {"judul": "Salah", "format": "Poster", "feed": "a.png"}
        self.tulis(konten=[], story=[], iklan=[iklan])
        self.assertEqual(1, self.jalankan("impor", str(self.benih))[0])
        self.assertEqual([], self.disk())

    def test_benih_tidak_terbaca(self):
        self.assertEqual(1, self.jalankan("impor", str(self.dasar / "tidak.json"))[0])


if __name__ == "__main__":
    unittest.main()
