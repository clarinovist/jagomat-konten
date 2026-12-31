"""TikTok: izin akun, token yang disegarkan, video sebagai konten, dan angkanya."""

import contextlib
import io
import json
import time
import unittest
from datetime import datetime
from unittest import mock
from urllib.parse import parse_qs, urlsplit

import kelola
from test_tarik import KasusTarik
from tiruan import ENV, TOKEN_TT, Tiruan
from tiruan_layanan import (TT, TT_AKUN, TT_DAFTAR, TT_OK, TT_TOKEN, VIDEO_TT, butir_tiktok,
                            pasang_tiktok)
from test_kelola import KasusCli
from konten import api_tiktok, db, token_tiktok, video_tiktok, waktu
from konten.galat import GalatLayanan

HARI = 86400
BARU = {"access_token": "act.UJI-baru-akses!0002*va", "expires_in": 7200,
        "refresh_token": "rft.UJI-baru-segar!0002*va", "refresh_expires_in": 180 * HARI,
        "scope": "user.info.basic,user.info.stats,video.list", "open_id": "uji"}
PESAN_IZIN = "Izin akun TikTok belum diberikan. Jalankan langkah izin di server."


class TesUraiLink(unittest.TestCase):
    def test_link_lengkap(self):
        for link in (f"https://www.tiktok.com/@akun.uji/video/{VIDEO_TT}",
                     f"https://tiktok.com/@a/photo/{VIDEO_TT}",
                     f"https://m.tiktok.com/@a_b/video/{VIDEO_TT}/?is_from_webapp=1"):
            self.assertEqual(VIDEO_TT, video_tiktok.id_video(link), link)

    def test_link_pendek_dan_rusak(self):
        for link in ("", "http://[", "https://vt.tiktok.com/ZSabc123/", "https://vm.tiktok.com/ZSabc123/",
                     f"https://contoh.com/@a/video/{VIDEO_TT}", f"https://www.tiktok.com/@a<b>/video/{VIDEO_TT}",
                     f"https://tiktok.com.contoh.com/@a/video/{VIDEO_TT}",
                     "https://www.tiktok.com/@a/video/123", "https://www.tiktok.com/@a/video/abcdefgh",
                     f"https://www.tiktok.com/a/video/{VIDEO_TT}", "https://www.tiktok.com/@a"):
            self.assertIsNone(video_tiktok.id_video(link), link)


class TesPostingan(unittest.TestCase):
    def test_reels_dan_foto(self):
        hasil = video_tiktok.postingan(butir_tiktok(caption="Baris\x00 satu\nBaris dua"))
        self.assertEqual(("reels", "Baris satu", "Baris satu\nBaris dua"),
                         (hasil.bentuk, hasil.judul, hasil.caption))
        self.assertEqual(f"https://www.tiktok.com/@akuntt/video/{VIDEO_TT}", hasil.link)
        self.assertEqual("feed", video_tiktok.postingan(butir_tiktok(jenis="photo")).bentuk)

    def test_judul_cadangan_dan_waktu_wib(self):
        isi = {**butir_tiktok(caption=""), "create_time": 1767636420}
        hasil = video_tiktok.postingan(isi)
        self.assertEqual(("Video TikTok", "", "2026-01-06 01.07"),
                         (hasil.judul, hasil.caption, hasil.terbit.strftime("%Y-%m-%d %H.%M")))
        self.assertEqual("Dari title", video_tiktok.postingan({**isi, "title": "Dari title"}).caption)

    def test_butir_rusak_dilewati(self):
        dasar = butir_tiktok()
        for ubah in ({"id": "../x"}, {"id": None}, {"create_time": "x"}, {"create_time": 10**12},
                     {"create_time": 0}, {"create_time": int(time.time()) + HARI}, {"share_url": None},
                     {"share_url": "https://vt.tiktok.com/abc/"},
                     {"share_url": "https://www.tiktok.com/@a/video/7400000000000000999"}):
            self.assertIsNone(video_tiktok.postingan({**dasar, **ubah}), ubah)


