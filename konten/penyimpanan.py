"""Penyimpanan berkas di disk. Antarmukanya (simpan, buka, hapus) sengaja kecil supaya
kelak bisa diganti R2."""

import os
import re
import secrets
from pathlib import Path


class PenyimpananLokal:
    def __init__(self, akar: Path):
        self._akar = Path(akar)

    def simpan(self, potongan) -> tuple[str, int]:
        """Alirkan potongan bytes ke berkas sementara lalu rename. Gagal = dibersihkan."""
        kunci = secrets.token_hex(16)
        sementara = self._akar / f".tmp-{kunci}"
        ukuran = 0
        try:
            with open(sementara, "xb") as berkas:
                for bagian in potongan:
                    berkas.write(bagian)
                    ukuran += len(bagian)
                berkas.flush()
                os.fsync(berkas.fileno())
            os.replace(sementara, self._jalur(kunci))
        except BaseException:
            sementara.unlink(missing_ok=True)
            raise
        return kunci, ukuran

    def buka(self, kunci: str, offset: int = 0):
        berkas = open(self._jalur(kunci), "rb")
        berkas.seek(offset)
        return berkas

    def hapus(self, kunci: str) -> None:
        self._jalur(kunci).unlink(missing_ok=True)

    def _jalur(self, kunci: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{32}", kunci):
            raise ValueError("kunci berkas tidak sah")
        return self._akar / kunci
