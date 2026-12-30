"""R2 sebagai salinan: menyalin, menghapus yang memang dilepas, mencadangkan, dan memulihkan."""

import sqlite3
import unittest

from bantu import JPG, MP4, PNG
from tiruan import ENV, KasusSambungan
from konten import db, waktu
from konten.jaringan import Jawaban


class KasusR2(KasusSambungan):
    def setUp(self):
        super().setUp()
        self.bos = self.pemilik()

    def unggah(self, konten_id: int, isi: bytes = PNG) -> dict:
        jalur = f"/api/berkas?jenis=konten&ref={konten_id}&nama=a.png"
        jawab = self.bos.minta("POST", jalur, badan=isi)
        self.assertEqual(200, jawab.status, jawab.isi)
        konten = next(k for k in jawab.json["konten"] if k["id"] == konten_id)
        return konten["berkas"][-1]

    def salinan(self) -> dict:
        return {n: isi for n, isi in self.tiruan.r2.objek.items() if n.startswith("berkas/")}

    def diunggah(self) -> list:
        return [p.jalur for p in self.tiruan.panggilan if p.metode == "PUT" and "/berkas/" in p.jalur]


class TesSalin(KasusR2):
    def test_menyalin_sekali_dan_menghitung(self):
        konten = self.konten_baru(self.bos)
        self.unggah(konten["id"], PNG)
        self.unggah(konten["id"], MP4)
        hasil = self.ambil(self.bos, "r2")
        self.assertEqual(("tersambung", "jagomat-konten", ""),
                         (hasil["status"], hasil["identitas"], hasil["galat"]))
        self.assertEqual({"tersalin": 2, "total": 2, "cadangan": waktu.hari_ini()}, hasil["salinan"])
        self.assertEqual(sorted([PNG, MP4]), sorted(self.salinan().values()))
        self.assertFalse([n for n in self.tiruan.r2.objek if n.startswith("uji/")])
        self.ambil(self.bos, "r2")
        self.assertEqual(2, len(self.diunggah()))

    def test_hanya_menghapus_yang_dilepas_dan_tidak_dirujuk(self):
        konten = self.konten_baru(self.bos)
        butir = self.unggah(konten["id"])
        self.ok(self.bos, "PUT", f"/api/konten/{konten['id']}/tayang/ig", {"status": "Sudah tayang"})
        baru = self.ok(self.bos, "POST", f"/api/konten/{konten['id']}/ulang", {"tgl": None})
        salinan_id = max(baru["konten"], key=lambda k: k["id"])["berkas"][0]["id"]
        self.tiruan.r2.objek = {"berkas/" + "f" * 32: b"milik pihak lain", "catatan.txt": b"x"}
        self.ambil(self.bos, "r2")
        self.ok(self.bos, "DELETE", f"/api/berkas/{butir['id']}")
        self.ambil(self.bos, "r2")
        self.assertEqual(2, len(self.salinan()))  # masih dipakai salinannya
        self.ok(self.bos, "DELETE", f"/api/berkas/{salinan_id}")
        self.ambil(self.bos, "r2")
        self.assertEqual({"berkas/" + "f" * 32}, set(self.salinan()))
        self.assertIn("catatan.txt", self.tiruan.r2.objek)

    def test_antrean_hapus_tetap_menghormati_rujukan(self):
        konten = self.konten_baru(self.bos)
        self.unggah(konten["id"])
        self.ambil(self.bos, "r2")
        with db.sambungan(self.konfig.jalur_db) as con:
            con.execute("INSERT INTO r2_hapus (kunci) SELECT kunci FROM berkas")
        self.ambil(self.bos, "r2")
        self.assertEqual([], [p.jalur for p in self.tiruan.panggilan
                              if p.metode == "DELETE" and "/berkas/" in p.jalur])
        self.assertEqual([PNG], list(self.salinan().values()))

    def test_cadangan_harian_simpan_30(self):
        lama = {f"db/konten-2020-01-{h:02d}.db": b"lama" for h in range(1, 32)}
        self.tiruan.r2.objek = {**lama, "db/catatan.txt": b"bukan cadangan"}
        self.konten_baru(self.bos, judul="Masuk cadangan")
        self.ambil(self.bos, "r2")
        cadangan = sorted(n for n in self.tiruan.r2.objek if n.startswith("db/konten-"))
        self.assertEqual(30, len(cadangan))
        self.assertEqual(f"db/konten-{waktu.hari_ini()}.db", cadangan[-1])
        self.assertNotIn("db/konten-2020-01-02.db", cadangan)
        self.assertIn("db/catatan.txt", self.tiruan.r2.objek)
        tujuan = self.dasar / "pulih.db"
        tujuan.write_bytes(self.tiruan.r2.objek[cadangan[-1]])
        con = sqlite3.connect(tujuan)
        self.addCleanup(con.close)
        self.assertEqual([("Masuk cadangan",)], con.execute("SELECT judul FROM konten").fetchall())
        jumlah = len(self.tiruan.panggilan)
        self.ambil(self.bos, "r2")
        self.assertEqual([], [p for p in self.tiruan.panggilan[jumlah:]
                              if p.metode == "PUT" and "/db/" in p.jalur])
        self.assertEqual([], [p.name for p in self.konfig.data.iterdir() if p.name.startswith(".")])

    def test_token_instagram_tidak_disalin(self):
        self.tiruan.pasang("graph.instagram.com", "/v27.0/me", (500, {}))
        self.ambil(self.bos, "instagram")
        self.assertTrue((self.konfig.data / "token-instagram.json").exists())
        self.ambil(self.bos, "r2")
        for nama, isi in self.tiruan.r2.objek.items():
            self.assertNotIn("token", nama)
            self.assertNotIn(ENV["KONTEN_IG_TOKEN"].encode(), isi)


