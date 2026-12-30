"""Jumlah pengikut per tanggal dan target per platform."""

from . import db
from . import validasi as v
from .galat import Galat

SPEK_PENGIKUT = {"platform": v.pilihan(*v.PLATFORM), "tgl": v.tanggal, "jumlah": v.bulat(0)}
SPEK_TARGET = {"platform": v.pilihan(*v.PLATFORM), "jumlah": v.atau_null(v.bulat(0))}


def catat_pengikut(con, data: dict) -> None:
    bersih = v.bersihkan(data, SPEK_PENGIKUT, wajib=tuple(SPEK_PENGIKUT))
    with db.transaksi(con):
        con.execute(
            """INSERT INTO pengikut (platform, tgl, jumlah) VALUES (:platform, :tgl, :jumlah)
               ON CONFLICT (platform, tgl) DO UPDATE SET jumlah = excluded.jumlah""",
            bersih,
        )


def atur_target(con, saya, data: dict) -> None:
    if saya.peran != "pemilik":
        raise Galat(403, "Hanya Pemilik yang boleh mengubah target.")
    bersih = v.bersihkan(data, SPEK_TARGET, wajib=tuple(SPEK_TARGET))
    with db.transaksi(con):
        con.execute(
            """INSERT INTO target (platform, jumlah) VALUES (:platform, :jumlah)
               ON CONFLICT (platform) DO UPDATE SET jumlah = excluded.jumlah""",
            bersih,
        )
