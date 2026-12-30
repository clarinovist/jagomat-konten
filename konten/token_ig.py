"""Token Instagram hasil perpanjangan (data/token-instagram.json, 0600). Token environment
hanya berlaku 60 hari, jadi penggantinya harus disimpan. Berkas ini tidak disalin ke R2."""

import hashlib
import json
import os
import re
import secrets
from dataclasses import asdict, dataclass
from pathlib import Path

from .kunci_env import HURUF_TOKEN

NAMA = "token-instagram.json"
POLA_TOKEN = re.compile(HURUF_TOKEN + "{20,1000}")


@dataclass(frozen=True, repr=False)
class Token:
    asal: str  # sha256 token environment yang menurunkan token ini
    token: str
    diperbarui: int
    habis: int | None = None

    def __repr__(self) -> str:
        return "<Token tersamar>"


def _asal(token_env: str) -> str:
    return hashlib.sha256(token_env.encode("utf-8")).hexdigest()


def _baca(jalur: Path) -> Token | None:
    try:
        isi = json.loads(jalur.read_text("utf-8"))
        token = Token(**isi)
        sah = (POLA_TOKEN.fullmatch(token.token) and type(token.diperbarui) is int
               and (token.habis is None or type(token.habis) is int))
        return token if sah else None
    except (OSError, ValueError, TypeError, RecursionError):
        return None


def simpan(dir_data: Path, token: Token) -> None:
    """Tulis atomik; berkasnya tidak pernah sempat terbuka untuk pengguna lain."""
    sementara = dir_data / f".tmp-{secrets.token_hex(8)}"
    nomor = os.open(sementara, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(nomor, "w", encoding="utf-8") as berkas:
            os.fchmod(berkas.fileno(), 0o600)
            json.dump(asdict(token), berkas)
            berkas.flush()
            os.fsync(berkas.fileno())
        os.replace(sementara, dir_data / NAMA)
    finally:
        sementara.unlink(missing_ok=True)


def muat(dir_data: Path, token_env: str, kini: int) -> Token:
    """Simpanan dipakai hanya bila berasal dari token environment yang sama."""
    lama = _baca(dir_data / NAMA)
    if lama and lama.asal == _asal(token_env):
        return lama
    baru = Token(_asal(token_env), token_env, kini)
    simpan(dir_data, baru)
    return baru
