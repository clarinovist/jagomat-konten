"""Pembatas percobaan sandi: paling banyak 5 gagal per 15 menit per nama dan per IP."""

import threading
import time

from .galat import Galat

MAKS_GAGAL = 5
JENDELA_DETIK = 15 * 60


class Pembatas:
    def __init__(self, maks: int = MAKS_GAGAL, jendela: float = JENDELA_DETIK, jam=time.monotonic):
        self._maks = maks
        self._jendela = jendela
        self._jam = jam
        self._kunci = threading.Lock()
        self._catatan: dict[str, tuple[float, ...]] = {}

    def ambil(self, nama: str, ip: str) -> tuple:
        """Catat percobaan sebagai gagal dulu, supaya percobaan serentak tidak lolos.
        Panggil batalkan() bila ternyata berhasil."""
        kunci = (f"nama:{nama.casefold()}", f"ip:{ip}")
        with self._kunci:
            kini = self._jam()
            self._catatan = self._segar(kini)
            if any(len(self._catatan.get(k, ())) >= self._maks for k in kunci):
                raise Galat(429, "Terlalu banyak percobaan gagal. Coba lagi dalam 15 menit.")
            for k in kunci:
                self._catatan[k] = (*self._catatan.get(k, ()), kini)
        return kunci, kini

    def batalkan(self, tiket: tuple) -> None:
        kunci, waktu = tiket
        with self._kunci:
            for k in kunci:
                sisa = list(self._catatan.get(k, ()))
                if waktu in sisa:
                    sisa.remove(waktu)
                    self._catatan[k] = tuple(sisa)

    def _segar(self, kini: float) -> dict:
        batas = kini - self._jendela
        baru = {k: tuple(w for w in v if w > batas) for k, v in self._catatan.items()}
        return {k: v for k, v in baru.items() if v}
