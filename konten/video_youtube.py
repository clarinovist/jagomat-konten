"""Video kanal dicatat sendiri sebagai konten Sudah tayang, dikenali dari ID di link tayangnya."""

from collections import defaultdict
from datetime import datetime
from urllib.parse import parse_qs, urlsplit

from . import db, waktu
from .api_youtube import POLA_ID
from .konteks_sambungan import nama_publik
from .layanan_konten import kode_baru, sisipkan

# Penanda di catatan. Selama catatannya masih persis begini, konten itu dianggap salinan otomatis.
PENANDA = "Diambil otomatis dari YouTube."
TANPA_JUDUL = "Video YouTube"
TAYANG = "Sudah tayang"


def id_video(link: str) -> str | None:
    """ID video dari link YouTube; link-nya sendiri tidak pernah dipanggil."""
    try:
        bagian = urlsplit(link)
    except ValueError:
        return None
    host = (bagian.hostname or "").removeprefix("www.").removeprefix("m.")
    potongan = [p for p in bagian.path.split("/") if p]
    calon = None
    if host == "youtu.be" and potongan:
        calon = potongan[0]
    elif host == "youtube.com" and potongan[:1] == ["watch"]:
        calon = parse_qs(bagian.query).get("v", [None])[0]
    elif host == "youtube.com" and len(potongan) > 1 and potongan[0] in ("shorts", "live", "embed"):
        calon = potongan[1]
    return calon if calon and POLA_ID.fullmatch(calon) else None


def _terbit(butir: dict) -> datetime | None:
    """Waktu terbit WIB untuk video publik yang sudah tayang; selain itu None."""
    cuplikan = butir.get("snippet") or {}
    publik = (butir.get("status") or {}).get("privacyStatus") == "public"
    if not publik or cuplikan.get("liveBroadcastContent") != "none":
        return None
    try:
        terbit = datetime.fromisoformat(cuplikan["publishedAt"]).astimezone(waktu.WIB)
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    return terbit if terbit <= waktu.sekarang() else None


def _tertaut(con) -> dict[str, list[dict]]:
    """{ID video: konten yang menautkannya}, termasuk draf dan yang diarsipkan."""
    sql = """SELECT k.id, k.tgl, k.arsip, k.catatan, t.status, t.link
             FROM tayang t JOIN konten k ON k.id = t.konten_id WHERE t.platform = 'yt' AND t.link <> ''"""
    hasil = defaultdict(list)
    for baris in con.execute(sql):
        if kode := id_video(baris["link"]):
            hasil[kode].append(dict(baris))
    return dict(hasil)


def _sisipkan(con, butir: dict, terbit: datetime) -> None:
    isi = {
        "kode": kode_baru(con, "soal"), "bentuk": "soal",
        "judul": nama_publik(butir["snippet"].get("title")) or TANPA_JUDUL,
        "tgl": terbit.date().isoformat(), "jam": terbit.strftime("%H.%M"), "tags": "", "catatan": PENANDA,
    }
    konten_id = sisipkan(con, isi, ["yt"])
    tayang = {"status": TAYANG, "link": f"https://www.youtube.com/watch?v={butir['id']}"}
    db.perbarui(con, "tayang", tayang, {"konten_id": konten_id, "platform": "yt"})


def catat_baru(jalur_db, daftar: list[dict]) -> None:
    """Video yang belum ditautkan di konten mana pun menjadi konten baru, yang terlama dulu."""
    calon = {b["id"]: (terbit, b) for b in daftar
             if isinstance(b.get("id"), str) and POLA_ID.fullmatch(b["id"]) and (terbit := _terbit(b))}
    if not calon:
        return
    with db.sambungan(jalur_db) as con, db.transaksi(con):
        dikenal = _tertaut(con)
        for kode, (terbit, butir) in sorted(calon.items(), key=lambda x: (x[1][0], x[0])):
            if kode not in dikenal:
                _sisipkan(con, butir, terbit)


def arsipkan_salinan(jalur_db) -> None:
    """Salinan otomatis diarsipkan bila videonya sudah ditautkan tim di konten yang juga menerima angka."""
    with db.sambungan(jalur_db) as con, db.transaksi(con):
        for konten in _tertaut(con).values():
            aktif = [b for b in konten if not b["arsip"]]
            manual = [b for b in aktif if b["catatan"] != PENANDA and b["status"] == TAYANG and b["tgl"]]
            for salinan in (b for b in aktif if manual and b["catatan"] == PENANDA):
                db.perbarui(con, "konten", {"arsip": 1}, {"id": salinan["id"]})
