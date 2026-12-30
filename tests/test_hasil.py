"""Label hasil: modul murni, lalu pemakaiannya di /api/semua."""

import unittest
from datetime import timedelta

from bantu import KasusServer
from konten import hasil, waktu
from konten.aturan_spek import bawaan

W, T, B = "Winning", "Tidak winning", "Belum dinilai"


def aturan(**ukuran) -> dict:
    dasar = bawaan()["evaluasi"]
    return {**dasar, "ukuran": {**dasar["ukuran"], **ukuran}}


def angka(nomor, insight, platform="ig", tgl="2027-01-01", dicatat="2027-01-08"):
    return hasil.Angka(nomor, platform, tgl, insight, dicatat)


def per_nomor(*daftar, **ukuran) -> dict:
    return {nomor: h for (nomor, _), h in hasil.hitung(list(daftar), aturan(**ukuran)).items()}


def bagi(simpan, reach=1000, view=1000) -> dict:
    return {"view": view, "reach": reach, "simpan": simpan}


class TesHitung(unittest.TestCase):
    def test_batas_kali_memakai_angka_dua_desimal(self):
        for tinggi, kali, label in ((1500, 1.5, W), (1496, 1.5, W), (1494, 1.49, T)):
            with self.subTest(tinggi=tinggi):
                h = per_nomor(angka(1, {"view": tinggi}), angka(2, {"view": 1000}), ig="view")
                self.assertEqual((label, kali, 1, tinggi),
                                 (h[1]["label"], h[1]["kali"], h[1]["pembanding"], h[1]["nilai"]))
                self.assertEqual(T, h[2]["label"])
        h = per_nomor(angka(1, bagi(3)), angka(2, bagi(2)))
        self.assertEqual((W, 1.5, 0.3, ""), (h[1]["label"], h[1]["kali"], h[1]["nilai"], h[1]["sebab"]))

    def test_rata_rata_tanpa_diri_sendiri(self):
        h = per_nomor(*(angka(i, {"view": v}) for i, v in enumerate((3000, 1000, 2000), 1)), ig="view")
        self.assertEqual([2.0, 0.4, 1.0], [h[i]["kali"] for i in (1, 2, 3)])
        self.assertEqual(2, h[1]["pembanding"])

    def test_tepat_min_tayangan(self):
        h = per_nomor(angka(1, bagi(5, view=500)), angka(2, bagi(5, view=500)), angka(3, bagi(50, view=499)))
        self.assertEqual((T, 1.0, 1), (h[1]["label"], h[1]["kali"], h[1]["pembanding"]))
        self.assertEqual((B, None, None), (h[3]["label"], h[3]["kali"], h[3]["nilai"]))
        self.assertIn("500", h[3]["sebab"])

    def test_baca_hari(self):
        lain = angka(2, bagi(2))
        dini = per_nomor(angka(1, bagi(9), dicatat="2027-01-07"), lain)
        self.assertEqual(B, dini[1]["label"])
        self.assertIn("8 Januari 2027", dini[1]["sebab"])
        self.assertEqual((B, 0), (dini[2]["label"], dini[2]["pembanding"]))
        self.assertEqual(W, per_nomor(angka(1, bagi(9), dicatat="2027-01-08"), lain)[1]["label"])
        self.assertEqual(W, per_nomor(angka(1, bagi(9), tgl=None, dicatat="2020-01-01"), lain)[1]["label"])

    def test_angka_ukuran_tidak_lengkap(self):
        lain = angka(9, bagi(2))
        for insight in (bagi(5, reach=0), {"view": 1000, "simpan": 5}, {"view": 1000, "reach": 100}):
            with self.subTest(insight=insight):
                h = per_nomor(angka(1, insight), lain)
                self.assertEqual((B, None), (h[1]["label"], h[1]["nilai"]))
                self.assertIn("lengkap", h[1]["sebab"])
        h = per_nomor(angka(1, {"view": 1000, "reach": 100, "bagi": 1}), lain)
        self.assertEqual(1.0, h[1]["nilai"])

    def test_insight_kosong(self):
        h = per_nomor(angka(1, None, dicatat=None), angka(2, bagi(2)))
        self.assertEqual((B, None, None), (h[1]["label"], h[1]["kali"], h[1]["nilai"]))
        self.assertTrue(h[1]["sebab"])

    def test_satu_satunya_dan_rata_nol(self):
        sendiri = per_nomor(angka(1, bagi(9)))[1]
        self.assertEqual((B, None, 0.9, 0),
                         (sendiri["label"], sendiri["kali"], sendiri["nilai"], sendiri["pembanding"]))
        h = per_nomor(angka(1, bagi(9)), angka(2, bagi(0)), angka(3, bagi(0)))
        self.assertEqual((B, None, 2), (h[1]["label"], h[1]["kali"], h[1]["pembanding"]))
        self.assertIn("0", h[1]["sebab"])
        self.assertEqual((T, 0.0), (h[2]["label"], h[2]["kali"]))

    def test_platform_tidak_dicampur(self):
        h = hasil.hitung([angka(1, bagi(9)), angka(1, {"view": 1000, "bagi": 9}, platform="tt")], aturan())
        self.assertEqual({B}, {isi["label"] for isi in h.values()})

    def test_ganti_ukuran_dan_penyebut(self):
        satu = {"view": 2000, "reach": 1000, "like": 100, "simpan": 40}
        dua = {"view": 4000, "reach": 1000, "like": 50, "simpan": 10}
        for platform, ukuran, nilai in (("ig", "bagi", 4.0), ("ig", "like", 10.0), ("ig", "view", 2000),
                                        ("tt", "bagi", 2.0), ("tt", "like", 5.0)):
            with self.subTest(platform=platform, ukuran=ukuran):
                h = per_nomor(angka(1, satu, platform), angka(2, dua, platform), **{platform: ukuran})
                self.assertEqual(nilai, h[1]["nilai"])

    def test_youtube(self):
        satu, dua = {"view": 900, "tonton": 60.5, "subs": 0}, {"view": 900, "tonton": 30, "subs": 4}
        pasangan = (angka(1, satu, "yt"), angka(2, dua, "yt"))
        self.assertEqual((W, 60.5), (per_nomor(*pasangan)[1]["label"], per_nomor(*pasangan)[1]["nilai"]))
        subs = per_nomor(*pasangan, yt="subs")
        self.assertEqual((T, 0.0, 0), (subs[1]["label"], subs[1]["kali"], subs[1]["nilai"]))

    def test_label_konten(self):
        h = {label: {"label": label} for label in (W, T, B)}
        for status, isi, label in (
            (("Sudah tayang", "Sudah tayang"), (T, W), W), (("Sudah tayang", "Draf"), (T, None), T),
            (("Sudah tayang", "Sudah tayang"), (B, T), T), (("Sudah tayang", "Sudah tayang"), (B, B), B),
            (("Sudah tayang", "Draf"), (B, None), None), (("Draf", "Terjadwal"), (None, None), None),
        ):
            with self.subTest(status=status, isi=isi):
                pasangan = dict(zip(("ig", "tt"), status))
                tayang = {pf: h.get(x) for pf, x in zip(("ig", "tt"), isi)}
                self.assertEqual(label, hasil.label_konten(pasangan, tayang))


