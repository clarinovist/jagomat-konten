"""Baris lampiran. Berkas fisik boleh dipakai lebih dari satu baris."""

from pathlib import PurePosixPath

from . import db
from .jenis_berkas import AKHIRAN

NAMA_MAKS = 200


def nama_aman(nama: str, tipe: str) -> str:
    """Nama hanya disimpan sebagai teks tampilan; tidak pernah dipakai sebagai jalur."""
    dasar = PurePosixPath(nama.replace("\\", "/")).name
    bersih = "".join(c for c in dasar if c.isprintable()).strip()
    return bersih[-NAMA_MAKS:] or f"berkas.{AKHIRAN[tipe]}"


def pasang(con, lampiran: dict, **pemilik) -> int:
    """lampiran: kunci, nama, tipe, ukuran. pemilik: konten_id/platform, story_tgl, atau iklan_id/slot."""
    return db.sisipkan(con, "berkas", {**lampiran, **pemilik})


def lepas(con, syarat: str, nilai: tuple) -> list[str]:
    """Hapus baris yang cocok (syarat hanya dari kode) dan kembalikan kuncinya."""
    kunci = [b["kunci"] for b in con.execute(f"SELECT kunci FROM berkas WHERE {syarat}", nilai)]
    con.execute(f"DELETE FROM berkas WHERE {syarat}", nilai)
    return kunci


def bersihkan(con, penyimpanan, kunci: list[str]) -> None:
    """Panggil SETELAH transaksi berhasil: hapus berkas fisik yang tidak dipakai baris mana pun,
    beserta gambar kecilnya. Kuncinya diantrekan supaya salinan di R2 ikut dihapus."""
    for satu in set(kunci):
        if not con.execute("SELECT 1 FROM berkas WHERE kunci = ?", (satu,)).fetchone():
            con.execute("DELETE FROM mini WHERE kunci = ?", (satu,))
            con.execute("INSERT OR IGNORE INTO r2_hapus (kunci) VALUES (?)", (satu,))
            penyimpanan.hapus(satu)


def pemakaian(con) -> dict:
    """Berkas yang dipakai bersama dihitung sekali."""
    sql = """SELECT COUNT(*) AS jumlah, COALESCE(SUM(ukuran), 0) AS terpakai_byte
             FROM (SELECT kunci, MAX(ukuran) AS ukuran FROM berkas GROUP BY kunci)"""
    return dict(con.execute(sql).fetchone())


def bentuk(baris) -> dict:
    """baris memuat ada_mini."""
    url = f"/berkas/{baris['id']}"
    return {
        "id": baris["id"],
        "nama": baris["nama"],
        "tipe": baris["tipe"],
        "ukuran": baris["ukuran"],
        "url": url,
        "mini": f"{url}/mini" if baris["ada_mini"] else None,
    }
