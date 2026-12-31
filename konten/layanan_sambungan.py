"""Daftar sambungan: menjalankan satu tarikan, mencatat hasilnya, dan memberi statusnya.
Tarikan tidak pernah melempar galat ke pemanggil."""

import sys
import threading
import traceback

from . import db, sambung_analitik, sambung_instagram, sambung_meta, sambung_r2, sambung_tiktok, sambung_youtube
from . import sambungan_status, sambungan_tampil
from .galat import Galat, GalatLayanan
from .kunci_env import ADA

# Urutan tarikan berkala: R2 terakhir karena bisa lama.
TARIKAN = {
    "youtube": sambung_youtube.ambil,
    "analitik": sambung_analitik.ambil,  # sesudah YouTube, yang membuat kontennya
    "instagram": sambung_instagram.ambil,
    "tiktok": sambung_tiktok.ambil,  # sesudah Instagram, yang caption-nya utuh
    "meta": sambung_meta.ambil,
    "r2": sambung_r2.ambil,
}
TUNGGU_DETIK = 20


def catat_galat(kejadian: BaseException) -> None:
    """Jenis dan letaknya saja; pesan galat bisa memuat isi permintaan."""
    jejak = "".join(traceback.format_tb(kejadian.__traceback__))
    print(f"Galat sambungan {type(kejadian).__name__}:\n{jejak}", file=sys.stderr, flush=True)


class LayananSambungan:
    def __init__(self, konteks, isian: dict):
        """isian: hasil kunci_env.dari_env."""
        self.konteks = konteks
        self._isian = dict(isian)
        self._giliran = {nama: threading.Lock() for nama in TARIKAN}

    def siapkan(self) -> None:
        with db.sambungan(self.konteks.jalur_db) as con:
            sambungan_status.tandai_belum_teruji(con)

    def terpasang(self) -> tuple[str, ...]:
        return tuple(n for n in TARIKAN if n in self._isian and self._isian[n].keadaan == ADA)

    def jalankan(self, nama: str) -> None:
        """Satu tarikan penuh. Tarikan layanan yang sama bergantian, tidak bersamaan."""
        if nama not in self.terpasang():
            return
        with self._giliran[nama]:
            try:
                self._tarik(nama)
            except Exception as kejadian:  # satu galat tidak boleh mematikan pemanggilnya
                catat_galat(kejadian)
                self._catat(sambungan_status.gagal, nama, "dalam")

    def _tarik(self, nama: str) -> None:
        def lapor(identitas: str) -> None:
            self._catat(sambungan_status.tersambung, nama, identitas)

        try:
            hasil = TARIKAN[nama](self.konteks, self._isian[nama].nilai, lapor)
        except GalatLayanan as kejadian:
            self._catat(sambungan_status.gagal, nama, kejadian.kode)
        else:
            self._catat(sambungan_status.berhasil, nama, hasil)

    def _catat(self, fungsi, nama: str, isi) -> None:
        with db.sambungan(self.konteks.jalur_db) as con:
            fungsi(con, nama, isi)

    def ambil_sekarang(self, nama: str, tunggu: float = TUNGGU_DETIK) -> None:
        """Tunggu sebentar; tarikan yang lama diteruskan di latar belakang."""
        if nama not in self.terpasang():
            raise Galat(409, "Kunci layanan ini belum terpasang di server.")
        if self._giliran[nama].locked():
            return
        utas = threading.Thread(target=self.jalankan, args=(nama,), daemon=True)
        utas.start()
        utas.join(tunggu)

    def tampil(self, con) -> dict:
        baris = sambungan_status.baca(con)
        return {"sambungan": {
            nama: sambungan_tampil.satu(
                nama, self._isian.get(nama), baris.get(nama, {}),
                nama in self._giliran and self._giliran[nama].locked())
            for nama in sambungan_tampil.URUTAN
        }}

    def tersambung(self, con) -> dict[str, bool]:
        """Untuk /api/semua: hanya boolean."""
        baris = sambungan_status.baca(con)
        return {
            nama: sambungan_tampil.status(self._isian.get(nama), baris.get(nama, {})) == "tersambung"
            for nama in sambungan_tampil.URUTAN
        }

    def pulihkan_berkas(self, nama: str, ukuran: int) -> bool:
        if "r2" not in self.terpasang():
            return False
        return sambung_r2.pulihkan(self.konteks, self._isian["r2"].nilai, nama, ukuran)