class TesLabelApi(KasusServer):
    def setUp(self):
        super().setUp()
        self.sari = self.tim()

    def terbit(self, view, umur=10, **isi) -> int:
        tgl = (waktu.sekarang().date() - timedelta(days=umur)).isoformat()
        konten = self.konten_baru(self.sari, **{"platform": ["ig"], "tgl": tgl, **isi})
        jalur = f"/api/konten/{konten['id']}/tayang/ig"
        self.ok(self.sari, "PUT", jalur, {"status": "Sudah tayang"})
        nilai = {"view": view, "reach": 1000, "simpan": view // 100}
        data = {"jenis": "konten", "ref": konten["id"], "platform": "ig", "nilai": nilai}
        self.ok(self.sari, "PUT", "/api/insight", data)
        return konten["id"]

    def konten(self, nomor) -> dict:
        return next(k for k in self.ok(self.sari, "GET", "/api/semua")["konten"] if k["id"] == nomor)

    def test_label_di_semua_termasuk_pembanding_arsip(self):
        menang, biasa = self.terbit(3000), self.terbit(1000)
        draf = self.konten_baru(self.sari)
        self.assertEqual((None, None), (draf["label"], draf["tayang"]["ig"]["hasil"]))
        self.ok(self.sari, "DELETE", f"/api/konten/{biasa}")
        konten = self.konten(menang)
        h = konten["tayang"]["ig"]["hasil"]
        self.assertEqual((W, W, 3.0, 1), (konten["label"], h["label"], h["kali"], h["pembanding"]))
        self.ok(self.sari, "PATCH", "/api/aturan/evaluasi", {"kali": 4})
        self.assertEqual(T, self.konten(menang)["label"])

    def test_baca_hari_dari_tanggal_tayang(self):
        dini, pas = self.terbit(3000, umur=6), self.terbit(1000, umur=7)
        self.assertEqual(B, self.konten(dini)["label"])
        besok = (waktu.sekarang().date() + timedelta(days=1)).isoformat()
        self.assertIn(f"mulai {int(besok[8:])} ", self.konten(dini)["tayang"]["ig"]["hasil"]["sebab"])
        self.assertIn("pembanding", self.konten(pas)["tayang"]["ig"]["hasil"]["sebab"])

    def test_tanggal_tayang_paling_ujung_tidak_merusak_jawaban(self):
        konten = self.konten_baru(self.sari, platform=["ig"], tgl="9999-12-31")
        jalur = f"/api/konten/{konten['id']}/tayang/ig"
        self.ok(self.sari, "PUT", jalur, {"status": "Sudah tayang"})
        data = {"jenis": "konten", "ref": konten["id"], "platform": "ig", "nilai": {"view": 900}}
        self.assertEqual(B, self.ok(self.sari, "PUT", "/api/insight", data)["konten"][0]["label"])

    def test_alasan(self):
        nomor = self.terbit(1000)
        jalur = f"/api/konten/{nomor}/tayang/ig"
        self.assertEqual("", self.konten(nomor)["tayang"]["ig"]["alasan"])
        self.ok(self.sari, "PUT", jalur, {"alasan": "Hook di detik pertama"})
        self.assertEqual("Hook di detik pertama", self.konten(nomor)["tayang"]["ig"]["alasan"])
        self.gagal(400, self.sari, "PUT", jalur, {"alasan": "x" * 2001})
        self.ok(self.sari, "PUT", jalur, {"alasan": "x" * 2000})


if __name__ == "__main__":
    unittest.main()