class TesGalatApi(unittest.TestCase):
    def kode(self, status: int, isi) -> str:
        tiruan = Tiruan()
        tiruan.pasang(TT, TT_AKUN, (status, isi))
        with self.assertRaises(GalatLayanan) as tangkap:
            api_tiktok.akun(tiruan, "token-uji")
        return tangkap.exception.kode

    def test_peta_kode(self):
        for kode, harapan in (("access_token_invalid", "ditolak"), ("invalid_grant", "ditolak"),
                              ("invalid_client", "ditolak"), ("scope_not_authorized", "izin"),
                              ("scope_permission_missed", "izin"), ("rate_limit_exceeded", "kuota"),
                              ("invalid_params", "permintaan"), ("invalid_request", "permintaan")):
            self.assertEqual(harapan, self.kode(401, {"error": {"code": kode, "message": "rahasia"}}), kode)
            self.assertEqual(harapan, self.kode(200, {"error": kode, "error_description": "rahasia"}), kode)

    def test_tak_dikenal_dan_rusak(self):
        self.assertEqual("jawaban", self.kode(200, {"error": {"code": "aneh"}}))
        self.assertEqual("jawaban", self.kode(200, {"error": {"code": ["x"]}}))
        self.assertEqual("jawaban", self.kode(200, b"<html>"))
        self.assertEqual("jawaban", self.kode(200, {"data": [], "error": TT_OK}))
        self.assertEqual("jaringan", self.kode(503, b"<html>"))
        self.assertEqual("kuota", self.kode(429, {}))


class KasusTiktok(KasusTarik):
    def setUp(self):
        super().setUp()
        pasang_tiktok(self.tiruan)

    @property
    def berkas_token(self):
        return self.konfig.data / token_tiktok.NAMA

    def tersimpan(self) -> dict:
        return json.loads(self.berkas_token.read_text())

    def jalur(self) -> list[str]:
        return [p.jalur for p in self.tiruan.ke(TT)]

    def konten_tt(self) -> list[dict]:
        sql = """SELECT k.*, t.status, t.link FROM konten k JOIN tayang t ON t.konten_id = k.id
                 WHERE t.platform = 'tt' ORDER BY k.id"""
        with db.sambungan(self.konfig.jalur_db) as con:
            return [dict(b) for b in con.execute(sql)]


