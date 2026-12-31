"""Video kanal YouTube masuk sendiri sebagai konten, tanpa menggandakan yang sudah dicatat."""

import unittest
from datetime import timedelta

from test_tarik import KasusTarik
from tiruan_layanan import UNGGAHAN, VIDEO, YT, butir_video, pasang_kanal
from konten import db, waktu
from konten.video_youtube import PENANDA

LAIN = "vidUJI00002"
DAFTAR = "/youtube/v3/playlistItems"


class TesVideoKanal(KasusTarik):
    def baris(self) -> list[dict]:
        sql = """SELECT k.*, t.status, t.link FROM konten k JOIN tayang t ON t.konten_id = k.id
                 WHERE t.platform = 'yt' ORDER BY k.id"""
        with db.sambungan(self.konfig.jalur_db) as con:
            return [dict(b) for b in con.execute(sql)]

    def aktif(self) -> list[dict]:
        return [b for b in self.baris() if not b["arsip"]]

    def test_masuk_dengan_tanggal_wib_dan_angkanya(self):
        pasang_kanal(self.tiruan, [butir_video(LAIN, "2026-01-05T18:07:00Z", "Baru")],
                     [butir_video(VIDEO, "2025-03-01T03:30:00Z", "Lama")])
        hasil = self.ambil(self.bos, "youtube")
        self.assertEqual(("tersambung", ""), (hasil["status"], hasil["galat"]))
        lama, baru = self.baris()
        self.assertEqual(("Lama", "2025-03-01", "10.30"), (lama["judul"], lama["tgl"], lama["jam"]))
        self.assertEqual(("Baru", "2026-01-06", "01.07"), (baru["judul"], baru["tgl"], baru["jam"]))
        self.assertEqual(("soal", "Sudah tayang", "", PENANDA),
                         (baru["bentuk"], baru["status"], baru["tags"], baru["catatan"]))
        self.assertEqual(f"https://www.youtube.com/watch?v={LAIN}", baru["link"])
        self.assertEqual([{"view": 900, "like": 40}] * 2, [self.angka(b["id"], "yt") for b in (lama, baru)])
        daftar = [p.query["playlistId"] for p in self.tiruan.ke(YT) if p.jalur == DAFTAR]
        self.assertEqual([UNGGAHAN] * 2, daftar)

    def test_diulang_tidak_menggandakan_dan_arsip_tidak_kembali(self):
        pasang_kanal(self.tiruan, [butir_video(VIDEO), butir_video(LAIN)])
        self.ambil(self.bos, "youtube")
        self.ambil(self.bos, "youtube")
        self.assertEqual(2, len(self.baris()))
        self.ok(self.bos, "DELETE", f"/api/konten/{self.baris()[0]['id']}")
        self.ambil(self.bos, "youtube")
        self.assertEqual((2, 1), (len(self.baris()), len(self.aktif())))

    def test_yang_sudah_ditautkan_tidak_diimpor(self):
        pasang_kanal(self.tiruan, [butir_video(VIDEO), butir_video(LAIN)])
        self.tayang("yt", f"https://youtu.be/{VIDEO}")
        self.tayang("yt", f"https://youtube.com/shorts/{LAIN}", status="Draf")
        self.ambil(self.bos, "youtube")
        self.assertEqual(2, len(self.baris()))

    def test_salinan_otomatis_diarsipkan_setelah_ditautkan_manual(self):
        pasang_kanal(self.tiruan, [butir_video(VIDEO)])
        self.ambil(self.bos, "youtube")
        draf = self.tayang("yt", f"https://youtu.be/{VIDEO}", status="Draf")
        self.ambil(self.bos, "youtube")
        self.assertEqual(2, len(self.aktif()))  # draf belum menerima angka, jadi salinannya tetap
        self.ok(self.bos, "PUT", f"/api/konten/{draf}/tayang/yt", {"status": "Sudah tayang"})
        self.ambil(self.bos, "youtube")
        self.assertEqual([draf], [b["id"] for b in self.aktif()])
        self.assertEqual(900, self.angka(draf, "yt")["view"])

    def test_salinan_yang_sudah_disunting_tidak_diarsipkan(self):
        pasang_kanal(self.tiruan, [butir_video(VIDEO)])
        self.ambil(self.bos, "youtube")
        nomor = self.baris()[0]["id"]
        self.ok(self.bos, "PATCH", f"/api/konten/{nomor}", {"catatan": f"{PENANDA} Catatan tim."})
        self.tayang("yt", f"https://youtu.be/{VIDEO}")
        self.ambil(self.bos, "youtube")
        self.assertEqual(2, len(self.aktif()))

    def test_hanya_video_publik_yang_sudah_terbit(self):
        besok = (waktu.sekarang() + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        pasang_kanal(self.tiruan, [
            butir_video("vidUJI00003", privasi="unlisted"), butir_video("vidUJI00004", siaran="upcoming"),
            butir_video("vidUJI00005", terbit="rusak"), butir_video("vidUJI00006", terbit=besok),
            butir_video("vidUJI00007", terbit=None), butir_video("../rusak")])
        self.assertEqual("", self.ambil(self.bos, "youtube")["galat"])
        self.assertEqual([], self.baris())

    def test_judul_kosong_diberi_nama(self):
        pasang_kanal(self.tiruan, [butir_video(VIDEO, judul="\u200b\n")])
        self.ambil(self.bos, "youtube")
        self.assertEqual("Video YouTube", self.baris()[0]["judul"])

    def test_daftar_gagal_tidak_menahan_angka_yang_ada(self):
        for jawaban, galat in (((404, {}), ""), ((500, b""), "tidak bisa dihubungi")):
            pasang_kanal(self.tiruan, [butir_video(VIDEO)])
            self.tiruan.pasang(YT, DAFTAR, jawaban)
            nomor = self.tayang("yt", f"https://youtu.be/{VIDEO}")
            hasil = self.ambil(self.bos, "youtube")
            self.assertIn(galat, hasil["galat"])
            self.assertEqual(galat == "", hasil["galat"] == "")
            self.assertEqual(900, self.angka(nomor, "yt")["view"])

    def test_halaman_berulang_berhenti(self):
        pasang_kanal(self.tiruan, [butir_video(VIDEO)])
        self.tiruan.pasang(YT, DAFTAR, {"items": [{"contentDetails": {"videoId": VIDEO}}],
                                        "nextPageToken": "sama"})
        self.ambil(self.bos, "youtube")
        self.assertEqual(2, len([p for p in self.tiruan.ke(YT) if p.jalur == DAFTAR]))
        self.assertEqual(1, len(self.baris()))


if __name__ == "__main__":
    unittest.main()
