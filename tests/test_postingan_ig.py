"""Postingan Instagram masuk sendiri sebagai konten, tanpa menggandakan yang sudah dicatat."""

import unittest
from datetime import timedelta

from test_tarik import KasusTarik
from tiruan import ENV
from tiruan_layanan import KODE_IG, META, metrik, pasang_instagram_terpadu
from konten import db, waktu
from konten.postingan_instagram import PENANDA, postingan

AKUN = "17800000000001"


def cap(hari: float) -> str:
    return (waktu.sekarang() - timedelta(days=hari)).strftime("%Y-%m-%dT%H:%M:%S%z")


def butir(nomor: str, kode: str, hari: float = 3, produk="REELS", caption="Judul uji\n\nIsi #uji") -> dict:
    return {"id": nomor, "shortcode": kode, "timestamp": cap(hari), "media_product_type": produk,
            "media_type": "VIDEO" if produk == "REELS" else "CAROUSEL_ALBUM", "caption": caption}


class TesPostinganIg(KasusTarik):
    env = {**ENV, "KONTEN_IG_TOKEN": "EAAtokenTerpadu-UJI-palsu-0000"}

    def media(self, *daftar: dict) -> None:
        pasang_instagram_terpadu(self.tiruan)
        self.tiruan.pasang(META, f"/v27.0/{AKUN}/media", {"data": list(daftar)})
        for b in daftar:
            self.tiruan.pasang(META, f"/v27.0/{b['id']}/insights", metrik(reach=50, views=int(b["id"])))

    def baris(self) -> list[dict]:
        sql = """SELECT k.*, t.status, t.link FROM konten k JOIN tayang t ON t.konten_id = k.id
                 WHERE t.platform = 'ig' ORDER BY k.id"""
        with db.sambungan(self.konfig.jalur_db) as con:
            return [dict(b) for b in con.execute(sql)]

    def aktif(self) -> list[dict]:
        return [b for b in self.baris() if not b["arsip"]]

    def test_reels_dan_feed_masuk_dengan_angkanya(self):
        self.media(butir("72", "kodeReel1", 2), butir("71", "kodeFeed1", 5, "FEED", ""))
        hasil = self.ambil(self.bos, "instagram")
        self.assertEqual(("tersambung", ""), (hasil["status"], hasil["galat"]))
        feed, reels = self.baris()
        self.assertEqual(("feed", "Postingan Instagram", "", "https://www.instagram.com/p/kodeFeed1/"),
                         (feed["bentuk"], feed["judul"], feed["caption"], feed["link"]))
        self.assertEqual(("reels", "Judul uji", "Judul uji\n\nIsi #uji", "https://www.instagram.com/reel/kodeReel1/"),
                         (reels["bentuk"], reels["judul"], reels["caption"], reels["link"]))
        self.assertEqual(("Sudah tayang", "", PENANDA), (reels["status"], reels["tags"], reels["catatan"]))
        self.assertEqual((waktu.sekarang() - timedelta(days=2)).date().isoformat(), reels["tgl"])
        self.assertEqual([71, 72], [self.angka(b["id"], "ig")["view"] for b in (feed, reels)])

    def test_diulang_tidak_menggandakan_dan_arsip_tidak_kembali(self):
        self.media(butir("71", "kodeSatu1"), butir("72", "kodeDua22"))
        self.ambil(self.bos, "instagram")
        self.ok(self.bos, "DELETE", f"/api/konten/{self.baris()[0]['id']}")
        self.ambil(self.bos, "instagram")
        self.assertEqual((2, 1), (len(self.baris()), len(self.aktif())))

    def test_salinan_diarsipkan_setelah_ditautkan_manual(self):
        self.media(butir("71", KODE_IG))
        self.ambil(self.bos, "instagram")
        manual = self.tayang("ig", f"https://www.instagram.com/p/{KODE_IG}/?igsh=x")
        self.ambil(self.bos, "instagram")
        self.assertEqual([manual], [b["id"] for b in self.aktif()])
        self.assertEqual(71, self.angka(manual, "ig")["view"])

    def test_link_di_draf_tidak_diimpor_ulang(self):
        self.media(butir("71", KODE_IG))
        self.tayang("ig", f"https://www.instagram.com/reel/{KODE_IG}/", status="Draf")
        self.ambil(self.bos, "instagram")
        self.assertEqual(1, len(self.baris()))

    def test_lebih_dari_90_hari_dan_rusak_dilewati(self):
        self.media(butir("71", "kodeLama1", 95), butir("72", "../x"), {**butir("73", "kodeWaktu"), "timestamp": "x"},
                   butir("74", "kodeBesok", -1))
        self.ambil(self.bos, "instagram")
        self.assertEqual([], self.baris())

    def test_waktu_wib_dan_jenis_tanpa_media_product_type(self):
        isi = {"shortcode": "kodeWib11", "timestamp": "2026-01-05T18:07:00+0000", "media_type": "VIDEO",
               "caption": "Baris\x00 satu\nBaris dua"}
        hasil = postingan(isi)
        self.assertEqual(("2026-01-06 01.07", "reels", "Baris satu", "Baris satu\nBaris dua"),
                         (hasil.terbit.strftime("%Y-%m-%d %H.%M"), hasil.bentuk, hasil.judul, hasil.caption))
        self.assertEqual("feed", postingan({**isi, "media_type": "IMAGE"}).bentuk)


if __name__ == "__main__":
    unittest.main()
