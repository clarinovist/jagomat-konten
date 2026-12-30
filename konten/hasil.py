"""Label hasil tayangan, satu-satunya sumbernya. Murni: tanpa basis data, jam, atau jaringan."""

import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import date

MENANG = "Winning"
TIDAK = "Tidak winning"
BELUM = "Belum dinilai"
TAYANG = "Sudah tayang"
PENYEBUT = {"ig": "reach", "tt": "view"}
PERSEN = 100
DESIMAL_KALI = 2
DESIMAL_NILAI = 4
BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober",
         "November", "Desember")


@dataclass(frozen=True)
class Angka:
    """Satu tayangan berstatus Sudah tayang beserta insight tercatat terakhir."""

    konten_id: int
    platform: str
    tgl: str | None
    insight: dict | None
    dicatat: str | None


def _mulai_dinilai(tgl: str, baca_hari: int) -> str:
    """Dibatasi tanggal terbesar supaya tanggal tayang yang ganjil tidak menjadi galat."""
    urutan = min(date.fromisoformat(tgl).toordinal() + baca_hari, date.max.toordinal())
    return date.fromordinal(urutan).isoformat()


def _tanggal(iso: str) -> str:
    tahun, bulan, hari = iso.split("-")
    return f"{int(hari)} {BULAN[int(bulan) - 1]} {int(tahun)}"


def _tertahan(angka: Angka, aturan: dict) -> str:
    """Sebab belum bisa dinilai dari isi dan waktu catatnya; kosong bila lolos."""
    if not angka.insight:
        return "Insight belum diisi."
    if angka.tgl:
        mulai = _mulai_dinilai(angka.tgl, aturan["baca_hari"])
        if angka.dicatat < mulai:
            return f"Dinilai dari insight yang dicatat mulai {_tanggal(mulai)}."
    if angka.insight.get("view", 0) < aturan["min_tayangan"]:
        return f"Tayangannya belum sampai {aturan['min_tayangan']:,}.".replace(",", ".")
    return ""


def _nilai_ukuran(platform: str, ukuran: str, insight: dict):
    """None bila angka untuk ukuran itu belum lengkap."""
    if ukuran in ("view", "tonton", "subs"):
        return insight.get(ukuran)
    if ukuran == "bagi":
        isi = [insight[k] for k in ("simpan", "bagi") if k in insight]
        pembilang = sum(isi) if isi else None
    else:
        pembilang = insight.get("like")
    penyebut = insight.get(PENYEBUT[platform])
    if pembilang is None or not penyebut:
        return None
    return pembilang / penyebut * PERSEN


def _nilai_atau_sebab(angka: Angka, aturan: dict) -> tuple:
    sebab = _tertahan(angka, aturan)
    if sebab:
        return None, sebab
    ukuran = aturan["ukuran"][angka.platform]
    nilai = _nilai_ukuran(angka.platform, ukuran, angka.insight)
    if nilai is None:
        return None, "Angka insight-nya belum lengkap."
    return nilai, ""


def _bentuk(label: str, sebab: str, nilai, kali, pembanding: int) -> dict:
    bulat = None if nilai is None else round(nilai, DESIMAL_NILAI)
    return {"label": label, "sebab": sebab, "nilai": bulat, "kali": kali, "pembanding": pembanding}


def _putuskan(nilai, sebab: str, total: tuple, batas: float) -> dict:
    """total = (jumlah, banyaknya) semua yang lolos di platform itu, termasuk diri sendiri."""
    jumlah, banyak = total
    if nilai is None:
        return _bentuk(BELUM, sebab, None, None, banyak)
    lain = banyak - 1
    if not lain:
        return _bentuk(BELUM, "Belum ada konten lain sebagai pembanding.", nilai, None, 0)
    rata = (jumlah - nilai) / lain
    if rata <= 0:
        return _bentuk(BELUM, "Rata-rata pembanding masih 0.", nilai, None, lain)
    kali = round(nilai / rata, DESIMAL_KALI)
    return _bentuk(MENANG if kali >= batas else TIDAK, "", nilai, kali, lain)


def hitung(daftar: list, aturan: dict) -> dict:
    """{(konten_id, platform): H}. daftar: semua Angka; aturan: aturan evaluasi."""
    dinilai = [(angka, *_nilai_atau_sebab(angka, aturan)) for angka in daftar]
    per_platform = defaultdict(list)
    for angka, nilai, _ in dinilai:
        if nilai is not None:
            per_platform[angka.platform].append(nilai)
    total = {platform: (math.fsum(isi), len(isi)) for platform, isi in per_platform.items()}
    return {
        (angka.konten_id, angka.platform):
            _putuskan(nilai, sebab, total.get(angka.platform, (0.0, 0)), aturan["kali"])
        for angka, nilai, sebab in dinilai
    }


def label_konten(status: dict, hasil: dict) -> str | None:
    """status dan hasil sama-sama per platform."""
    label = {isi["label"] for isi in hasil.values() if isi}
    for satu in (MENANG, TIDAK):
        if satu in label:
            return satu
    if status and all(s == TAYANG for s in status.values()):
        return BELUM
    return None
