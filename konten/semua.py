"""Bentuk penuh GET /api/semua."""

import json
from collections import defaultdict

from . import berkas, db, layanan_aturan, waktu
from .validasi import PLATFORM

# Tahap ini belum ada sambungan apa pun, dan kunci API tidak diterima atau disimpan.
SAMBUNGAN = ("r2", "instagram", "tiktok", "youtube", "meta")


def semua(con, saya) -> dict:
    with db.transaksi(con, tulis=False):
        lampiran = _lampiran(con)
        insight = _insight(con)
        return {
            "saya": {"nama": saya.nama, "peran": saya.peran},
            "hari_ini": waktu.hari_ini(),
            "konten": _konten(con, lampiran, insight),
            "story": _story(con, lampiran, insight),
            "bank": _baris(con, "SELECT * FROM bank ORDER BY id DESC"),
            "iklan": _iklan(con, lampiran),
            "kampanye": _kampanye(con),
            "pengikut": _pengikut(con),
            "evaluasi": _baris(con, "SELECT * FROM evaluasi ORDER BY sampai DESC, id DESC"),
            "aturan": layanan_aturan.baca_semua(con),
            "aturan_diubah": layanan_aturan.diubah(con),
            "sambungan": {nama: False for nama in SAMBUNGAN},
            "penyimpanan": berkas.pemakaian(con),
        }


def _baris(con, sql: str) -> list[dict]:
    return [dict(b) for b in con.execute(sql)]


def _lampiran(con) -> defaultdict:
    """Kelompokkan sekali jalan menurut pemiliknya."""
    hasil = defaultdict(list)
    for b in con.execute("SELECT * FROM berkas ORDER BY id"):
        if b["konten_id"] is not None:
            kunci = ("konten", b["konten_id"], b["platform"])
        elif b["story_tgl"] is not None:
            kunci = ("story", b["story_tgl"])
        else:
            kunci = ("iklan", b["iklan_id"], b["slot"])
        hasil[kunci].append(berkas.bentuk(b))
    return hasil


def _insight(con) -> dict:
    """Urut tanggal catat, jadi yang terbaru menimpa yang lama."""
    hasil = {}
    for b in con.execute("SELECT * FROM insight ORDER BY dicatat, id"):
        if b["konten_id"] is not None:
            kunci = ("konten", b["konten_id"], b["platform"])
        else:
            kunci = ("story", b["story_tgl"])
        hasil[kunci] = json.loads(b["nilai"]) or None
    return hasil


def _tayang(con, lampiran, insight) -> defaultdict:
    hasil = defaultdict(dict)
    for b in con.execute("SELECT * FROM tayang ORDER BY konten_id, platform"):
        kunci = ("konten", b["konten_id"], b["platform"])
        hasil[b["konten_id"]][b["platform"]] = {
            **{k: b[k] for k in ("status", "link", "caption", "pin")},
            "berkas": lampiran.get(kunci, []),
            "insight": insight.get(kunci),
        }
    return hasil


def _konten(con, lampiran, insight) -> list[dict]:
    tayang = _tayang(con, lampiran, insight)
    sql = """SELECT id, kode, bentuk, judul, tgl, jam, caption, pin, tags, catatan FROM konten
             WHERE arsip = 0 ORDER BY tgl IS NULL, tgl, jam, id"""
    return [
        {**dict(b), "berkas": lampiran.get(("konten", b["id"], None), []), "tayang": tayang.get(b["id"], {})}
        for b in con.execute(sql)
    ]


def _story(con, lampiran, insight) -> list[dict]:
    hasil = []
    for b in con.execute("SELECT * FROM story ORDER BY tgl"):
        kunci = ("story", b["tgl"])
        hasil.append({**dict(b), "berkas": lampiran.get(kunci, []), "insight": insight.get(kunci)})
    return hasil


def _iklan(con, lampiran) -> list[dict]:
    def slot(iklan_id, nama):
        isi = lampiran.get(("iklan", iklan_id, nama))
        return isi[-1] if isi else None

    return [
        {**dict(b), "berkas": {nama: slot(b["id"], nama) for nama in ("feed", "tegak")}}
        for b in con.execute("SELECT * FROM iklan ORDER BY id")
    ]


def _kampanye(con) -> dict:
    b = con.execute("SELECT * FROM kampanye WHERE id = 1").fetchone()
    isi = {k: b[k] for k in ("nama", "tujuan", "dana_harian", "lama_hari", "status")}
    return {**isi, "pesan": json.loads(b["pesan"])}


def _pengikut(con) -> dict:
    hasil = {p: [] for p in PLATFORM}
    for b in con.execute("SELECT * FROM pengikut ORDER BY tgl"):
        hasil[b["platform"]].append({"tgl": b["tgl"], "jumlah": b["jumlah"]})
    return hasil
