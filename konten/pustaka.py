"""GET /api/pustaka: semua konten untuk dicari, dilihat hasilnya, dan dipakai ulang."""

import re
from collections import Counter

from . import db, hasil, katalog
from . import validasi as v
from .galat import Galat

DIARSIPKAN = "Diarsipkan"
HASIL_SARING = {"winning": hasil.MENANG, "tidak": hasil.TIDAK, "belum": hasil.BELUM}
BATAS_BAWAAN = 24
BATAS_MAKS = 100


def _pola(regex: str, bentuk: str):
    def periksa(nama, nilai):
        if not re.fullmatch(regex, nilai):
            raise Galat(400, f"{nama}: harus berbentuk {bentuk}.")
        return nilai

    return periksa


def _angka(minimum: int, maks: int):
    def periksa(nama, nilai):
        if not re.fullmatch(r"[0-9]{1,9}", nilai) or not minimum <= int(nilai) <= maks:
            raise Galat(400, f"{nama}: harus bilangan bulat {minimum} sampai {maks}.")
        return int(nilai)

    return periksa


SPEK = {
    "cari": v.teks(200),
    "hasil": v.pilihan(*HASIL_SARING),
    "status": v.pilihan(*v.STATUS, DIARSIPKAN),
    "bentuk": v.pilihan(*v.BENTUK),
    "platform": v.pilihan(*v.PLATFORM),
    "kelompok": v.teks(50),
    "tahun": _pola(r"[0-9]{4}", "YYYY"),
    "bulan": _pola(r"[0-9]{4}-(0[1-9]|1[0-2])", "YYYY-MM"),
    "urut": v.pilihan("baru", "hasil"),
    "lewat": _angka(0, 10**9 - 1),
    "batas": _angka(1, BATAS_MAKS),
}


def tafsir(query: dict) -> dict:
    """Isian kosong berarti tidak disaring. sejak milik jendela waktu, tidak berlaku di sini."""
    isi = {k: x for k, x in query.items() if k != "sejak" and not (k in SPEK and x == "")}
    return v.bersihkan(isi, SPEK)


def status_gabungan(status: list) -> str:
    tayang = status.count(hasil.TAYANG)
    if status and tayang == len(status):
        return hasil.TAYANG
    if tayang:
        return f"{tayang} dari {len(status)} tayang"
    return "Draf" if not status or "Draf" in status else "Terjadwal"


def _status(kat, konten_id: int) -> list:
    return [t["status"] for t in kat.tayang.get(konten_id, {}).values()]


def _lolos_status(kat, konten_id: int, diminta: str | None) -> bool:
    """Arsip sudah dipilah lebih dulu. Sudah tayang = minimal satu platform."""
    if diminta in (None, DIARSIPKAN):
        return True
    if diminta == hasil.TAYANG:
        return hasil.TAYANG in _status(kat, konten_id)
    return status_gabungan(_status(kat, konten_id)) == diminta


def _lolos_cari(kat, baris: dict, kata: str) -> bool:
    if not kata:
        return True
    teks = [baris[k] for k in ("judul", "kode", "caption", "tags", "kelompok")]
    teks += [t["caption"] or "" for t in kat.tayang.get(baris["id"], {}).values()]
    return any(kata in satu.casefold() for satu in teks)


def _label(kat, konten_id: int, saring: dict) -> str | None:
    """Label di platform yang dipilih, atau label kontennya bila platform tidak disaring."""
    if "platform" not in saring:
        return kat.label(konten_id)
    satu = kat.hasil_konten(konten_id).get(saring["platform"])
    return satu["label"] if satu else None


def _cocok(kat, baris: dict, saring: dict) -> bool:
    """Semua saringan kecuali bulan, supaya jumlah tiap bulan tetap terlihat."""
    nomor, tgl = baris["id"], baris["tgl"] or ""
    return (
        ("bentuk" not in saring or baris["bentuk"] == saring["bentuk"])
        and ("platform" not in saring or saring["platform"] in kat.tayang.get(nomor, {}))
        and ("kelompok" not in saring or baris["kelompok"] == saring["kelompok"])
        and tgl.startswith(saring.get("tahun", ""))
        and _lolos_status(kat, nomor, saring.get("status"))
        and ("hasil" not in saring or _label(kat, nomor, saring) == HASIL_SARING[saring["hasil"]])
        and _lolos_cari(kat, baris, saring.get("cari", "").casefold())
    )


def _kali_tertinggi(per_platform: dict) -> tuple:
    """(kali, platform) tertinggi, atau (None, None) bila belum ada yang dinilai."""
    dinilai = [(h["kali"], pf) for pf, h in per_platform.items() if h and h["kali"] is not None]
    return max(dinilai, key=lambda satu: satu[0], default=(None, None))


def _urutkan(kat, daftar: list, saring: dict) -> list:
    """Pengurutan stabil: di antara yang setara, id terbaru tetap di depan."""
    terbaru = sorted(daftar, key=lambda b: b["id"], reverse=True)
    if saring.get("urut") == "hasil":
        def kunci(baris):
            semua = kat.hasil_konten(baris["id"])
            dipilih = {pf: h for pf, h in semua.items() if saring.get("platform", pf) == pf}
            kali = _kali_tertinggi(dipilih)[0]
            return kali is not None, kali or 0
    else:
        def kunci(baris):
            return baris["tgl"] is None, baris["tgl"] or ""
    return sorted(terbaru, key=kunci, reverse=True)


def _butir(kat, baris: dict) -> dict:
    nomor = baris["id"]
    per_platform = kat.hasil_konten(nomor)
    utama = _kali_tertinggi(per_platform)[1]
    return {
        **{k: baris[k] for k in ("id", "kode", "judul", "bentuk", "kelompok", "tgl")},
        "status": status_gabungan(_status(kat, nomor)),
        "arsip": bool(baris["arsip"]),
        "label": kat.label(nomor),
        "dari": kat.rujukan(baris["dari_id"]),
        "platform": per_platform,
        "alasan": kat.tayang[nomor][utama]["alasan"] if utama else "",
        "gambar": kat.gambar(nomor),
    }


def pustaka(con, query: dict) -> dict:
    saring = tafsir(query)
    with db.transaksi(con, tulis=False):
        kat = katalog.muat(con)
    arsip = saring.get("status") == DIARSIPKAN
    dasar = [b for b in kat.konten if bool(b["arsip"]) == arsip]
    semua_bulan = [b for b in dasar if _cocok(kat, b, saring)]
    cocok = _urutkan(kat, [b for b in semua_bulan if (b["tgl"] or "").startswith(saring.get("bulan", ""))], saring)
    lewat = saring.get("lewat", 0)
    halaman = cocok[lewat:lewat + saring.get("batas", BATAS_BAWAAN)]
    per_bulan = Counter(b["tgl"][:7] for b in semua_bulan if b["tgl"])
    return {
        "jumlah": len(cocok),
        "tahun": sorted({b["tgl"][:4] for b in dasar if b["tgl"]}, reverse=True),
        "bulan": dict(sorted(per_bulan.items())),
        "butir": [_butir(kat, b) for b in halaman],
    }
