"""Video yang sama di beberapa platform menjadi satu konten: dicocokkan dari caption-nya."""

import unittest
from datetime import timedelta

from test_tarik import KasusTarik
from tiruan import ENV
from tiruan_layanan import (META, VIDEO, butir_tiktok, butir_video, metrik, pasang_instagram_terpadu, pasang_kanal,
                            pasang_tiktok)
from konten import cocok_caption, db, waktu

AKUN = "17800000000001"
CAPTION = "Contoh caption uji: berapa hasil tiga ditambah empat?\n\n#contoh #uji"
POTONGAN = " ".join(CAPTION.split())[:50] + "..."
KODE_A, KODE_B = "kodeReelA", "kodeReelB"
TT_A, TT_B = "7400000000000000011", "7400000000000000012"
LINK_TT = f"https://www.tiktok.com/@akuntt/video/{TT_A}"


class TesKemiripan(unittest.TestCase):
    def test_tagar_spasi_dan_huruf_besar_diabaikan(self):
        asal = "Contoh  Caption\nUji hari ini, silakan dibaca #fyp #uji"
        rapi = "contoh caption uji hari ini, silakan dibaca"
        for lain in (rapi, f"#awal {rapi.upper()}\n#beda"):
            self.assertEqual(len(rapi), cocok_caption.kemiripan(asal, lain), lain)
            self.assertEqual(cocok_caption.kemiripan(asal, lain), cocok_caption.kemiripan(lain, asal))

    def test_ujung_boleh_berbeda(self):
        self.assertEqual(30, cocok_caption.kemiripan("a" * 30 + " ikuti akun ini", "a" * 30 + "! simpan dulu"))

    def test_pendek_atau_beda_tidak_cocok(self):
        for a, b in (("x", "x"), ("belum ada", "belum ada"), ("", CAPTION), ("", ""), (None, None),
                     (" \n ", CAPTION), ("a" * 24, "a" * 24), ("#tagar " * 9, "#tagar " * 9),
                     ("Contoh caption hari Senin", "Contoh caption hari Selasa")):
            self.assertEqual(0, cocok_caption.kemiripan(a, b), (a, b))
        self.assertEqual(25, cocok_caption.kemiripan("a" * 25, "a" * 25))


class KasusCocok(KasusTarik):
    env = {**ENV, "KONTEN_IG_TOKEN": "EAAtokenTerpadu-UJI-palsu-0000"}

    def setUp(self):
        super().setUp()
        self.izinkan_tiktok()

    def ig(self, *daftar: tuple) -> None:
        """(nomor media, shortcode, caption) yang terbit hari ini; lalu ditarik."""
        pasang_instagram_terpadu(self.tiruan)
        cap = waktu.sekarang().strftime("%Y-%m-%dT%H:%M:%S%z")
        media = [{"id": n, "shortcode": kode, "timestamp": cap, "media_product_type": "REELS", "caption": teks}
                 for n, kode, teks in daftar]
        self.tiruan.pasang(META, f"/v27.0/{AKUN}/media", {"data": media})
        for n, _, _ in daftar:
            self.tiruan.pasang(META, f"/v27.0/{n}/insights", metrik(reach=50, views=int(n)))
        self.assertEqual("", self.ambil(self.bos, "instagram")["galat"])

    def tt(self, *daftar: tuple) -> None:
        """(id video, caption) atau (id video, caption, hari yang lalu); lalu ditarik."""
        pasang_tiktok(self.tiruan, [butir_tiktok(n, *(sisa[1:] or (0,)), caption=sisa[0]) for n, *sisa in daftar])
        self.assertEqual("", self.ambil(self.bos, "tiktok")["galat"])

    def semua(self) -> list[dict]:
        """Tiap konten beserta {platform: link} miliknya."""
        with db.sambungan(self.konfig.jalur_db) as con:
            konten = [dict(b) for b in con.execute("SELECT * FROM konten ORDER BY id")]
            baris = con.execute("SELECT konten_id, platform, link FROM tayang").fetchall()
        return [{**k, "link": {b["platform"]: b["link"] for b in baris if b["konten_id"] == k["id"] and b["link"]}}
                for k in konten]

    def manual(self, tautan: dict, caption: str = CAPTION, tgl: str | None = None, **isi) -> int:
        """Konten buatan tim; tautan = {platform: link}, semuanya Sudah tayang."""
        konten = self.konten_baru(self.bos, caption=caption, tgl=tgl or waktu.hari_ini(), **isi)
        for platform, link in tautan.items():
            self.tautkan(konten["id"], platform, link)
        return konten["id"]

    def tautkan(self, konten_id: int, platform: str, link: str, status="Sudah tayang") -> None:
        self.ok(self.bos, "PUT", f"/api/konten/{konten_id}/tayang/{platform}", {"status": status, "link": link})

    def ig_link(self, kode: str = KODE_A) -> str:
        return f"https://www.instagram.com/reel/{kode}/"


