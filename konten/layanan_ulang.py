"""Pakai ulang konten, keluarkan dari arsip, dan buka satu konten."""

from . import db, layanan_konten
from . import validasi as v
from .galat import Galat, tidak_ada
from .hasil import TAYANG

SPEK_ULANG = {
    k: layanan_konten.SPEK_BARU[k] for k in ("judul", "bentuk", "platform", "tgl", "jam", "kelompok")
}
IKUT = ("judul", "bentuk", "caption", "pin", "tags", "catatan", "kelompok")


def _konten(con, konten_id: int) -> dict:
    """Termasuk yang diarsipkan."""
    baris = con.execute("SELECT * FROM konten WHERE id = ?", (konten_id,)).fetchone()
    if not baris:
        raise tidak_ada("Konten")
    return dict(baris)


def info(con, konten_id: int) -> dict:
    baris = _konten(con, konten_id)
    return {"id": baris["id"], "tgl": baris["tgl"], "arsip": bool(baris["arsip"])}


def kembalikan(con, konten_id: int) -> None:
    with db.transaksi(con):
        _konten(con, konten_id)
        db.perbarui(con, "konten", {"arsip": 0}, {"id": konten_id})


def _tayang(con, konten_id: int) -> dict:
    sql = "SELECT platform, status, caption, pin FROM tayang WHERE konten_id = ? ORDER BY platform"
    return {b["platform"]: dict(b) for b in con.execute(sql, (konten_id,))}


def _salin_teks(con, tayang: dict, baru_id: int, platform: list) -> None:
    for pf in platform:
        if pf in tayang:
            isi = {k: tayang[pf][k] for k in ("caption", "pin")}
            db.perbarui(con, "tayang", isi, {"konten_id": baru_id, "platform": pf})


def _salin_berkas(con, lama_id: int, baru_id: int, platform: list) -> None:
    """Berkas umum dan milik platform yang ikut. Kuncinya sama: berkas fisiknya dipakai bersama."""
    tanda = ", ".join("?" for _ in platform)
    con.execute(
        f"""INSERT INTO berkas (kunci, nama, tipe, ukuran, konten_id, platform)
            SELECT kunci, nama, tipe, ukuran, ?, platform FROM berkas
            WHERE konten_id = ? AND (platform IS NULL OR platform IN ({tanda})) ORDER BY id""",
        (baru_id, lama_id, *platform),
    )


def ulang(con, konten_id: int, data: dict) -> None:
    """Konten baru berstatus Draf. tgl wajib dikirim (boleh null) supaya tidak diam-diam memakai yang lama."""
    bersih = v.bersihkan(data, SPEK_ULANG, wajib=("tgl",))
    with db.transaksi(con):
        lama = _konten(con, konten_id)
        tayang = _tayang(con, konten_id)
        if not lama["arsip"] and not any(t["status"] == TAYANG for t in tayang.values()):
            raise Galat(409, "Hanya konten yang sudah tayang atau diarsipkan yang bisa dipakai ulang.")
        platform = list(dict.fromkeys(bersih.pop("platform", tayang)))
        kolom = {**{k: lama[k] for k in IKUT}, **bersih, "dari_id": konten_id}
        kolom = {**kolom, "kode": layanan_konten.kode_baru(con, kolom["bentuk"])}
        baru_id = layanan_konten.sisipkan(con, kolom, platform)
        _salin_teks(con, tayang, baru_id, platform)
        _salin_berkas(con, konten_id, baru_id, platform)
