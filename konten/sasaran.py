"""Menghubungkan angka dari platform ke konten dan pengikut di basis data."""

from datetime import timedelta

from . import db, layanan_angka, waktu

HARI_INSIGHT = 90


def batas_tanggal(hari: int | None) -> str:
    """Teks kosong mendahului semua tanggal, jadi berarti tanpa batas."""
    return "" if hari is None else (waktu.sekarang().date() - timedelta(days=hari)).isoformat()


def sasaran(jalur_db, platform: str, urai, hari: int | None = HARI_INSIGHT) -> dict[str, tuple[int, ...]]:
    """{id di platform: (konten_id, ..)} untuk konten yang sudah tayang dalam `hari` terakhir (None = semua).
    urai(link) mengembalikan id atau None; link tidak pernah dipanggil."""
    sql = """SELECT t.konten_id, t.link FROM tayang t JOIN konten k ON k.id = t.konten_id
             WHERE t.platform = ? AND t.status = 'Sudah tayang' AND k.arsip = 0 AND k.tgl >= ?"""
    with db.sambungan(jalur_db) as con:
        baris = con.execute(sql, (platform, batas_tanggal(hari))).fetchall()
    hasil: dict[str, tuple[int, ...]] = {}
    for b in baris:
        kode = urai(b["link"])
        if kode:
            hasil = {**hasil, kode: (*hasil.get(kode, ()), b["konten_id"])}
    return hasil


def catat_pengikut(jalur_db, platform: str, jumlah: int | None) -> None:
    """Angka kosong atau 0 tidak menimpa pengikut yang sudah tercatat."""
    with db.sambungan(jalur_db) as con:
        sql = "SELECT 1 FROM pengikut WHERE platform = ? AND jumlah > 0"
        if jumlah is None or (jumlah == 0 and con.execute(sql, (platform,)).fetchone()):
            return
        isi = {"platform": platform, "tgl": waktu.hari_ini(), "jumlah": jumlah}
        layanan_angka.catat_pengikut(con, isi)
