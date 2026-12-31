"""Postingan dari platform dicatat sendiri sebagai konten Sudah tayang, dikenali dari link tayangnya."""

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from . import db
from .layanan_konten import kode_baru, sisipkan

TAYANG = "Sudah tayang"


@dataclass(frozen=True)
class Sumber:
    platform: str
    penanda: str  # selama catatannya masih persis begini, konten itu dianggap salinan otomatis
    urai: Callable[[str], str | None]  # link -> kode postingan


@dataclass(frozen=True)
class Postingan:
    kode: str
    terbit: datetime  # WIB
    bentuk: str
    judul: str
    link: str
    caption: str = ""


def _tertaut(con, sumber: Sumber) -> dict[str, list[dict]]:
    """{kode postingan: konten yang menautkannya}, termasuk draf dan yang diarsipkan."""
    sql = """SELECT k.id, k.tgl, k.arsip, k.catatan, t.status, t.link
             FROM tayang t JOIN konten k ON k.id = t.konten_id WHERE t.platform = ? AND t.link <> ''"""
    hasil = defaultdict(list)
    for baris in con.execute(sql, (sumber.platform,)):
        if kode := sumber.urai(baris["link"]):
            hasil[kode].append(dict(baris))
    return dict(hasil)


def _sisipkan(con, sumber: Sumber, p: Postingan) -> None:
    isi = {
        "kode": kode_baru(con, p.bentuk), "bentuk": p.bentuk, "judul": p.judul, "caption": p.caption,
        "tgl": p.terbit.date().isoformat(), "jam": p.terbit.strftime("%H.%M"), "tags": "",
        "catatan": sumber.penanda,
    }
    konten_id = sisipkan(con, isi, [sumber.platform])
    db.perbarui(con, "tayang", {"status": TAYANG, "link": p.link},
                {"konten_id": konten_id, "platform": sumber.platform})


def catat_baru(jalur_db, sumber: Sumber, daftar: list[Postingan]) -> None:
    """Yang belum ditautkan di konten mana pun menjadi konten baru, yang terlama dulu."""
    calon = {p.kode: p for p in daftar}
    if not calon:
        return
    with db.sambungan(jalur_db) as con, db.transaksi(con):
        dikenal = _tertaut(con, sumber)
        for p in sorted(calon.values(), key=lambda p: (p.terbit, p.kode)):
            if p.kode not in dikenal:
                _sisipkan(con, sumber, p)


def arsipkan(jalur_db, sumber: Sumber) -> None:
    """Salinan otomatis diarsipkan bila tim menautkannya di konten yang juga menerima angka."""
    with db.sambungan(jalur_db) as con, db.transaksi(con):
        for konten in _tertaut(con, sumber).values():
            aktif = [b for b in konten if not b["arsip"]]
            manual = [b for b in aktif if b["catatan"] != sumber.penanda and b["status"] == TAYANG and b["tgl"]]
            for salinan in (b for b in aktif if manual and b["catatan"] == sumber.penanda):
                db.perbarui(con, "konten", {"arsip": 1}, {"id": salinan["id"]})