class TesToken(KasusTiktok):
    def test_belum_ada_izin_menunggu(self):
        hasil = self.ambil(self.bos, "tiktok")
        self.assertEqual(("menunggu", PESAN_IZIN), (hasil["status"], hasil["galat"]))
        self.assertEqual([], self.tiruan.panggilan)

    def test_berkas_rusak_atau_salah_tipe_dianggap_belum_ada(self):
        self.izinkan_tiktok()
        utuh = self.tersimpan()
        rusak = ({"akses_habis": "9"}, {"akses": "a b c d e"}, {"segar": "x\r\nX-Sisip: 1 panjang"}, {"lain": 1})
        for isi in ("rusak", "[1]", *(json.dumps({**utuh, **ubah}) for ubah in rusak)):
            self.berkas_token.write_text(isi)
            self.assertEqual(PESAN_IZIN, self.ambil(self.bos, "tiktok")["galat"], isi)
        self.assertEqual([], self.tiruan.panggilan)

    def test_ganti_client_key_mengabaikan_berkas_lama(self):
        self.izinkan_tiktok(kunci="kunciLAINujiPalsu0000")
        self.assertEqual(PESAN_IZIN, self.ambil(self.bos, "tiktok")["galat"])
        self.assertEqual([], self.tiruan.panggilan)

    def test_token_masih_berlaku_tidak_disegarkan(self):
        self.izinkan_tiktok(akses_sisa=600)
        self.assertEqual("", self.ambil(self.bos, "tiktok")["galat"])
        self.assertNotIn(TT_TOKEN, self.jalur())
        self.assertEqual({f"Bearer {TOKEN_TT['akses']}"}, {p.header["Authorization"] for p in self.tiruan.ke(TT)})

    def test_disegarkan_dan_disimpan_sebelum_dipakai(self):
        self.izinkan_tiktok(akses_sisa=299)
        saat_dipakai = []

        def akun(panggilan):
            saat_dipakai.append((self.tersimpan()["segar"], self.berkas_token.stat().st_mode & 0o777))
            return {"data": {"user": {"display_name": "Akun TikTok Uji"}}, "error": TT_OK}

        self.tiruan.pasang(TT, TT_TOKEN, BARU)
        self.tiruan.pasang(TT, TT_AKUN, akun)
        self.assertEqual("tersambung", self.ambil(self.bos, "tiktok")["status"])
        self.assertEqual([(BARU["refresh_token"], 0o600)], saat_dipakai)
        minta = self.tiruan.ke(TT)[0]
        self.assertEqual(("POST", "application/x-www-form-urlencoded", {}),
                         (minta.metode, minta.header["Content-Type"], minta.query))
        self.assertEqual({"client_key": [ENV["KONTEN_TT_KUNCI"]], "client_secret": [ENV["KONTEN_TT_RAHASIA"]],
                          "grant_type": ["refresh_token"], "refresh_token": [TOKEN_TT["segar"]]},
                         parse_qs(minta.badan.decode()))
        self.assertEqual(BARU["access_token"], self.tersimpan()["akses"])
        self.assertAlmostEqual(time.time() + 7200, self.tersimpan()["akses_habis"], delta=60)

    def test_tanpa_refresh_baru_yang_lama_dipertahankan(self):
        self.izinkan_tiktok(akses_sisa=0, segar_sisa=100 * HARI)
        lama = self.tersimpan()
        self.tiruan.pasang(TT, TT_TOKEN, {"access_token": BARU["access_token"], "expires_in": 7200,
                                          "refresh_token": "", "refresh_expires_in": "x"})
        self.assertEqual("", self.ambil(self.bos, "tiktok")["galat"])
        baru = self.tersimpan()
        self.assertEqual((lama["segar"], lama["segar_habis"], BARU["access_token"]),
                         (baru["segar"], baru["segar_habis"], baru["akses"]))

    def test_gagal_jaringan_tidak_merusak_berkas(self):
        def putus(panggilan):
            raise GalatLayanan("jaringan")

        self.izinkan_tiktok(akses_sisa=0)
        awal = self.berkas_token.read_bytes()
        for jawaban in (putus, (503, b"<html>"), {"tanpa": "token"}):
            self.tiruan.pasang(TT, TT_TOKEN, jawaban)
            self.assertTrue(self.ambil(self.bos, "tiktok")["galat"])
            self.assertEqual(awal, self.berkas_token.read_bytes())
        self.assertEqual({TT_TOKEN}, set(self.jalur()))
        self.assertEqual([token_tiktok.NAMA], [p.name for p in self.konfig.data.iterdir() if "tiktok" in p.name])

    def test_invalid_grant_ditolak(self):
        self.izinkan_tiktok(akses_sisa=0)
        for status in (200, 400):
            self.tiruan.pasang(TT, TT_TOKEN, (status, {"error": "invalid_grant", "error_description": "x"}))
            hasil = self.ambil(self.bos, "tiktok")
            self.assertEqual(("ditolak", "Kunci ditolak layanan."), (hasil["status"], hasil["galat"]))

    def test_peringatan_14_hari_sebelum_habis(self):
        self.izinkan_tiktok(segar_sisa=20 * HARI)
        self.assertEqual("", self.ambil(self.bos, "tiktok")["peringatan"])
        self.izinkan_tiktok(segar_sisa=10 * HARI)
        habis = datetime.fromtimestamp(self.tersimpan()["segar_habis"], waktu.WIB)
        pesan = self.ambil(self.bos, "tiktok")["peringatan"]
        self.assertRegex(pesan, rf"^Izin TikTok habis tanggal {habis.day} \w+ {habis.year}\. "
                                r"Jalankan ulang langkah izin di server\.$")