class TesCocok(KasusCocok):
    def test_instagram_dulu_lalu_tiktok(self):
        self.ig(("71", KODE_A, CAPTION))
        self.tt((TT_A, POTONGAN))
        [konten] = self.semua()
        self.assertEqual({"ig": self.ig_link(), "tt": LINK_TT}, konten["link"])
        self.assertEqual((CAPTION, "Diambil otomatis dari Instagram."), (konten["caption"], konten["catatan"]))
        angka = [self.angka(konten["id"], platform)["view"] for platform in ("ig", "tt")]
        self.assertEqual([71, 1200], angka)

    def test_tiktok_dulu_lalu_instagram_caption_tidak_diubah(self):
        self.tt((TT_A, POTONGAN))
        self.ig(("71", KODE_A, CAPTION))
        [konten] = self.semua()
        self.assertEqual({"ig": self.ig_link(), "tt": LINK_TT}, konten["link"])
        self.assertEqual(POTONGAN, konten["caption"])
        self.assertEqual(71, self.angka(konten["id"], "ig")["view"])

    def test_diulang_tidak_menggandakan(self):
        self.ig(("71", KODE_A, CAPTION))
        for _ in range(2):
            self.tt((TT_A, POTONGAN))
            self.ig(("71", KODE_A, CAPTION))
        self.assertEqual(1, len(self.semua()))

    def test_konten_manual_dan_caption_khusus(self):
        nomor = self.manual({"ig": self.ig_link()}, caption="caption umum yang berbeda sama sekali")
        self.ok(self.bos, "PUT", f"/api/konten/{nomor}/tayang/tt", {"caption": CAPTION})
        self.tt((TT_A, POTONGAN))
        [konten] = self.semua()
        self.assertEqual({"ig": self.ig_link(), "tt": LINK_TT}, konten["link"])
        self.assertEqual("", konten["catatan"])

    def test_link_pendek_diganti_link_lengkap(self):
        nomor = self.manual({"ig": self.ig_link(), "tt": "https://vt.tiktok.com/ZSuji123/"})
        self.tt((TT_A, POTONGAN))
        [konten] = self.semua()
        self.assertEqual((nomor, LINK_TT), (konten["id"], konten["link"]["tt"]))
        self.assertEqual(1200, self.angka(nomor, "tt")["view"])

    def test_yang_tidak_boleh_dicocokkan_menjadi_konten_baru(self):
        lain = f"https://www.tiktok.com/@akuntt/video/{TT_B}"
        kemarin4 = (waktu.sekarang() - timedelta(days=4)).date().isoformat()
        self.manual({"ig": self.ig_link("kodeSatu1"), "tt": lain})  # sudah punya video TikTok lain
        self.manual({"ig": self.ig_link("kodeDua22")}, tgl=kemarin4)
        self.manual({})  # belum tayang di mana pun
        self.manual({"ig": self.ig_link("kodeSoal1")}, bentuk="soal")
        self.tt((TT_A, POTONGAN))
        baru = self.semua()[-1]
        self.assertEqual((5, {"tt": LINK_TT}), (len(self.semua()), baru["link"]))

    def arsipkan(self, konten_id: int) -> None:
        self.ok(self.bos, "DELETE", f"/api/konten/{konten_id}")

    def test_hanya_arsip_yang_cocok_ditautkan_dan_tetap_diarsipkan(self):
        arsip = self.manual({"ig": self.ig_link()})
        self.arsipkan(arsip)
        self.tt((TT_A, POTONGAN))
        self.tt((TT_A, POTONGAN))
        [konten] = self.semua()
        self.assertEqual((arsip, 1, LINK_TT), (konten["id"], konten["arsip"], konten["link"]["tt"]))

    def test_yang_aktif_didahulukan_dari_arsip(self):
        arsip = self.manual({"ig": self.ig_link("kodeSatu1")})
        self.arsipkan(arsip)
        aktif = self.manual({"ig": self.ig_link("kodeDua22")})
        self.tt((TT_A, POTONGAN))
        link = {k["id"]: k["link"].get("tt") for k in self.semua()}
        self.assertEqual({arsip: None, aktif: LINK_TT}, link)

    def test_dua_aktif_tetap_baru_walau_ada_arsip(self):
        arsip = self.manual({"ig": self.ig_link("kodeSatu1")})
        self.arsipkan(arsip)
        self.manual({"ig": self.ig_link("kodeDua22")})
        self.manual({"ig": self.ig_link("kodeTiga3")})
        self.tt((TT_A, POTONGAN))
        self.assertEqual((4, {"tt": LINK_TT}), (len(self.semua()), self.semua()[-1]["link"]))

    def test_arsip_terdekat_lalu_id_terkecil(self):
        kemarin = (waktu.sekarang() - timedelta(days=1)).date().isoformat()
        jauh = self.manual({"ig": self.ig_link("kodeSatu1")}, tgl=kemarin)
        dekat = self.manual({"ig": self.ig_link("kodeDua22")})
        sama = self.manual({"ig": self.ig_link("kodeTiga3")})
        for nomor in (jauh, dekat, sama):
            self.arsipkan(nomor)
        self.tt((TT_A, POTONGAN))
        link = {k["id"]: k["link"].get("tt") for k in self.semua()}
        self.assertEqual({jauh: None, dekat: LINK_TT, sama: None}, link)

    def test_caption_kosong_tidak_cocok_dengan_apa_pun(self):
        self.ig(("71", KODE_A, ""))
        self.tt((TT_A, ""))
        self.assertEqual([["ig"], ["tt"]], [list(k["link"]) for k in self.semua()])

    def test_batas_tiga_hari(self):
        nomor = self.manual({"ig": self.ig_link()}, tgl=(waktu.sekarang() - timedelta(days=3)).date().isoformat())
        self.tt((TT_A, POTONGAN))
        self.assertEqual([nomor], [k["id"] for k in self.semua()])

    def test_caption_pendek_tidak_dicocokkan(self):
        for caption in ("x", "belum ada"):
            self.manual({"ig": self.ig_link()}, caption=caption)
        self.tt((TT_A, "x"), (TT_B, "belum ada"))
        self.assertEqual(4, len(self.semua()))

    def test_ambigu_menjadi_konten_baru(self):
        self.manual({"ig": self.ig_link("kodeSatu1")})
        self.manual({"ig": self.ig_link("kodeDua22")})
        self.tt((TT_A, POTONGAN))
        self.assertEqual([{"tt": LINK_TT}], [k["link"] for k in self.semua()[2:]])

    def test_tagar_dan_ajakan_berbeda_tetap_satu_konten(self):
        self.ig(("71", KODE_A, "Contoh caption uji: berapa tiga tambah empat? Simpan dulu!\n\n#reels #uji"))
        self.tt((TT_A, "Contoh caption uji: berapa tiga tambah empat? Ikuti akun ini. #fyp #uji"))
        self.assertEqual([{"ig": self.ig_link(), "tt": LINK_TT}], [k["link"] for k in self.semua()])

    def test_yang_paling_mirip_dipilih(self):
        self.manual({"ig": self.ig_link("kodeSatu1")}, caption="Contoh seri caption yang sama, bagian pertama")
        tepat = self.manual({"ig": self.ig_link("kodeDua22")}, caption="Contoh seri caption yang sama, bagian kedua")
        self.tt((TT_A, "Contoh seri caption yang sama, bagian kedua #fyp"))
        self.assertEqual([tepat], [k["id"] for k in self.semua() if "tt" in k["link"]])
        self.assertEqual(2, len(self.semua()))

    def test_satu_konten_tidak_dipakai_dua_postingan(self):
        self.ig(("71", KODE_A, CAPTION))
        self.tt((TT_A, POTONGAN, 0.01), (TT_B, POTONGAN))
        pertama, kedua = self.semua()
        self.assertEqual(LINK_TT, pertama["link"]["tt"])
        self.assertEqual(["tt"], list(kedua["link"]))

    def test_video_youtube_tidak_dicocokkan(self):
        judul = "Judul video soal yang cukup panjang"
        self.manual({"ig": self.ig_link()}, caption=judul, bentuk="soal")
        pasang_kanal(self.tiruan, [butir_video(VIDEO, judul=judul)])
        self.ambil(self.bos, "youtube")
        self.assertEqual(2, len(self.semua()))


