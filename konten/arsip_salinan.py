"""Membereskan salinan otomatis sesudah tim menautkan postingan yang sama di konten sendiri, supaya
angkanya tidak tercatat dua kali."""

from . import db
from .daftar_sumber import PENANDA, kunci_link
from .hasil import TAYANG
from .salinan_otomatis import tertaut
from .sumber import Sumber


def _pisah(konten: list[dict], sumber: Sumber) -> tuple[list[dict], list[dict]]:
    """(salinan otomatis, konten tujuan). Bila ada konten buatan tim, salinan dari platform mana pun
    mengalah; kalau tidak, hanya salinan sumber ini yang mengalah kepada konten lain."""
    aktif = [b for b in konten if not b["arsip"]]
    menerima = [b for b in aktif if b["status"] == TAYANG and b["tgl"]]
    buatan_tim = [b for b in menerima if b["catatan"] not in PENANDA]
    if buatan_tim:
        return [b for b in aktif if b["catatan"] in PENANDA], buatan_tim
    salinan = [b for b in aktif if b["catatan"] == sumber.penanda]
    return salinan, [b for b in menerima if b["catatan"] != sumber.penanda]


def _link_lain(con, konten_id: int, platform: str) -> list:
    sql = "SELECT platform, link, status FROM tayang WHERE konten_id = ? AND platform <> ? AND link <> ''"
    return con.execute(sql, (konten_id, platform)).fetchall()


def _tercakup(con, salinan_id: int, tujuan: list[dict], platform: str) -> bool:
    """True bila semua link platform lain milik salinan juga menerima angka di satu konten tujuan."""
    lain = {kunci_link(b["platform"], b["link"]) for b in _link_lain(con, salinan_id, platform)}
    return any(
        lain <= {kunci_link(b["platform"], b["link"])
                 for b in _link_lain(con, t["id"], platform) if b["status"] == TAYANG}
        for t in tujuan)


def _lepaskan(con, konten_id: int, platform: str) -> None:
    """Platform ini dilepas dari salinan beserta angkanya; platform lainnya tetap."""
    for tabel in ("tayang", "insight"):
        con.execute(f"DELETE FROM {tabel} WHERE konten_id = ? AND platform = ?", (konten_id, platform))


def arsipkan(jalur_db, sumber: Sumber) -> None:
    """Salinan diarsipkan; yang masih memuat platform lain yang belum pindah hanya dilepas."""
    with db.sambungan(jalur_db) as con, db.transaksi(con):
        for konten in tertaut(con, sumber).values():
            salinan, tujuan = _pisah(konten, sumber)
            if not tujuan:
                continue
            for satu in salinan:
                if _tercakup(con, satu["id"], tujuan, sumber.platform):
                    db.perbarui(con, "konten", {"arsip": 1}, {"id": satu["id"]})
                else:
                    _lepaskan(con, satu["id"], sumber.platform)