class TesTarikan(KasusTiktok):
    def setUp(self):
        super().setUp()
        self.izinkan_tiktok()

    def test_video_masuk_dengan_angka_dan_pengikut(self):
        pasang_tiktok(self.tiruan, [butir_tiktok("7400000000000000002", 1, "Baru\nIsi"),
                                    butir_tiktok("7400000000000000001", 200, "Lama", "photo")])
        hasil = self.ambil(self.bos, "tiktok")
        self.assertEqual(("tersambung", "Akun TikTok Uji", ""),
                         (hasil["status"], hasil["identitas"], hasil["galat"]))
        lama, baru = self.konten_tt()
        self.assertEqual(("feed", "Lama", "reels", "Baru"),
                         (lama["bentuk"], lama["judul"], baru["bentuk"], baru["judul"]))
        self.assertEqual(("Sudah tayang", video_tiktok.PENANDA), (baru["status"], baru["catatan"]))
        for konten in (lama, baru):
            self.assertEqual({"view": 1200, "like": 50, "komen": 6, "bagi": 7}, self.angka(konten["id"], "tt"))
        self.assertEqual([654], self.pengikut("tt"))
        self.assertTrue(self.ok(self.bos, "GET", "/api/semua")["sambungan"]["tiktok"])

    def test_paginasi_dengan_penanda_int(self):
        halaman = [[butir_tiktok(f"74000000000000000{n}0")] for n in range(3)]
        pasang_tiktok(self.tiruan, *halaman)
        self.ambil(self.bos, "tiktok")
        badan = [json.loads(p.badan) for p in self.tiruan.ke(TT) if p.jalur == TT_DAFTAR]
        lanjut = [{"max_count": 20, "cursor": penanda} for penanda in (999, 998)]
        self.assertEqual([{"max_count": 20}, *lanjut], badan)
        self.assertEqual(3, len(self.konten_tt()))
        daftar = [p for p in self.tiruan.ke(TT) if p.jalur == TT_DAFTAR][0]
        self.assertEqual(("POST", "application/json", f"Bearer {TOKEN_TT['akses']}"),
                         (daftar.metode, daftar.header["Content-Type"], daftar.header["Authorization"]))

    def test_penanda_tidak_maju_dan_batas_50_halaman(self):
        def daftar(penanda):
            return lambda p: {"data": {"videos": [], "cursor": penanda(p), "has_more": True}, "error": TT_OK}

        for penanda, harapan in ((lambda p: 5, 2), (lambda p: "5", 1), (lambda p: None, 1),
                                 (lambda p: json.loads(p.badan).get("cursor", 1000) - 1, 50)):
            sebelum = self.jalur().count(TT_DAFTAR)
            self.tiruan.pasang(TT, TT_DAFTAR, daftar(penanda))
            self.ambil(self.bos, "tiktok")
            self.assertEqual(harapan, self.jalur().count(TT_DAFTAR) - sebelum)

    def test_galat_halaman_2_yang_sudah_didapat_tetap_dicatat(self):
        def daftar(panggilan):
            if "cursor" in json.loads(panggilan.badan):
                return 429, {"error": {"code": "rate_limit_exceeded"}}
            return {"data": {"videos": [butir_tiktok()], "cursor": 5, "has_more": True}, "error": TT_OK}

        self.tiruan.pasang(TT, TT_DAFTAR, daftar)
        hasil = self.ambil(self.bos, "tiktok")
        self.assertEqual("tersambung", hasil["status"])
        self.assertIn("Batas pemakaian", hasil["galat"])
        self.assertEqual(1200, self.angka(self.konten_tt()[0]["id"], "tt")["view"])

    def test_galat_halaman_1_dilempar(self):
        self.tiruan.pasang(TT, TT_DAFTAR, (429, {"error": {"code": "rate_limit_exceeded"}}))
        hasil = self.ambil(self.bos, "tiktok")
        self.assertIn("Batas pemakaian", hasil["galat"])
        self.assertIsNone(hasil["berhasil"])
        self.assertEqual([], self.konten_tt())

    def test_semua_link_asing_tidak_masuk_dan_galatnya_terlihat(self):
        pasang_tiktok(self.tiruan, [{**butir_tiktok(), "share_url": "https://contoh.com/v/1"}])
        hasil = self.ambil(self.bos, "tiktok")
        self.assertEqual(("tersambung", "Jawaban layanan tidak terbaca."), (hasil["status"], hasil["galat"]))
        self.assertEqual([], self.konten_tt())

    def test_satu_link_asing_yang_sah_tetap_masuk(self):
        asing = {**butir_tiktok("7400000000000000002"), "share_url": None}
        pasang_tiktok(self.tiruan, [asing, butir_tiktok()])
        self.assertEqual("Jawaban layanan tidak terbaca.", self.ambil(self.bos, "tiktok")["galat"])
        [konten] = self.konten_tt()
        self.assertEqual(1200, self.angka(konten["id"], "tt")["view"])

    def test_butir_tanpa_id_atau_waktu_sah_bukan_galat_link(self):
        besok = int(time.time()) + HARI
        rusak = [{**butir_tiktok(), "share_url": None, **ubah}
                 for ubah in ({"create_time": besok}, {"create_time": "x"}, {"id": "../x"})]
        pasang_tiktok(self.tiruan, [*rusak, butir_tiktok("7400000000000000002")])
        self.assertEqual("", self.ambil(self.bos, "tiktok")["galat"])
        self.assertEqual(1, len(self.konten_tt()))

    def test_galat_halaman_didahulukan_dari_link_asing(self):
        def daftar(panggilan):
            if "cursor" in json.loads(panggilan.badan):
                return 429, {"error": {"code": "rate_limit_exceeded"}}
            asing = {**butir_tiktok(), "share_url": None}
            return {"data": {"videos": [asing], "cursor": 5, "has_more": True}, "error": TT_OK}

        self.tiruan.pasang(TT, TT_DAFTAR, daftar)
        self.assertIn("Batas pemakaian", self.ambil(self.bos, "tiktok")["galat"])

    def test_angka_tidak_menimpa_isian_manual(self):
        nomor = self.tayang("tt", f"https://www.tiktok.com/@akuntt/video/{VIDEO_TT}", tgl="2020-01-01")
        self.catat(nomor, "tt", {"view": 10, "simpan": 8})
        pasang_tiktok(self.tiruan, [{**butir_tiktok(), "like_count": "x", "comment_count": None}])
        self.ambil(self.bos, "tiktok")
        self.assertEqual({"view": 1200, "simpan": 8, "bagi": 7}, self.angka(nomor, "tt"))
        self.assertEqual(1, len(self.konten_tt()))

    def test_diulang_tidak_menggandakan_dan_arsip_tidak_kembali(self):
        self.ambil(self.bos, "tiktok")
        self.ambil(self.bos, "tiktok")
        self.ok(self.bos, "DELETE", f"/api/konten/{self.konten_tt()[0]['id']}")
        self.ambil(self.bos, "tiktok")
        self.assertEqual([1], [k["arsip"] for k in self.konten_tt()])

    def test_link_di_draf_atau_arsip_tidak_dibuatkan_salinan(self):
        link = f"https://www.tiktok.com/@akuntt/video/{VIDEO_TT}"
        nomor = self.tayang("tt", link, status="Draf")
        self.ambil(self.bos, "tiktok")
        self.ok(self.bos, "DELETE", f"/api/konten/{nomor}")
        self.ambil(self.bos, "tiktok")
        self.assertEqual([(nomor, 1, "Draf")], [(k["id"], k["arsip"], k["status"]) for k in self.konten_tt()])

    def test_angka_api_terkunci_simpan_tetap_bisa_diisi(self):
        self.ambil(self.bos, "tiktok")
        nomor = self.konten_tt()[0]["id"]
        isi = {"jenis": "konten", "ref": nomor, "platform": "tt", "nilai": {"view": 9}}
        self.gagal(409, self.bos, "PUT", "/api/insight", isi)
        self.catat(nomor, "tt", {"simpan": 4})
        self.ambil(self.bos, "tiktok")
        self.assertEqual({"view": 1200, "like": 50, "komen": 6, "bagi": 7, "simpan": 4}, self.angka(nomor, "tt"))

    def test_salinan_diarsipkan_setelah_ditautkan_manual(self):
        self.ambil(self.bos, "tiktok")
        manual = self.tayang("tt", f"https://www.tiktok.com/@akuntt/video/{VIDEO_TT}")
        self.ambil(self.bos, "tiktok")
        self.assertEqual([manual], [k["id"] for k in self.konten_tt() if not k["arsip"]])

    def test_token_tidak_ada_di_url_maupun_balasan(self):
        self.tiruan.pasang(TT, TT_AKUN, (401, {"error": {
            "code": "access_token_invalid", "message": f"token {TOKEN_TT['akses']} salah"}}))
        with contextlib.redirect_stderr(io.StringIO()) as log:
            isi = self.bos.minta("POST", "/api/sambungan/tiktok/ambil").isi.decode()
        for panggilan in self.tiruan.ke(TT):
            self.assertNotIn("act.", panggilan.jalur + str(panggilan.query))
        for rahasia in (*TOKEN_TT.values(), ENV["KONTEN_TT_RAHASIA"], ENV["KONTEN_TT_KUNCI"]):
            self.assertNotIn(rahasia, isi + log.getvalue())