class TesArsipDipegangKontenAktif(KasusCocok):
    """Salinan Instagram diarsipkan karena tim menautkannya di konten sendiri (tanpa caption), lalu
    video TikTok yang sama datang."""

    def setUp(self):
        super().setUp()
        self.ig(("71", KODE_A, CAPTION))
        [self.salinan] = [k["id"] for k in self.semua()]

    def pegang(self, **tautan) -> int:
        """Konten tim dengan link Instagram yang sama walau teksnya beda; lalu salinannya diarsipkan."""
        link = {"ig": f"https://instagram.com/p/{KODE_A}?igsh=x", **tautan}
        nomor = self.manual(link, caption="")
        self.ig(("71", KODE_A, CAPTION))
        return nomor

    def ulang(self) -> None:
        for _ in range(2):
            self.tt((TT_A, POTONGAN))
            self.ig(("71", KODE_A, CAPTION))

    def link_tt(self) -> dict:
        return {k["id"]: (k["arsip"], k["link"].get("tt")) for k in self.semua()}

    def test_menempel_di_konten_tim_dan_angkanya_tercatat(self):
        tim = self.pegang()
        self.ulang()
        self.assertEqual({self.salinan: (1, None), tim: (0, LINK_TT)}, self.link_tt())
        self.assertEqual((71, 1200), (self.angka(tim, "ig")["view"], self.angka(tim, "tt")["view"]))

    def test_link_pendek_di_konten_tim_diganti(self):
        tim = self.pegang(tt="https://vt.tiktok.com/ZSuji123/")
        self.ulang()
        self.assertEqual({self.salinan: (1, None), tim: (0, LINK_TT)}, self.link_tt())

    def test_pemegang_sudah_punya_video_lain_menjadi_konten_baru(self):
        lain = f"https://www.tiktok.com/@akuntt/video/{TT_B}"
        tim = self.pegang(tt=lain)
        self.ulang()
        link = self.link_tt()
        baru = max(link)
        self.assertEqual({self.salinan: (1, None), tim: (0, lain), baru: (0, LINK_TT)}, link)

    def test_dua_pemegang_menjadi_konten_baru(self):
        satu, dua = self.pegang(), self.pegang()
        self.ulang()
        link = self.link_tt()
        baru = max(link)
        self.assertEqual({self.salinan: (1, None), satu: (0, None), dua: (0, None), baru: (0, LINK_TT)}, link)

    def test_pemegang_draf_tidak_dihitung(self):
        draf = self.manual({}, caption="")
        self.tautkan(draf, "ig", self.ig_link(), status="Draf")
        self.ok(self.bos, "DELETE", f"/api/konten/{self.salinan}")
        self.ulang()
        self.assertEqual({self.salinan: (1, LINK_TT), draf: (0, None)}, self.link_tt())


