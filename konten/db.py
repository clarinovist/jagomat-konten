"""Koneksi SQLite: satu per permintaan, transaksi eksplisit."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

TUNGGU_DETIK = 10


def buka(jalur: Path) -> sqlite3.Connection:
    con = sqlite3.connect(jalur, timeout=TUNGGU_DETIK, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute(f"PRAGMA busy_timeout = {TUNGGU_DETIK * 1000}")
    return con


@contextmanager
def sambungan(jalur: Path):
    con = buka(jalur)
    try:
        yield con
    finally:
        con.close()


@contextmanager
def transaksi(con: sqlite3.Connection, tulis: bool = True):
    """Semua berhasil atau tidak sama sekali. tulis=True mengunci sejak awal."""
    con.execute("BEGIN IMMEDIATE" if tulis else "BEGIN")
    try:
        yield con
        con.execute("COMMIT")
    except BaseException:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise


def sisipkan(con, tabel: str, nilai: dict) -> int:
    """tabel dan nama kolom hanya berasal dari kode, nilainya berparameter."""
    kolom = ", ".join(nilai)
    tanda = ", ".join("?" for _ in nilai)
    kursor = con.execute(f"INSERT INTO {tabel} ({kolom}) VALUES ({tanda})", tuple(nilai.values()))
    return kursor.lastrowid


def perbarui(con, tabel: str, nilai: dict, syarat: dict) -> int:
    if not nilai:
        return 0
    ubah = ", ".join(f"{k} = ?" for k in nilai)
    mana = " AND ".join(f"{k} = ?" for k in syarat)
    sql = f"UPDATE {tabel} SET {ubah} WHERE {mana}"
    return con.execute(sql, (*nilai.values(), *syarat.values())).rowcount
