"""Penyimpanan berkas di disk, sumber utama. R2 hanya salinan (lihat sambung_r2)."""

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

    def pulihkan(self, kunci: str, ukuran: int, tulis) -> None:
        """Isi lagi berkas yang hilang. tulis(berkas) mengisinya; ukuran yang salah ditolak."""
        sementara = self._akar / f".tmp-{secrets.token_hex(16)}"
        try:
            with open(sementara, "xb") as berkas:
                tulis(berkas)
                berkas.flush()
                os.fsync(berkas.fileno())
            if sementara.stat().st_size != ukuran:
                raise ValueError("ukuran berkas tidak cocok")
            os.replace(sementara, self._jalur(kunci))
        finally:
            sementara.unlink(missing_ok=True)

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
