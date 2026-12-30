"""Jumlah pengikut per tanggal. Targetnya ada di aturan home."""

from . import db
from . import validasi as v

SPEK_PENGIKUT = {"platform": v.pilihan(*v.PLATFORM), "tgl": v.tanggal, "jumlah": v.bulat(0)}


def catat_pengikut(con, data: dict) -> None:
    bersih = v.bersihkan(data, SPEK_PENGIKUT, wajib=tuple(SPEK_PENGIKUT))
    with db.transaksi(con):
        con.execute(
            """INSERT INTO pengikut (platform, tgl, jumlah) VALUES (:platform, :tgl, :jumlah)
               ON CONFLICT (platform, tgl) DO UPDATE SET jumlah = excluded.jumlah""",
            bersih,
        )
