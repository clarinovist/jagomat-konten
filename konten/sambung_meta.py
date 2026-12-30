"""Meta Marketing API, BACA saja: hasil akun iklan 30 hari terakhir."""

import math

from .graph import VERSI, ambil_json
from .konteks_sambungan import Konteks, Tarikan, bilangan, daftar_objek, nama_publik

HOST = "graph.facebook.com"
KOLOM = {"impressions": "tayangan", "reach": "jangkauan", "clicks": "klik"}


def _minta(k: Konteks, kunci, jalur: str, query) -> dict:
    return ambil_json(k.jaringan, HOST, f"/{VERSI}/{jalur}", kunci.token, query)


def _rupa(nilai) -> float | None:
    """spend berupa teks desimal."""
    try:
        angka = float(nilai)
    except (TypeError, ValueError):
        return None
    return angka if math.isfinite(angka) and 0 <= angka <= 10**15 else None


def _hasil(baris: dict) -> dict | None:
    """None berarti belum ada iklan yang berjalan, bukan hasil bernilai 0."""
    angka = {kita: bilangan(baris.get(asal)) for asal, kita in KOLOM.items()}
    biaya = _rupa(baris.get("spend"))
    if not biaya and not angka["tayangan"]:
        return None
    return {"biaya": biaya, **angka}


def ambil(k: Konteks, kunci, lapor) -> Tarikan:
    akun = _minta(k, kunci, kunci.akun, (("fields", "name,currency"),))
    nama = nama_publik(akun.get("name"))
    lapor(nama)
    query = (("fields", "spend,impressions,reach,clicks,account_currency"), ("date_preset", "last_30d"))
    baris = next(iter(daftar_objek(_minta(k, kunci, f"{kunci.akun}/insights", query).get("data"))), {})
    mata_uang = nama_publik(baris.get("account_currency") or akun.get("currency"))[:3]
    return Tarikan(identitas=nama, data={"iklan": _hasil(baris), "mata_uang": mata_uang})
