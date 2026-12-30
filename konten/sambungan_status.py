"""Status tiap sambungan di basis data: hanya waktu, kode galat, nama publik, dan ringkasan angka.
keadaan: '' belum diuji sejak server mulai, 'tersambung', atau 'ditolak'."""

import json

from . import waktu

KODE_DITOLAK = ("ditolak", "izin")


def tandai_belum_teruji(con) -> None:
    """Saat server mulai: kunci bisa saja sudah diganti, jadi harus dibuktikan lagi."""
    con.execute("UPDATE sambungan SET keadaan = ''")


def baca(con) -> dict[str, dict]:
    hasil = {}
    for baris in con.execute("SELECT * FROM sambungan"):
        hasil[baris["nama"]] = {**dict(baris), "data": json.loads(baris["data"])}
    return hasil


def _simpan(con, nama: str, isi: dict) -> None:
    """Nama kolom hanya dari kode."""
    kolom = ", ".join(("nama", *isi))
    tanda = ", ".join("?" for _ in range(len(isi) + 1))
    ubah = ", ".join(f"{k} = excluded.{k}" for k in isi)
    sql = f"INSERT INTO sambungan ({kolom}) VALUES ({tanda}) ON CONFLICT (nama) DO UPDATE SET {ubah}"
    con.execute(sql, (nama, *isi.values()))


def tersambung(con, nama: str, identitas: str) -> None:
    """Panggilan pertama berhasil; tarikannya masih berjalan."""
    _simpan(con, nama, {"keadaan": "tersambung", "identitas": identitas, "galat": ""})


def berhasil(con, nama: str, tarikan) -> None:
    _simpan(con, nama, {
        "keadaan": "tersambung", "identitas": tarikan.identitas, "berhasil": waktu.cap_waktu(),
        "galat": tarikan.galat, "peringatan": tarikan.peringatan, "data": json.dumps(tarikan.data),
    })


def gagal(con, nama: str, kode: str) -> None:
    """Gangguan sesaat tidak mengubah keadaan; penolakan kunci mengubahnya."""
    ditolak = {"keadaan": "ditolak"} if kode in KODE_DITOLAK else {}
    _simpan(con, nama, {**ditolak, "galat": kode})
