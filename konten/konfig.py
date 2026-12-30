"""Pengaturan server dari lingkungan (KONTEN_*)."""

from dataclasses import dataclass
from pathlib import Path

from .galat import Galat

AKAR = Path(__file__).resolve().parent.parent
PORT_BAWAAN = 8790
BATAS_UNGGAH_BAWAAN = 500 * 1024 * 1024


@dataclass(frozen=True)
class Konfig:
    data: Path = AKAR / "data"
    statis: Path = AKAR / "statis"
    host: str = "127.0.0.1"
    port: int = PORT_BAWAAN
    https: bool = False
    proxy: bool = False
    batas_unggah: int = BATAS_UNGGAH_BAWAAN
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


def dari_env(env) -> Konfig:
    return Konfig(
        data=Path(env.get("KONTEN_DATA") or AKAR / "data").expanduser().resolve(),
        host=env.get("KONTEN_HOST") or "127.0.0.1",
        port=_port(env.get("KONTEN_PORT") or str(PORT_BAWAAN)),
        https=env.get("KONTEN_HTTPS") == "1",
        proxy=env.get("KONTEN_PROXY") == "1",
    )