class TesIzinCli(KasusCli):
    KODE = "kodeUJI-palsu!0001*va"

    def setUp(self):
        super().setUp()
        self.env = {**self.env, "KONTEN_TT_KUNCI": ENV["KONTEN_TT_KUNCI"],
                    "KONTEN_TT_RAHASIA": ENV["KONTEN_TT_RAHASIA"]}
        self.tiruan = Tiruan()
        pasang_tiktok(self.tiruan)
        self.tiruan.pasang(TT, TT_TOKEN, BARU)

    def alamat_balik(self, penanda: str) -> str:
        return f"https://konten.jagomat.id/?code={self.KODE.replace('!', '%21')}&scopes=x&state={penanda}"

    def izin(self, balasan=None) -> tuple[int, str]:
        """balasan(penanda) -> alamat yang "ditempel" Pemilik."""
        keluar, galat = io.StringIO(), io.StringIO()

        def tanya(prompt=""):
            alamat = next(b for b in keluar.getvalue().splitlines() if b.startswith("https://www.tiktok.com/"))
            return (balasan or self.alamat_balik)(parse_qs(urlsplit(alamat).query)["state"][0])

        with mock.patch("getpass.getpass", tanya), contextlib.redirect_stdout(keluar), \
                contextlib.redirect_stderr(galat):
            kode = kelola.main(["tiktok"], self.env, jaringan=self.tiruan)
        return kode, keluar.getvalue() + galat.getvalue()

    def token_ada(self) -> bool:
        return (self.dasar / "data" / token_tiktok.NAMA).exists()

    def test_sukses(self):
        kode, teks = self.izin()
        self.assertEqual(0, kode, teks)
        self.assertIn("Tersambung sebagai Akun TikTok Uji", teks)
        alamat = next(b for b in teks.splitlines() if b.startswith("https://www.tiktok.com/v2/auth/authorize/?"))
        query = parse_qs(urlsplit(alamat).query)
        harapan = {"client_key": ENV["KONTEN_TT_KUNCI"], "scope": "user.info.basic,user.info.stats,video.list",
                   "response_type": "code", "redirect_uri": "https://konten.jagomat.id/"}
        self.assertEqual(harapan, {k: query[k][0] for k in harapan})
        tukar = parse_qs(self.tiruan.panggilan[0].badan.decode())
        self.assertEqual(([self.KODE], ["authorization_code"], ["https://konten.jagomat.id/"]),
                         (tukar["code"], tukar["grant_type"], tukar["redirect_uri"]))
        jalur = self.dasar / "data" / token_tiktok.NAMA
        self.assertEqual(0o600, jalur.stat().st_mode & 0o777)
        self.assertEqual(BARU["refresh_token"], json.loads(jalur.read_text())["segar"])
        for rahasia in (ENV["KONTEN_TT_RAHASIA"], self.KODE, BARU["access_token"], BARU["refresh_token"]):
            self.assertNotIn(rahasia, teks)
        self.assertNotIn(ENV["KONTEN_TT_KUNCI"], teks.replace(alamat, ""))

    def test_alamat_balik_ditolak_tanpa_memanggil(self):
        for balasan, pesan in (
            (lambda s: self.alamat_balik("penanda-lain"), "bukan dari percobaan ini"),
            (lambda s: self.alamat_balik("penanda-é"), "bukan dari percobaan ini"),
            (lambda s: f"https://konten.jagomat.id/?error=access_denied&state={s}", "access_denied"),
            (lambda s: f"https://konten.jagomat.id/?state={s}", "Tidak ada kode"),
            (lambda s: "http://[", "tidak terbaca"),
        ):
            kode, teks = self.izin(balasan)
            self.assertEqual(1, kode, teks)
            self.assertIn(pesan, teks)
            self.assertNotIn(self.KODE, teks)
        self.assertEqual([], self.tiruan.panggilan)
        self.assertFalse(self.token_ada())

    def test_izin_kurang_tidak_disimpan(self):
        self.tiruan.pasang(TT, TT_TOKEN, {**BARU, "scope": "user.info.basic,video.list"})
        kode, teks = self.izin()
        self.assertEqual(1, kode)
        self.assertIn("user.info.stats", teks)
        self.assertNotIn(BARU["access_token"], teks)
        self.assertFalse(self.token_ada())

    def test_kode_ditolak_dan_jawaban_tanpa_token(self):
        for jawaban in ({"error": "invalid_grant", "error_description": self.KODE},
                        {"scope": BARU["scope"]}):
            self.tiruan.pasang(TT, TT_TOKEN, jawaban)
            kode, teks = self.izin()
            self.assertEqual(1, kode, teks)
            self.assertNotIn(self.KODE, teks)
            self.assertFalse(self.token_ada())

    def test_nama_gagal_diambil_izin_tetap_tersimpan(self):
        self.tiruan.pasang(TT, TT_AKUN, (503, b""))
        kode, teks = self.izin()
        self.assertEqual(0, kode, teks)
        self.assertIn("Izin tersimpan", teks)
        self.assertTrue(self.token_ada())

    def test_kunci_kosong_atau_tidak_lengkap(self):
        dasar = {k: v for k, v in self.env.items() if not k.startswith("KONTEN_TT_")}
        for tambahan, pesan in (({}, "belum terpasang"), ({"KONTEN_TT_KUNCI": "x"}, "belum lengkap")):
            self.env = {**dasar, **tambahan}
            kode, teks = self.jalankan("tiktok")
            self.assertEqual(1, kode)
            self.assertIn(pesan, teks)


if __name__ == "__main__":
    unittest.main()
