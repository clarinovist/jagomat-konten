"""Aturan per fitur. Yang disimpan hanya yang diubah; sisanya mengikuti bawaan."""

import json
from datetime import date

from . import db, waktu
from . import validasi as v
from .aturan_spek import FITUR, KHUSUS_PEMILIK, SPEK, bawaan
from .galat import Galat


def _gabung(lama: dict, baru: dict) -> dict:
    """Objek digabung per kunci; daftar dan nilai tunggal diganti."""
    hasil = dict(lama)
    for kunci, isi in baru.items():
        keduanya = isinstance(isi, dict) and isinstance(lama.get(kunci), dict)
        hasil[kunci] = _gabung(lama[kunci], isi) if keduanya else isi
    return hasil


def _isian(con, fitur: str) -> dict:
    baris = con.execute("SELECT isi FROM aturan WHERE fitur = ?", (fitur,)).fetchone()
    return json.loads(baris["isi"]) if baris else {}


def baca(con, fitur: str) -> dict:
    return _gabung(bawaan()[fitur], _isian(con, fitur))


def baca_semua(con) -> dict:
    return {fitur: baca(con, fitur) for fitur in FITUR}


def diubah(con) -> dict:
    catatan = {
        b["fitur"]: {"oleh": b["oleh"], "kapan": b["kapan"]}
        for b in con.execute("SELECT fitur, oleh, kapan FROM aturan")
    }
    return {fitur: catatan.get(fitur) for fitur in FITUR}


def _simpan(con, saya, fitur: str, isian: dict) -> None:
    con.execute(
        """INSERT INTO aturan (fitur, isi, oleh, kapan) VALUES (?, ?, ?, ?)
           ON CONFLICT (fitur) DO UPDATE SET isi = excluded.isi, oleh = excluded.oleh, kapan = excluded.kapan""",
        (fitur, json.dumps(isian, ensure_ascii=False), saya.nama, waktu.cap_waktu()),
    )


def ubah(con, saya, fitur: str, data: dict) -> None:
    """fitur berasal dari pola jalur. Satu kunci khusus Pemilik menggagalkan seluruh permintaan."""
    if saya.peran != "pemilik" and set(KHUSUS_PEMILIK.get(fitur, ())) & set(data):
        raise Galat(403, "Hanya Pemilik yang boleh mengubah batas dana harian.")
    bersih = v.bersihkan(data, SPEK[fitur])
    if not bersih:
        return
    with db.transaksi(con):
        _simpan(con, saya, fitur, _gabung(_isian(con, fitur), bersih))


def setel_ulang(con, saya, fitur: str) -> None:
    """Kembali ke bawaan. Bagian khusus Pemilik dipertahankan bila yang meminta bukan Pemilik."""
    with db.transaksi(con):
        tahan = () if saya.peran == "pemilik" else KHUSUS_PEMILIK.get(fitur, ())
        isian = _isian(con, fitur)
        sisa = {k: isi for k, isi in isian.items() if k in tahan}
        if sisa and sisa == isian:
            return
        if sisa:
            _simpan(con, saya, fitur, sisa)
        else:
            con.execute("DELETE FROM aturan WHERE fitur = ?", (fitur,))


def bawaan_konten(con, bentuk: str) -> dict:
    aturan = baca(con, "jadwal")["bentuk"][bentuk]
    return {k: aturan[k] for k in ("jam", "tags")}


def bawaan_story(con, tgl: str) -> dict:
    """tgl sudah tervalidasi; daftar tema dimulai hari Senin."""
    aturan = baca(con, "story")
    return {"jam": aturan["jam"], **aturan["tema"][date.fromisoformat(tgl).weekday()]}


def bawaan_iklan(con) -> dict:
    aturan = baca(con, "iklan")
    return {k: aturan[k] for k in ("link", "tombol")}