class TesArsipSalinan(KasusCocok):
    """Salinan otomatis yang memuat dua platform, lalu tim menautkannya di konten sendiri."""

    def setUp(self):
        super().setUp()
        self.ig(("71", KODE_A, CAPTION))
        self.tt((TT_A, POTONGAN))
        [self.salinan] = [k["id"] for k in self.semua()]

    def ulang(self) -> None:
        for _ in range(2):
            self.ig(("71", KODE_A, CAPTION))
            self.tt((TT_A, POTONGAN))

    def keadaan(self) -> dict:
        return {k["id"]: (k["arsip"], sorted(k["link"])) for k in self.semua()}

    def baris(self, tabel: str, platform: str) -> int:
        with db.sambungan(self.konfig.jalur_db) as con:
            sql = f"SELECT count(*) FROM {tabel} WHERE konten_id = ? AND platform = ?"
            return con.execute(sql, (self.salinan, platform)).fetchone()[0]

    def test_hanya_satu_ditautkan_yang_lain_tetap_di_salinan(self):
        manual = self.manual({"ig": self.ig_link()}, caption="")
        self.ulang()
        self.assertEqual({self.salinan: (0, ["tt"]), manual: (0, ["ig"])}, self.keadaan())
        self.assertEqual((0, 0), (self.baris("tayang", "ig"), self.baris("insight", "ig")))
        self.assertEqual((71, 1200), (self.angka(manual, "ig")["view"], self.angka(self.salinan, "tt")["view"]))

    def test_keduanya_ditautkan_salinan_diarsipkan(self):
        manual = self.manual({"ig": self.ig_link(), "tt": LINK_TT}, caption="")
        self.ulang()
        self.assertEqual({self.salinan: (1, ["ig", "tt"]), manual: (0, ["ig", "tt"])}, self.keadaan())

    def test_ditautkan_bertahap_akhirnya_diarsipkan(self):
        manual = self.manual({"ig": self.ig_link()}, caption="")
        self.ulang()
        self.tautkan(manual, "tt", LINK_TT)
        self.ulang()
        self.assertEqual({self.salinan: (1, ["tt"]), manual: (0, ["ig", "tt"])}, self.keadaan())

    def test_platform_yang_datang_belakangan_dilepas_dari_salinan(self):
        manual = self.manual({"tt": LINK_TT}, caption="")
        self.ulang()
        self.assertEqual({self.salinan: (0, ["ig"]), manual: (0, ["tt"])}, self.keadaan())
        self.assertEqual(0, self.baris("insight", "tt"))

    def test_draf_belum_menerima_angka_jadi_salinan_tetap(self):
        manual = self.manual({}, caption="")
        self.tautkan(manual, "ig", self.ig_link(), status="Draf")
        self.ulang()
        self.assertEqual({self.salinan: (0, ["ig", "tt"]), manual: (0, ["ig"])}, self.keadaan())


if __name__ == "__main__":
    unittest.main()
