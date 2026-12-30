"""Batas unggah per jenis: 10 MB gambar dan 50 MB video (bawaan), server penentu akhir."""

import socket
import unittest

from bantu import JPG, MP4, PNG, KasusServer
from tiruan import KasusSambungan
from konten import berkas, db
from konten.galat import Galat
from konten.konfig import MB, BatasUnggah, dari_env

KECIL = BatasUnggah(gambar=4 * 1024, video=16 * 1024)
ANGKA_ARAB = chr(0x661) + chr(0x660)  # "10" dalam angka bukan ASCII


def isi(kepala: bytes, ukuran: int) -> bytes:
    return kepala + b"0" * (ukuran - len(kepala))


def unggah(klien, konten_id: int, badan: bytes, nama="a.png"):
    return klien.minta("POST", f"/api/berkas?jenis=konten&ref={konten_id}&nama={nama}", badan=badan)


def mentah(klien, panjang: int, badan: bytes, jalur="jenis=story&ref=2027-01-01") -> bytes:
    """Content-Length boleh tidak sama dengan yang benar-benar dikirim."""
    kepala = (f"POST /api/berkas?{jalur} HTTP/1.1\r\nHost: x\r\nCookie: {dict(klien.kepala)['Cookie']}\r\n"
              f"X-Konten: 1\r\nContent-Length: {panjang}\r\n\r\n")
    with socket.create_connection(("127.0.0.1", klien.port), timeout=10) as s:
        s.sendall(kepala.encode() + badan)
        s.shutdown(socket.SHUT_WR)
        return b"".join(iter(lambda: s.recv(4096), b""))


class TesKonfig(unittest.TestCase):
    def test_bawaan_dan_dari_env(self):
        self.assertEqual((10 * MB, 50 * MB), (BatasUnggah().gambar, BatasUnggah().video))
        self.assertEqual(BatasUnggah(), dari_env({"KONTEN_MAKS_GAMBAR_MB": ""}).batas_unggah)
        batas = dari_env({"KONTEN_MAKS_GAMBAR_MB": "1", "KONTEN_MAKS_VIDEO_MB": "500"}).batas_unggah
        self.assertEqual((MB, 500 * MB), (batas.gambar, batas.video))

    def test_nilai_salah_menolak_mulai(self):
        for nama in ("KONTEN_MAKS_GAMBAR_MB", "KONTEN_MAKS_VIDEO_MB"):
            for nilai in ("0", "501", "-1", "1.5", "10MB", " 10", ANGKA_ARAB):
                with self.subTest(nama=nama, nilai=nilai), self.assertRaisesRegex(Galat, nama):
                    dari_env({nama: nilai})


class TesBatasBawaan(KasusServer):
    pengaturan_konfig = {"batas_unggah": BatasUnggah()}

    def test_tepat_di_batas_dan_satu_byte_di_atasnya(self):
        sari = self.tim()
        nomor = self.konten_baru(sari)["id"]
        for kepala, batas, pesan in ((PNG, 10 * MB, "Gambar terlalu besar (paling besar 10 MB)."),
                                     (MP4, 50 * MB, "paling besar 50 MB")):
            self.assertEqual(200, unggah(sari, nomor, isi(kepala, batas)).status)
            sebelum = self.berkas_disk()
            jawab = mentah(sari, batas + 1, isi(kepala, 64), f"jenis=konten&ref={nomor}")
            self.assertTrue(jawab.startswith(b"HTTP/1.1 413"), jawab[:80])
            self.assertIn(pesan.encode(), jawab)
            self.assertEqual(sebelum, self.berkas_disk())

    def test_gambar_11_mb_ditolak_walau_mengaku_video(self):
        sari = self.tim()
        nomor = self.konten_baru(sari)["id"]
        for kepala in (PNG, JPG):
            jawab = unggah(sari, nomor, isi(kepala, 11 * MB), nama="video.mp4")
            self.assertEqual(413, jawab.status, jawab.isi)
        self.assertEqual([], self.berkas_disk())
        data = self.ok(sari, "GET", "/api/semua")
        self.assertEqual({"gambar": 10 * MB, "video": 50 * MB}, data["batas_unggah"])


class TesContentLength(KasusServer):
    pengaturan_konfig = {"batas_unggah": KECIL}

    def test_di_atas_batas_terbesar_ditolak_tanpa_membaca_badan(self):
        jawab = mentah(self.tim(), 16 * 1024 + 1, b"")  # badan belum dikirim sama sekali
        self.assertTrue(jawab.startswith(b"HTTP/1.1 413"), jawab)
        self.assertEqual([], self.berkas_disk())

    def test_lebih_besar_dari_isi_tidak_menyisakan_berkas(self):
        jawab = mentah(self.tim(), 3000, PNG)
        self.assertTrue(jawab.startswith(b"HTTP/1.1 400"), jawab)
        self.assertEqual([], self.berkas_disk())

    def test_lebih_kecil_dari_isi_hanya_menyimpan_sebanyak_itu(self):
        sari = self.tim()
        jawab = mentah(sari, len(PNG), isi(PNG, 8 * 1024))
        self.assertTrue(jawab.startswith(b"HTTP/1.1 200"), jawab[:80])
        story = self.ok(sari, "GET", "/api/semua")["story"][0]
        self.assertEqual(len(PNG), story["berkas"][0]["ukuran"])


class TesBerkasLama(KasusSambungan):
    pengaturan_konfig = {"batas_unggah": BatasUnggah(gambar=1024, video=1024)}

    def test_di_atas_batas_tetap_dibuka_diunduh_dan_disalin(self):
        bos = self.pemilik()
        nomor = self.konten_baru(bos)["id"]
        besar = isi(PNG, 40 * 1024)
        self.assertEqual(413, unggah(bos, nomor, besar).status)
        # seperti berkas yang diunggah saat batasnya masih longgar
        kunci, ukuran = self.server.aplikasi.penyimpanan.simpan([besar])
        with db.sambungan(self.konfig.jalur_db) as con:
            berkas.pasang(con, {"kunci": kunci, "nama": "lama.png", "tipe": "image/png", "ukuran": ukuran},
                          konten_id=nomor)
        butir = self.ok(bos, "GET", "/api/semua")["konten"][0]["berkas"][0]
        self.assertEqual(besar, bos.minta("GET", butir["url"]).isi)
        self.assertEqual(besar, bos.minta("GET", butir["url"] + "?unduh=1").isi)
        self.ambil(bos, "r2")
        self.assertIn(besar, self.tiruan.r2.objek.values())


if __name__ == "__main__":
    unittest.main()
