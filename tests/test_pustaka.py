"""GET /api/pustaka: saringan, urutan, halaman, dan bentuk jawaban."""

import unittest
from urllib.parse import urlencode

from bantu import PNG, KasusServer


class KasusPustaka(KasusServer):
    def setUp(self):
        super().setUp()
        self.sari = self.tim()

    def buat(self, judul, tgl=None, platform=("ig",), **isi) -> int:
        return self.konten_baru(self.sari, judul=judul, tgl=tgl, platform=list(platform), **isi)["id"]

    def atur(self, nomor, platform="ig", **data):
        self.ok(self.sari, "PUT", f"/api/konten/{nomor}/tayang/{platform}", data)

    def terbit(self, nomor, view, platform="ig", alasan="", simpan=None):
        self.atur(nomor, platform, status="Sudah tayang", alasan=alasan)
        nilai = {"view": view, "simpan": view // 100 if simpan is None else simpan}
        if platform == "ig":
            nilai["reach"] = 1000
        self.ok(self.sari, "PUT", "/api/insight",
                {"jenis": "konten", "ref": nomor, "platform": platform, "nilai": nilai})

    def cari(self, **query) -> dict:
        return self.ok(self.sari, "GET", "/api/pustaka?" + urlencode(query))

    def judul(self, **query) -> list:
        return [b["judul"] for b in self.cari(**query)["butir"]]


class TesSaringan(KasusPustaka):
    def isi(self):
        a = self.buat("Alfa", "2026-01-05", ("ig", "tt"), kelompok="SASMO", caption="Pecahan")
        b = self.buat("Beta", "2026-01-20", bentuk="feed", tags="#Geometri")
        c = self.buat("Gama", "2026-02-01", bentuk="soal", platform=("yt",), kelompok="OSN")
        d = self.buat("Delta", None, ("ig", "tt"))
        e = self.buat("Epsilon", "2025-12-31")
        self.terbit(a, 3000, alasan="alasan ig")
        self.terbit(b, 1000, alasan="alasan beta")
        self.atur(c, "yt", status="Draf")
        self.atur(d, "tt", caption="Khusus TikTok Ünik")
        self.atur(e, status="Sudah tayang")
        self.ok(self.sari, "DELETE", f"/api/konten/{e}")
        return a, b, c, d, e

    def test_bentuk_jawaban(self):
        a, b, *_ = self.isi()
        hasil = self.cari()
        self.assertEqual({"jumlah", "tahun", "bulan", "butir"}, set(hasil))
        self.assertEqual((4, ["2026"], {"2026-01": 2, "2026-02": 1}), (hasil["jumlah"], hasil["tahun"], hasil["bulan"]))
        butir = next(x for x in hasil["butir"] if x["id"] == a)
        self.assertEqual({"id", "kode", "judul", "bentuk", "kelompok", "tgl", "status", "arsip", "label", "dari",
                          "platform", "alasan", "gambar"}, set(butir))
        self.assertEqual(("1 dari 2 tayang", False, "Winning", None, "alasan ig", None),
                         tuple(butir[k] for k in ("status", "arsip", "label", "dari", "alasan", "gambar")))
        self.assertEqual("Winning", butir["platform"]["ig"]["label"])
        self.assertIsNone(butir["platform"]["tt"])
        self.assertEqual("Sudah tayang", next(x for x in hasil["butir"] if x["id"] == b)["status"])

    def test_saringan_satu_per_satu_dan_gabungan(self):
        self.isi()
        for query, harapan in (
            ({"hasil": "winning"}, ["Alfa"]), ({"hasil": "tidak"}, ["Beta"]), ({"hasil": "belum"}, []),
            ({"status": "Draf"}, ["Delta", "Gama"]), ({"status": "Terjadwal"}, []),
            ({"status": "Sudah tayang"}, ["Beta", "Alfa"]), ({"status": "Diarsipkan"}, ["Epsilon"]),
            ({"bentuk": "feed"}, ["Beta"]), ({"platform": "tt"}, ["Delta", "Alfa"]),
            ({"kelompok": "OSN"}, ["Gama"]), ({"tahun": "2026"}, ["Gama", "Beta", "Alfa"]),
            ({"bulan": "2026-01"}, ["Beta", "Alfa"]), ({"tahun": "2025"}, []),
            ({"platform": "tt", "status": "Sudah tayang", "bulan": "2026-01", "cari": "pecah"}, ["Alfa"]),
            ({"platform": "tt", "bentuk": "feed"}, []), ({"cari": "", "hasil": ""}, ["Delta", "Gama", "Beta", "Alfa"]),
        ):
            with self.subTest(query=query):
                self.assertEqual(harapan, self.judul(**query))

    def test_cari(self):
        self.isi()
        for kata, harapan in (("ALFA", ["Alfa"]), ("r1", ["Alfa"]), ("pecahan", ["Alfa"]), ("geometri", ["Beta"]),
                              ("sasmo", ["Alfa"]), ("ÜNIK", ["Delta"]), ("tidak ada", []), ("%", [])):
            with self.subTest(kata=kata):
                self.assertEqual(harapan, self.judul(cari=kata))

    def test_arsip_punya_tahunnya_sendiri(self):
        self.isi()
        hasil = self.cari(status="Diarsipkan")
        self.assertEqual((["2025"], {"2025-12": 1}, True),
                         (hasil["tahun"], hasil["bulan"], hasil["butir"][0]["arsip"]))

    def test_hasil_dan_urutan_mengikuti_platform_yang_dipilih(self):
        x, y = (self.buat(judul, "2026-01-05", ("ig", "tt")) for judul in ("Xeno", "Yoga"))
        for nomor, platform, simpan in ((x, "ig", 30), (y, "ig", 10), (x, "tt", 10), (y, "tt", 30)):
            self.terbit(nomor, 1000, platform, simpan=simpan)
        for platform, menang, kalah in (("ig", "Xeno", "Yoga"), ("tt", "Yoga", "Xeno")):
            with self.subTest(platform=platform):
                self.assertEqual([menang], self.judul(platform=platform, hasil="winning"))
                self.assertEqual([kalah], self.judul(platform=platform, hasil="tidak"))
                self.assertEqual([menang, kalah], self.judul(platform=platform, urut="hasil"))
        self.assertEqual(["Yoga", "Xeno"], self.judul(hasil="winning"))

    def test_jumlah_per_bulan_tidak_ikut_tersaring_bulan(self):
        self.isi()
        hasil = self.cari(tahun="2026", bulan="2026-02")
        self.assertEqual((1, {"2026-01": 2, "2026-02": 1}), (hasil["jumlah"], hasil["bulan"]))

    def test_nilai_asing_400(self):
        for query in ("hasil=menang", "status=draf", "bentuk=story", "platform=fb", "tahun=27", "bulan=2026-13",
                      "bulan=2026", "urut=lama", "lewat=-1", "lewat=a", "batas=0", "batas=101", "x=1",
                      "cari=" + "a" * 201, "kelompok=" + "a" * 51, "lewat=" + "9" * 30):
            with self.subTest(query=query[:30]):
                self.gagal(400, self.sari, "GET", f"/api/pustaka?{query}")
        self.gagal(401, self.anonim, "GET", "/api/pustaka")
        self.ok(self.sari, "GET", "/api/pustaka?sejak=2027-01-01")
        self.ok(self.token(), "GET", "/api/pustaka")


class TesUrutDanHalaman(KasusPustaka):
    def test_urut_baru_tanpa_tanggal_paling_atas_lalu_id_terbaru(self):
        for judul, tgl in (("a", "2026-01-01"), ("n1", None), ("b", "2026-02-01"), ("c", "2026-01-01"), ("n2", None)):
            self.buat(judul, tgl)
        self.assertEqual(["n2", "n1", "b", "c", "a"], self.judul())
        self.assertEqual(self.judul(), self.judul(urut="baru"))

    def test_urut_hasil(self):
        nomor = {judul: self.buat(judul, "2026-01-01", ("ig", "tt")) for judul in ("kecil", "besar", "sedang")}
        self.buat("kosong1")
        self.buat("kosong2")
        for judul, view in (("kecil", 1000), ("besar", 6000), ("sedang", 2000)):
            self.terbit(nomor[judul], view, alasan=f"ig {judul}")
        self.terbit(nomor["kecil"], 9000, "tt", alasan="tt kecil", simpan=900)
        self.terbit(nomor["sedang"], 1000, "tt")
        self.assertEqual(["kecil", "besar", "sedang", "kosong2", "kosong1"], self.judul(urut="hasil"))
        self.assertEqual("tt kecil", self.cari(urut="hasil")["butir"][0]["alasan"])

    def test_halaman_tanpa_butir_ganda_atau_hilang(self):
        for i in range(27):
            self.buat(f"K{i}", None if i % 5 == 0 else f"2026-01-{i % 3 + 1:02d}")
        self.assertEqual((27, 24), (self.cari()["jumlah"], len(self.cari()["butir"])))
        terkumpul = [j for lewat in range(0, 30, 10) for j in self.judul(lewat=lewat, batas=10)]
        self.assertEqual(self.judul(batas=100), terkumpul)
        self.assertEqual(27, len(set(terkumpul)))
        self.assertEqual([], self.judul(lewat=27))
        self.assertEqual(27, self.cari(lewat=100, batas=1)["jumlah"])

    def test_gambar_dan_dari(self):
        nomor = self.buat("asli", "2026-01-01")
        self.assertEqual(200, self.sari.minta(
            "POST", f"/api/berkas?jenis=konten&ref={nomor}&platform=ig&nama=g.png", badan=PNG).status)
        self.atur(nomor, status="Sudah tayang")
        self.ok(self.sari, "POST", f"/api/konten/{nomor}/ulang", {"tgl": None})
        salinan, asli = self.cari()["butir"]
        self.assertEqual({"id": nomor, "kode": "R1", "tgl": "2026-01-01"}, salinan["dari"])
        self.assertEqual(("g.png", None), (asli["gambar"]["nama"], asli["gambar"]["mini"]))


if __name__ == "__main__":
    unittest.main()
