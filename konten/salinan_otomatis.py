"""Postingan dari platform dicatat sendiri sebagai konten Sudah tayang, dikenali dari link tayangnya.
Yang caption-nya sama dengan konten dari platform lain ditautkan di konten itu."""

from collections import defaultdict

from . import cocok_caption, db
from .hasil import TAYANG
from .layanan_konten import kode_baru, sisipkan
from .sumber import Postingan, Sumber


def tertaut(con, sumber: Sumber) -> dict[str, list[dict]]:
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
    _tautkan(con, sumber, sisipkan(con, isi, [sumber.platform]), p)


def _tautkan(con, sumber: Sumber, konten_id: int, p: Postingan) -> None:
    """Hanya baris tayang platform ini yang berubah; isi kontennya tidak."""
    sql = "INSERT OR IGNORE INTO tayang (konten_id, platform) VALUES (?, ?)"
    con.execute(sql, (konten_id, sumber.platform))
    db.perbarui(con, "tayang", {"status": TAYANG, "link": p.link},
                {"konten_id": konten_id, "platform": sumber.platform})


def catat_baru(jalur_db, sumber: Sumber, daftar: list[Postingan]) -> None:
    """Yang belum ditautkan di konten mana pun ditautkan di konten yang cocok, atau menjadi konten
    baru; yang terlama dulu. Video soal (YouTube) tidak dicocokkan."""
    calon = {p.kode: p for p in daftar}
    if not calon:
        return
    with db.sambungan(jalur_db) as con, db.transaksi(con):
        dikenal = tertaut(con, sumber)
        for p in sorted(calon.values(), key=lambda p: (p.terbit, p.kode)):
            if p.kode in dikenal:
                continue
            konten_id = None if p.bentuk == "soal" else cocok_caption.cari(con, sumber, p)
            if konten_id is None:
                _sisipkan(con, sumber, p)
            else:
                _tautkan(con, sumber, konten_id, p)