class TesGangguan(KasusR2):
    def test_r2_mati_tidak_mengganggu_unggah_dan_disk_tidak_dihapus(self):
        self.tiruan.r2.mati = True
        konten = self.konten_baru(self.bos)
        butir = self.unggah(konten["id"])
        hasil = self.ambil(self.bos, "r2")
        self.assertEqual("menunggu", hasil["status"])
        self.assertIn("tidak bisa dihubungi", hasil["galat"])
        self.assertEqual(PNG, self.bos.minta("GET", butir["url"]).isi)
        self.assertEqual(1, len(self.berkas_disk()))
        self.tiruan.r2.mati = False
        self.tiruan.r2.objek = {}
        self.ambil(self.bos, "r2")
        self.assertEqual(1, len(self.berkas_disk()))

    def test_satu_berkas_gagal_tidak_menghentikan_yang_lain(self):
        konten = self.konten_baru(self.bos)
        for isi in (PNG, JPG):
            self.unggah(konten["id"], isi)
        asli = self.tiruan.r2.minta
        sisa_gagal = iter((True,))

        def sekali_gagal(panggilan, badan, ke):
            if panggilan.metode == "PUT" and "/berkas/" in panggilan.jalur and next(sisa_gagal, False):
                return Jawaban(500, b"")
            return asli(panggilan, badan, ke)

        self.tiruan.r2.minta = sekali_gagal
        hasil = self.ambil(self.bos, "r2")
        self.assertEqual((1, 2), (hasil["salinan"]["tersalin"], hasil["salinan"]["total"]))
        self.assertIn("tidak bisa dihubungi", hasil["galat"])

    def test_berkas_hilang_di_disk_dibaca_dari_r2(self):
        konten = self.konten_baru(self.bos)
        butir = self.unggah(konten["id"], MP4)
        self.ambil(self.bos, "r2")
        (self.konfig.dir_berkas / self.berkas_disk()[0]).unlink()
        jawab = self.bos.minta("GET", butir["url"], kepala={"Range": "bytes=0-9"})
        self.assertEqual((206, MP4[:10]), (jawab.status, jawab.isi))
        self.assertEqual(1, len(self.berkas_disk()))

    def test_berkas_hilang_dan_r2_tidak_bisa(self):
        konten = self.konten_baru(self.bos)
        butir = self.unggah(konten["id"], MP4)
        self.ambil(self.bos, "r2")
        (self.konfig.dir_berkas / self.berkas_disk()[0]).unlink()
        nama = next(iter(self.salinan()))
        self.tiruan.r2.objek = {**self.tiruan.r2.objek, nama: MP4[:5]}  # salinan terpotong
        self.gagal(404, self.bos, "GET", butir["url"])
        self.tiruan.r2.mati = True
        self.gagal(404, self.bos, "GET", butir["url"])
        self.assertEqual([], self.berkas_disk())

    def test_uji_gagal_tidak_menyalin_apa_pun(self):
        self.tiruan.r2.status = 403
        konten = self.konten_baru(self.bos)
        self.unggah(konten["id"])
        self.assertEqual("ditolak", self.ambil(self.bos, "r2")["status"])
        self.assertEqual([], self.diunggah())


if __name__ == "__main__":
    unittest.main()
