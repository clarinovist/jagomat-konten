"""Syarat aturan jadwal saat status tayangan berganti. Impor tidak lewat sini."""

import re

from . import layanan_aturan
from .galat import Galat

TERJADWAL = "Terjadwal"
SUDAH_TAYANG = "Sudah tayang"
HASHTAG = re.compile(r"#\w+")
TAUTAN = re.compile(r"https?://\S+")


def kata_terpakai(teks: str, daftar_kata: list) -> list:
    """Kata utuh, tanpa beda huruf besar/kecil. Kata dicocokkan harfiah."""
    hasil = []
    for kata in daftar_kata:
        inti = r"\s+".join(map(re.escape, kata.split()))
        if re.search(rf"(?<!\w){inti}(?!\w)", teks, re.IGNORECASE):
            hasil.append(kata)
    return hasil


def _sesudah(con, konten_id: int, lama: dict, perubahan: dict) -> dict:
    """Isi tayangan seandainya perubahan disimpan. Kosong berarti ikut konten."""
    konten = con.execute("SELECT caption, pin, tags FROM konten WHERE id = ?", (konten_id,)).fetchone()
    gabung = {**lama, **perubahan}
    return {
        "caption": gabung.get("caption") or konten["caption"],
        "pin": gabung.get("pin") or konten["pin"],
        "tags": konten["tags"],
        "link": gabung.get("link") or "",
    }


def _ada_berkas(con, konten_id: int, platform: str) -> bool:
    sql = "SELECT 1 FROM berkas WHERE konten_id = ? AND (platform IS NULL OR platform = ?)"
    return con.execute(sql, (konten_id, platform)).fetchone() is not None


def _jumlah_hashtag(isi: dict) -> int:
    """Caption dan tags; jangkar di dalam tautan bukan hashtag."""
    return len(HASHTAG.findall(TAUTAN.sub(" ", f"{isi['caption']} {isi['tags']}")))


def _kurang_terjadwal(aturan: dict, isi: dict, ada_berkas: bool) -> list:
    syarat = aturan["syarat"]
    kurang = []
    if syarat["berkas"] and not ada_berkas:
        kurang.append("berkas belum diunggah")
    if syarat["caption"] and not isi["caption"]:
        kurang.append("caption masih kosong")
    if syarat["pin"] and not isi["pin"]:
        kurang.append("komentar pin masih kosong")
    if _jumlah_hashtag(isi) > aturan["maks_hashtag"]:
        kurang.append(f"hashtag lebih dari {aturan['maks_hashtag']}")
    kata = [
        k for k in aturan["kata_dihindari"]
        if kata_terpakai(isi["caption"], [k]) or kata_terpakai(isi["pin"], [k])
    ]
    if kata:
        kurang.append("ada kata yang dihindari (" + ", ".join(kata) + ")")
    return kurang


def periksa(con, konten_id: int, platform: str, perubahan: dict) -> None:
    """Panggil di dalam transaksi yang sama dengan perubahannya, sebelum menulis."""
    status = perubahan.get("status")
    if status not in (TERJADWAL, SUDAH_TAYANG):
        return
    sql = "SELECT status, caption, pin, link FROM tayang WHERE konten_id = ? AND platform = ?"
    baris = con.execute(sql, (konten_id, platform)).fetchone()
    lama = dict(baris) if baris else {}
    if lama.get("status") == status:
        return
    aturan = layanan_aturan.baca(con, "jadwal")
    isi = _sesudah(con, konten_id, lama, perubahan)
    if status == TERJADWAL:
        kurang = _kurang_terjadwal(aturan, isi, _ada_berkas(con, konten_id, platform))
    else:
        kurang = ["link tayang belum diisi"] if aturan["syarat"]["link"] and not isi["link"] else []
    if kurang:
        raise Galat(400, f"Belum bisa ditandai {status}: " + "; ".join(kurang) + ".")
