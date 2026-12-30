"""Pemeriksa masukan. Tiap pemeriksa: (nama_kolom, nilai) -> nilai bersih, atau Galat 400."""

import math
import re
from datetime import date
from urllib.parse import urlsplit

from .galat import Galat

PLATFORM = ("ig", "tt", "yt")
BENTUK = ("reels", "feed", "soal")
STATUS = ("Draf", "Terjadwal", "Sudah tayang")
ANGKA_MAKS = 10**12
SURROGATE = range(0xD800, 0xE000)


def _galat(nama: str, pesan: str) -> Galat:
    return Galat(400, f"{nama}: {pesan}")


def teks(maks: int, wajib: bool = False):
    def periksa(nama, nilai):
        if not isinstance(nilai, str):
            raise _galat(nama, "harus berupa teks.")
        bersih = nilai.replace("\r\n", "\n").strip()
        if len(bersih) > maks:
            raise _galat(nama, f"paling panjang {maks} karakter.")
        if wajib and not bersih:
            raise _galat(nama, "wajib diisi.")
        if "\x00" in bersih or any(ord(c) in SURROGATE for c in bersih):
            raise _galat(nama, "memuat karakter yang tidak sah.")
        return bersih

    return periksa


def pilihan(*opsi):
    def periksa(nama, nilai):
        if not isinstance(nilai, str) or nilai not in opsi:
            raise _galat(nama, "harus salah satu dari " + ", ".join(opsi) + ".")
        return nilai

    return periksa


def atau_null(pemeriksa):
    """None dan teks kosong berarti tidak diisi."""

    def periksa(nama, nilai):
        if nilai is None or nilai == "":
            return None
        bersih = pemeriksa(nama, nilai)
        return None if bersih == "" else bersih

    return periksa


def tanggal(nama, nilai):
    if isinstance(nilai, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", nilai):
        try:
            return date.fromisoformat(nilai).isoformat()
        except ValueError:
            pass
    raise _galat(nama, "tanggal harus berbentuk YYYY-MM-DD.")


def jam(nama, nilai):
    if isinstance(nilai, str) and re.fullmatch(r"([01][0-9]|2[0-3])\.[0-5][0-9]", nilai):
        return nilai
    raise _galat(nama, "jam harus berbentuk HH.MM.")


def bulat(minimum: int = 0, maks: int = ANGKA_MAKS):
    def periksa(nama, nilai):
        if type(nilai) is not int or not minimum <= nilai <= maks:
            raise _galat(nama, f"harus bilangan bulat {minimum} sampai {maks}.")
        return nilai

    return periksa


def desimal(minimum: float, maks: float):
    def periksa(nama, nilai):
        if type(nilai) not in (int, float) or not minimum <= nilai <= maks or not math.isfinite(nilai):
            raise _galat(nama, f"harus angka {minimum} sampai {maks}.")
        return nilai

    return periksa


def boolean(nama, nilai):
    if type(nilai) is not bool:
        raise _galat(nama, "harus true atau false.")
    return nilai


def tautan(nama, nilai):
    bersih = teks(2000)(nama, nilai)
    if not bersih:
        return ""
    try:
        bagian = urlsplit(bersih)
    except ValueError:
        raise _galat(nama, "tautan tidak sah.") from None
    if bagian.scheme not in ("http", "https") or not bagian.netloc or any(c.isspace() for c in bersih):
        raise _galat(nama, "tautan harus diawali http:// atau https://.")
    return bersih


def daftar(pemeriksa, maks: int, minimum: int = 0):
    def periksa(nama, nilai):
        if not isinstance(nilai, list) or not minimum <= len(nilai) <= maks:
            raise _galat(nama, f"harus daftar berisi {minimum} sampai {maks} butir.")
        return [pemeriksa(nama, butir) for butir in nilai]

    return periksa


def objek(spek: dict, wajib: tuple = ()):
    def periksa(nama, nilai):
        if not isinstance(nilai, dict):
            raise _galat(nama, "harus berupa objek.")
        return bersihkan(nilai, spek, wajib)

    return periksa


def bersihkan(data, spek: dict, wajib: tuple = ()) -> dict:
    """Dict baru berisi kolom yang dikirim saja. Kolom tak dikenal ditolak."""
    if not isinstance(data, dict):
        raise Galat(400, "Isi permintaan harus berupa objek JSON.")
    asing = sorted(str(k)[:40] for k in data if k not in spek)
    if asing:
        raise Galat(400, "Kolom tidak dikenal: " + ", ".join(asing) + ".")
    kurang = [k for k in wajib if k not in data]
    if kurang:
        raise Galat(400, "Kolom wajib belum diisi: " + ", ".join(kurang) + ".")
    return {k: spek[k](k, v) for k, v in data.items()}
