"""Satu utas latar: tarik semua sambungan tiap 6 jam, dan salin ke R2 segera sesudah unggah."""

import threading
import time

from .layanan_sambungan import catat_galat

SELANG_DETIK = 6 * 60 * 60
TUNDA_AWAL_DETIK = 5


class TugasLatar:
    def __init__(self, layanan, selang: float = SELANG_DETIK, tunda_awal: float = TUNDA_AWAL_DETIK):
        self._layanan = layanan
        self._selang = selang
        self._tunda_awal = tunda_awal
        self._bangun = threading.Event()
        self._unggahan = threading.Event()
        self._utas = threading.Thread(target=self._jalan, name="tugas-latar", daemon=True)

    def mulai(self) -> None:
        self._utas.start()

    def minta_r2(self) -> None:
        self._unggahan.set()
        self._bangun.set()

    def berhenti(self, tunggu: float = 10) -> None:
        self._layanan.konteks.berhenti.set()
        self._bangun.set()
        if self._utas.is_alive():
            self._utas.join(tunggu)

    @property
    def hidup(self) -> bool:
        return self._utas.is_alive()

    def _jalan(self) -> None:
        berikutnya = time.monotonic() + self._tunda_awal
        while True:
            self._bangun.wait(max(0.0, berikutnya - time.monotonic()))
            self._bangun.clear()
            if self._layanan.konteks.berhenti.is_set():
                return
            if time.monotonic() >= berikutnya:
                self._unggahan.clear()
                self._jalankan(*self._layanan.terpasang())
                berikutnya = time.monotonic() + self._selang
            elif self._unggahan.is_set():
                self._unggahan.clear()
                self._jalankan("r2")

    def _jalankan(self, *daftar: str) -> None:
        for nama in daftar:
            if self._layanan.konteks.berhenti.is_set():
                return
            try:
                self._layanan.jalankan(nama)
            except Exception as kejadian:  # mis. basis data terkunci saat mencatat
                catat_galat(kejadian)
