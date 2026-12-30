"""Migrasi skema versi 1 ke 2 mempertahankan data, dan cara mundurnya."""

import tempfile
import unittest
from pathlib import Path

from konten import db, skema
from konten.konfig import Konfig

# Sama dengan yang ditulis di docs/PASANG.md.
MUNDUR = "DROP TABLE sambungan; DROP TABLE r2_hapus; PRAGMA user_version = 1;"


class TesMigrasi(unittest.TestCase):
    def setUp(self):
        sementara = tempfile.TemporaryDirectory()
        self.addCleanup(sementara.cleanup)
        self.konfig = Konfig(data=Path(sementara.name) / "data")
        self.konfig.data.mkdir()

    def _versi_satu(self) -> None:
        with db.sambungan(self.konfig.jalur_db) as con:
            for pernyataan in skema.MIGRASI[0]:
                con.execute(pernyataan)
            con.execute("PRAGMA user_version = 1")
            db.sisipkan(con, "konten", {"kode": "R1", "bentuk": "reels", "judul": "Lama", "jam": "19.00"})
            db.sisipkan(con, "tayang", {"konten_id": 1, "platform": "ig", "status": "Sudah tayang"})
            db.sisipkan(con, "insight", {"konten_id": 1, "platform": "ig", "dicatat": "2027-01-01",
                                         "nilai": '{"view": 7}'})
            db.sisipkan(con, "berkas", {"kunci": "a" * 32, "nama": "a.png", "tipe": "image/png",
                                        "ukuran": 1, "konten_id": 1})

    def _isi(self) -> tuple:
        with db.sambungan(self.konfig.jalur_db) as con:
            versi = con.execute("PRAGMA user_version").fetchone()[0]
            tabel = {b[0] for b in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            data = [tuple(tuple(b) for b in con.execute(f"SELECT * FROM {t}"))
                    for t in ("konten", "tayang", "insight", "berkas", "kampanye")]
        return versi, tabel, data

    def test_naik_tanpa_kehilangan_data(self):
        self._versi_satu()
        _, tabel_lama, data_lama = self._isi()
        self.assertNotIn("sambungan", tabel_lama)
        skema.siapkan(self.konfig)
        skema.siapkan(self.konfig)  # aman diulang
        versi, tabel, data = self._isi()
        self.assertEqual((2, data_lama), (versi, data))
        self.assertEqual(tabel_lama | {"sambungan", "r2_hapus"}, tabel)

    def test_basis_data_baru_langsung_versi_2(self):
        skema.siapkan(self.konfig)
        self.assertEqual(2, self._isi()[0])

    def test_cara_mundur_lalu_naik_lagi(self):
        self._versi_satu()
        _, tabel_lama, data_lama = self._isi()
        skema.siapkan(self.konfig)
        with db.sambungan(self.konfig.jalur_db) as con:
            con.executescript(MUNDUR)
        self.assertEqual((1, tabel_lama, data_lama), self._isi())
        skema.siapkan(self.konfig)
        self.assertEqual((2, data_lama), self._isi()[::2])

    def test_versi_lebih_baru_ditolak(self):
        skema.siapkan(self.konfig)
        with db.sambungan(self.konfig.jalur_db) as con:
            con.execute("PRAGMA user_version = 3")
        with self.assertRaises(RuntimeError):
            skema.siapkan(self.konfig)


if __name__ == "__main__":
    unittest.main()
