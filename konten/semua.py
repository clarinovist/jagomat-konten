"""Bentuk penuh GET /api/semua."""

import json
from datetime import timedelta

from . import berkas, db, katalog, layanan_aturan, waktu
from . import validasi as v
from .hasil import TAYANG
from .konfig import BatasUnggah
from .sambungan_tampil import URUTAN as SAMBUNGAN
from .validasi import PLATFORM

HARI_JENDELA = 200
KOLOM_KONTEN = ("id", "kode", "bentuk", "judul", "tgl", "jam", "caption", "pin", "tags", "catatan", "kelompok")
KOLOM_TAYANG = ("status", "link", "caption", "pin", "alasan")


def tafsir_sejak(query: dict) -> str:
    """Awal jendela waktu dari query, atau bawaannya."""
    if "sejak" in query:
        return v.tanggal("sejak", query["sejak"])
    return (waktu.sekarang().date() - timedelta(days=HARI_JENDELA)).isoformat()


def semua(con, saya, sejak: str | None = None, tersambung: dict | None = None,
          batas: BatasUnggah = BatasUnggah()) -> dict:
    """sejak sudah tervalidasi. tersambung: {layanan: bool}; tanpa itu semuanya false."""
    sejak = sejak or tafsir_sejak({})
    with db.transaksi(con, tulis=False):
        kat = katalog.muat(con)
        return {
            "saya": {"nama": saya.nama, "peran": saya.peran},
            "hari_ini": waktu.hari_ini(),
            "sejak": sejak,
            "konten": _konten(kat, sejak),
            "story": _story(con, kat, sejak),
            "bank": _baris(con, "SELECT * FROM bank ORDER BY id DESC"),
            "iklan": _iklan(con, kat.lampiran),
            "kampanye": _kampanye(con),
            "pengikut": _pengikut(con),
            "evaluasi": _baris(con, "SELECT * FROM evaluasi ORDER BY sampai DESC, id DESC"),
            "aturan": layanan_aturan.baca_semua(con),
            "aturan_diubah": layanan_aturan.diubah(con),
            "sambungan": tersambung or dict.fromkeys(SAMBUNGAN, False),
            "penyimpanan": berkas.pemakaian(con),
            "batas_unggah": {"gambar": batas.gambar, "video": batas.video},
        }


def _baris(con, sql: str) -> list[dict]:
    return [dict(b) for b in con.execute(sql)]


def _dalam_jendela(baris: dict, tayang: dict, sejak: str) -> bool:
    """Yang belum beres (tanpa tanggal, atau belum tayang di semua platform) selalu ikut."""
    if baris["tgl"] is None or baris["tgl"] >= sejak:
        return True
    return not all(t["status"] == TAYANG for t in tayang.values())


def _tayang(kat, konten_id: int) -> dict:
    hasil = {}
    for pf, baris in kat.tayang.get(konten_id, {}).items():
        kunci = ("konten", konten_id, pf)
        hasil[pf] = {
            **{k: baris[k] for k in KOLOM_TAYANG},
            "berkas": kat.lampiran.get(kunci, []),
            "insight": kat.insight.get(kunci, (None, None))[0],
            "insight_api": kat.dari_api.get(kunci, {}),
            "hasil": kat.hasil.get((konten_id, pf)),
        }
    return hasil


def _satu_konten(kat, baris: dict, turunan: dict) -> dict:
    nomor = baris["id"]
    return {
        **{k: baris[k] for k in KOLOM_KONTEN},
        "berkas": kat.lampiran.get(("konten", nomor, None), []),
        "label": kat.label(nomor),
        "dari": kat.rujukan(baris["dari_id"]),
        "ulang": turunan.get(nomor, []),
        "tayang": _tayang(kat, nomor),
    }


def _konten(kat, sejak: str) -> list[dict]:
    turunan = kat.turunan()
    return [
        _satu_konten(kat, b, turunan) for b in kat.konten
        if not b["arsip"] and _dalam_jendela(b, kat.tayang.get(b["id"], {}), sejak)
    ]


def _story(con, kat, sejak: str) -> list[dict]:
    hasil = []
    for b in con.execute("SELECT * FROM story WHERE tgl >= ? ORDER BY tgl", (sejak,)):
        kunci = ("story", b["tgl"])
        insight = kat.insight.get(kunci, (None, None))[0]
        hasil.append({**dict(b), "berkas": kat.lampiran.get(kunci, []), "insight": insight,
                      "insight_api": kat.dari_api.get(kunci, {})})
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
