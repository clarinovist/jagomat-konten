"""YouTube Analytics: izin pemilik kanal, rata-rata ditonton, dan subscriber baru per video."""

import contextlib
import io
import json
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlsplit

import kelola
from test_kelola import KasusCli
from test_tarik import KasusTarik
from tiruan import ENV, TOKEN_YA, Tiruan
from tiruan_layanan import VIDEO, YA, YA_TOKEN, YT, laporan, pasang_analitik
from konten import token_analitik
from konten.galat import GalatLayanan

KANAL = "/youtube/v3/channels"
LAPORAN = "/v2/reports"
PESAN_IZIN = "Izin YouTube Analytics belum diberikan atau sudah dicabut. Jalankan langkah izin di server."
SCOPE = "https://www.googleapis.com/auth/yt-analytics.readonly https://www.googleapis.com/auth/youtube.readonly"


class TesTarikan(KasusTarik):
    def setUp(self):
        super().setUp()
        pasang_analitik(self.tiruan)
        self.izinkan_analitik()
        self.nomor = self.tayang("yt", f"https://youtu.be/{VIDEO}")

    def test_angka_masuk_dan_terkunci(self):
        self.catat(self.nomor, "yt", {"view": 700, "tonton": 10})
        hasil = self.ambil(self.bos, "analitik")
        self.assertEqual(("tersambung", "Kanal Uji", ""), (hasil["status"], hasil["identitas"], hasil["galat"]))
        self.assertEqual({"view": 700, "tonton": 48.3, "subs": 3}, self.angka(self.nomor, "yt"))
        isi = {"jenis": "konten", "ref": self.nomor, "platform": "yt", "nilai": {"tonton": 50}}
        self.gagal(409, self.bos, "PUT", "/api/insight", isi)
        self.catat(self.nomor, "yt", {"view": 800})
        self.assertEqual({"view": 800, "tonton": 48.3, "subs": 3}, self.angka(self.nomor, "yt"))

    def test_isi_permintaan(self):
        self.ambil(self.bos, "analitik")
        [tukar] = self.tiruan.ke(YA_TOKEN)
        self.assertEqual({"client_id": [ENV["KONTEN_YA_ID"]], "client_secret": [ENV["KONTEN_YA_RAHASIA"]],
                          "grant_type": ["refresh_token"], "refresh_token": [TOKEN_YA["segar"]]},
                         parse_qs(tukar.badan.decode()))
        [minta] = self.tiruan.ke(YA)
        self.assertEqual(("channel==MINE", f"video=={VIDEO}", "views,averageViewPercentage,subscribersGained"),
                         tuple(minta.query[k] for k in ("ids", "filters", "metrics")))
        self.assertEqual(f"Bearer {TOKEN_YA['akses']}", minta.header["Authorization"])

    def test_di_atas_100_persen_tetap_apa_adanya(self):
        """Penonton Shorts bisa mengulang; angkanya tidak dipotong dan formulir lain tetap bisa disimpan."""
        pasang_analitik(self.tiruan, laporan(tonton=131.04, subs=0))
        self.ambil(self.bos, "analitik")
        self.catat(self.nomor, "yt", {"view": 9})
        self.assertEqual({"view": 9, "tonton": 131.0, "subs": 0}, self.angka(self.nomor, "yt"))

    def test_belum_ada_data_atau_rusak_tidak_menimpa(self):
        self.catat(self.nomor, "yt", {"tonton": 40, "subs": 2})
        kepala = laporan()["columnHeaders"]
        for jawaban, pesan in (({"columnHeaders": kepala}, "Belum ada angka"), (laporan(0, 0, 0), "Belum ada angka"),
                               ({"columnHeaders": kepala, "rows": [[1]]}, "tidak terbaca"),
                               ({"columnHeaders": kepala, "rows": "x"}, "tidak terbaca"),
                               (laporan("x", None), "Belum ada angka"), ((403, {}), "Izin kunci kurang")):
            pasang_analitik(self.tiruan, jawaban)
            hasil = self.ambil(self.bos, "analitik")
            self.assertEqual("tersambung", hasil["status"])
            self.assertIn(pesan, hasil["galat"])
            self.assertEqual({"tonton": 40, "subs": 2}, self.angka(self.nomor, "yt"), jawaban)

    def test_satu_video_gagal_yang_lain_tetap_masuk(self):
        lain = self.tayang("yt", "https://youtu.be/vidUJI00002", tgl="2020-01-01")
        for status in (400, 403, 500):
            pasang_analitik(self.tiruan, lambda p, s=status: (s, {}) if VIDEO in p.query["filters"] else laporan())
            self.assertTrue(self.ambil(self.bos, "analitik")["galat"])
            self.assertEqual(3, self.angka(lain, "yt")["subs"])
            self.assertIsNone(self.angka(self.nomor, "yt"))

    def test_kuota_menghentikan_sisanya(self):
        self.tayang("yt", "https://youtu.be/vidUJI00002")
        pasang_analitik(self.tiruan, (429, {}))
        self.assertIn("Batas pemakaian", self.ambil(self.bos, "analitik")["galat"])
        self.assertEqual(1, len(self.tiruan.ke(YA)))

    def test_gangguan_berturut_turut_menghentikan_sisanya(self):
        for nomor in range(2, 7):
            self.tayang("yt", f"https://youtu.be/vidUJI{nomor:05d}")
        pasang_analitik(self.tiruan, (503, {}))
        self.assertIn("tidak bisa dihubungi", self.ambil(self.bos, "analitik")["galat"])
        self.assertEqual(3, len(self.tiruan.ke(YA)))

    def test_izin_dicabut_atau_client_salah(self):
        for sebab, pesan in (("invalid_grant", PESAN_IZIN), ("invalid_client", "Kunci ditolak layanan.")):
            self.tiruan.pasang(YA_TOKEN, "/token", (400, {"error": sebab, "error_description": "rahasia"}))
            self.assertEqual(pesan, self.ambil(self.bos, "analitik")["galat"])
        for jawaban, pesan in (((503, b"<html>"), "tidak bisa dihubungi"), ({"access_token": "a b"}, "tidak terbaca"),
                               ((400, {"error": ["x"]}), "menolak permintaan")):
            self.tiruan.pasang(YA_TOKEN, "/token", jawaban)
            self.assertIn(pesan, self.ambil(self.bos, "analitik")["galat"])

    def test_tanpa_izin_atau_berkas_rusak_tidak_memanggil(self):
        berkas = self.konfig.data / token_analitik.NAMA
        utuh = json.loads(berkas.read_text())
        for isi in ("rusak", "[1]", "{}",
                    json.dumps({**utuh, "asal": "lain"}), json.dumps({**utuh, "segar": "a\r\nb"})):
            berkas.write_text(isi)
            self.assertEqual(PESAN_IZIN, self.ambil(self.bos, "analitik")["galat"], isi)
        berkas.unlink()
        hasil = self.ambil(self.bos, "analitik")
        self.assertEqual(("menunggu", PESAN_IZIN), (hasil["status"], hasil["galat"]))
        self.assertEqual([], self.tiruan.panggilan)

    def test_rahasia_tidak_keluar(self):
        def putus(panggilan):
            raise GalatLayanan("jaringan")

        for jawaban in (laporan(), (401, {"error": {"message": TOKEN_YA["akses"]}}), putus):
            pasang_analitik(self.tiruan, jawaban)
            with contextlib.redirect_stderr(io.StringIO()) as log:
                isi = self.bos.minta("POST", "/api/sambungan/analitik/ambil").isi.decode()
            for rahasia in (*TOKEN_YA.values(), ENV["KONTEN_YA_RAHASIA"], ENV["KONTEN_YA_ID"]):
                self.assertNotIn(rahasia, isi + log.getvalue())
        self.assertNotIn(TOKEN_YA["akses"], str([(p.jalur, p.query) for p in self.tiruan.panggilan]))


