"""Gambar kecil buatan peramban. Terikat ke kunci berkas fisik, jadi salinan ikut memakainya."""

from . import db
from .galat import Galat, tidak_ada
from .jenis_berkas import PANJANG_KEPALA, kenali

MINI_MAKS = 300 * 1024
TIPE_MINI = ("image/jpeg", "image/png", "image/webp")


def _kunci(con, berkas_id: int) -> str:
    baris = con.execute("SELECT kunci FROM berkas WHERE id = ?", (berkas_id,)).fetchone()
    if not baris:
        raise tidak_ada("Berkas")
    return baris["kunci"]


def _periksa_ukuran(panjang: int) -> None:
    if panjang > MINI_MAKS:
        raise Galat(413, f"Gambar kecil paling besar {MINI_MAKS // 1024} KB.")
    if panjang <= 0:
        raise Galat(400, "Gambar kecil kosong.")


def _baca_penuh(aliran) -> bytes:
    """Panjangnya sudah dibatasi, jadi aman ditampung di memori."""
    potongan, sisa = [], aliran.panjang
    while sisa > 0:
        data = aliran.read(sisa)
        if not data:
            raise Galat(400, "Unggahan terputus sebelum selesai.")
        potongan.append(data)
        sisa -= len(data)
    return b"".join(potongan)


def pasang(con, berkas_id: int, aliran) -> None:
    """aliran punya read() dan panjang. Mengganti gambar kecil yang lama."""
    _periksa_ukuran(aliran.panjang)
    _kunci(con, berkas_id)
    isi = _baca_penuh(aliran)
    tipe = kenali(isi[:PANJANG_KEPALA])
    if tipe not in TIPE_MINI:
        raise Galat(400, "Gambar kecil harus JPEG, WEBP, atau PNG.")
    with db.transaksi(con):
        # Diperiksa lagi di dalam transaksi: berkasnya bisa dilepas selagi badan dibaca.
        con.execute(
            """INSERT INTO mini (kunci, tipe, isi) VALUES (?, ?, ?)
               ON CONFLICT (kunci) DO UPDATE SET tipe = excluded.tipe, isi = excluded.isi""",
            (_kunci(con, berkas_id), tipe, isi),
        )


def ambil(con, berkas_id: int) -> tuple[str, bytes]:
    sql = "SELECT mini.tipe, mini.isi FROM berkas JOIN mini ON mini.kunci = berkas.kunci WHERE berkas.id = ?"
    baris = con.execute(sql, (berkas_id,)).fetchone()
    if not baris:
        raise tidak_ada("Gambar kecil")
    return baris["tipe"], baris["isi"]
