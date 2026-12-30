"""Pengaturan server dari lingkungan (KONTEN_*)."""

from dataclasses import dataclass
from pathlib import Path

from .galat import Galat

AKAR = Path(__file__).resolve().parent.parent
PORT_BAWAAN = 8790
MB = 1024 * 1024
MAKS_GAMBAR_MB = 10
MAKS_VIDEO_MB = 50
MAKS_MB_TERTINGGI = 500


@dataclass(frozen=True)
class BatasUnggah:
    """Ukuran unggahan paling besar (byte) per jenis."""

    gambar: int = MAKS_GAMBAR_MB * MB
    video: int = MAKS_VIDEO_MB * MB

    @property
    def terbesar(self) -> int:
        return max(self.gambar, self.video)

    def untuk(self, tipe: str) -> int:
        """tipe dari isi awal berkas, mis. image/png atau video/mp4."""
        return self.video if tipe.startswith("video/") else self.gambar


@dataclass(frozen=True)
class Konfig:
    data: Path = AKAR / "data"
    statis: Path = AKAR / "statis"
    host: str = "127.0.0.1"
    port: int = PORT_BAWAAN
    https: bool = False
    proxy: bool = False
    batas_unggah: BatasUnggah = BatasUnggah()
    catat_log: bool = True

    @property
    def jalur_db(self) -> Path:
        return self.data / "konten.db"

    @property
    def dir_berkas(self) -> Path:
        return self.data / "berkas"


def _port(teks: str) -> int:
    if not teks.isdecimal() or not 0 <= int(teks) <= 65535:
        raise Galat(400, "KONTEN_PORT harus angka 0-65535.")
    return int(teks)


def _byte(env, nama: str, bawaan: int) -> int:
    teks = env.get(nama) or str(bawaan)
    if not (teks.isascii() and teks.isdecimal() and 1 <= int(teks) <= MAKS_MB_TERTINGGI):
        raise Galat(400, f"{nama} harus angka bulat 1-{MAKS_MB_TERTINGGI}.")
    return int(teks) * MB


def dari_env(env) -> Konfig:
    batas = BatasUnggah(_byte(env, "KONTEN_MAKS_GAMBAR_MB", MAKS_GAMBAR_MB),
                        _byte(env, "KONTEN_MAKS_VIDEO_MB", MAKS_VIDEO_MB))
    return Konfig(
        data=Path(env.get("KONTEN_DATA") or AKAR / "data").expanduser().resolve(),
        host=env.get("KONTEN_HOST") or "127.0.0.1",
        port=_port(env.get("KONTEN_PORT") or str(PORT_BAWAAN)),
        https=env.get("KONTEN_HTTPS") == "1",
        proxy=env.get("KONTEN_PROXY") == "1",
        batas_unggah=batas,
    )