class TesIzinCli(KasusCli):
    KODE = "4/UJI-palsu-kode"
    JAWAB = {"access_token": TOKEN_YA["akses"], "refresh_token": TOKEN_YA["segar"], "scope": SCOPE}

    def setUp(self):
        super().setUp()
        self.env = {**self.env, **{k: ENV[k] for k in ("KONTEN_YA_ID", "KONTEN_YA_RAHASIA")}}
        self.tiruan = Tiruan()
        pasang_analitik(self.tiruan)
        self.tiruan.pasang(YA_TOKEN, "/token", self.JAWAB)

    def alamat_balik(self, penanda: str) -> str:
        return f"https://konten.jagomat.id/?state={penanda}&code={self.KODE.replace('/', '%2F')}&scope=x"

    def izin(self, balasan=None) -> tuple[int, str]:
        keluar, galat = io.StringIO(), io.StringIO()

        def tanya(prompt=""):
            alamat = next(b for b in keluar.getvalue().splitlines() if b.startswith("https://accounts.google.com/"))
            return (balasan or self.alamat_balik)(parse_qs(urlsplit(alamat).query)["state"][0])

        with mock.patch("getpass.getpass", tanya), contextlib.redirect_stdout(keluar), \
                contextlib.redirect_stderr(galat):
            kode = kelola.main(["youtube"], self.env, jaringan=self.tiruan)
        return kode, keluar.getvalue() + galat.getvalue()

    @property
    def berkas(self):
        return self.dasar / "data" / token_analitik.NAMA

    def test_sukses(self):
        kode, teks = self.izin()
        self.assertEqual(0, kode, teks)
        self.assertIn("Tersambung ke kanal Kanal Uji", teks)
        alamat = next(b for b in teks.splitlines() if b.startswith("https://accounts.google.com/o/oauth2/v2/auth?"))
        query = {k: v[0] for k, v in parse_qs(urlsplit(alamat).query).items()}
        harapan = {"client_id": ENV["KONTEN_YA_ID"], "scope": SCOPE, "access_type": "offline",
                   "response_type": "code", "redirect_uri": "https://konten.jagomat.id/"}
        self.assertEqual(harapan, {k: query[k] for k in harapan})
        self.assertIn("consent", query["prompt"])
        tukar = parse_qs(self.tiruan.panggilan[0].badan.decode())
        self.assertEqual(([self.KODE], ["authorization_code"], ["https://konten.jagomat.id/"]),
                         (tukar["code"], tukar["grant_type"], tukar["redirect_uri"]))
        self.assertEqual(0o600, self.berkas.stat().st_mode & 0o777)
        self.assertEqual(TOKEN_YA["segar"], json.loads(self.berkas.read_text())["segar"])
        for rahasia in (ENV["KONTEN_YA_RAHASIA"], self.KODE, *TOKEN_YA.values()):
            self.assertNotIn(rahasia, teks)

    def test_alamat_balik_ditolak_tanpa_memanggil(self):
        for balasan, pesan in (
            (lambda s: self.alamat_balik("lain"), "bukan dari percobaan ini"),
            (lambda s: f"https://konten.jagomat.id/?error=access_denied&state={s}", "Google tidak memberi izin"),
        ):
            kode, teks = self.izin(balasan)
            self.assertEqual(1, kode)
            self.assertIn(pesan, teks)
        self.assertEqual([], self.tiruan.panggilan)
        self.assertFalse(self.berkas.exists())

    def test_jawaban_tidak_cukup_tidak_disimpan(self):
        for jawaban, pesan in (
            ({**self.JAWAB, "scope": SCOPE.split()[0]}, "kurang: youtube.readonly"),
            ({**self.JAWAB, "refresh_token": None}, "tidak terbaca"),
            ((400, {"error": "invalid_grant", "error_description": self.KODE}), "Ulangi dari awal"),
        ):
            self.tiruan.pasang(YA_TOKEN, "/token", jawaban)
            kode, teks = self.izin()
            self.assertEqual(1, kode)
            self.assertIn(pesan, teks)
            self.assertNotIn(self.KODE, teks)
        self.assertFalse(self.berkas.exists())

    def test_akun_tanpa_kanal_tidak_disimpan(self):
        self.tiruan.pasang(YT, KANAL, {"pageInfo": {}})
        kode, teks = self.izin()
        self.assertEqual(1, kode)
        self.assertIn("tidak punya kanal YouTube", teks)
        self.assertFalse(self.berkas.exists())

    def test_kunci_belum_terpasang(self):
        for env, pesan in (({"KONTEN_YA_ID": "", "KONTEN_YA_RAHASIA": ""}, "belum terpasang"),
                           ({"KONTEN_YA_RAHASIA": ""}, "belum lengkap")):
            with mock.patch.object(self, "env", {**self.env, **env}):
                kode, teks = self.izin()
            self.assertEqual(1, kode)
            self.assertIn(pesan, teks)


if __name__ == "__main__":
    unittest.main()
