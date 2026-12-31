"""Berkas rahasia di folder data: ditulis atomik dan hanya bisa dibaca pemiliknya (0600)."""

import json
import os
import secrets
from pathlib import Path


def tulis_json(jalur: Path, isi: dict) -> None:
    """Berkasnya tidak pernah sempat terbuka untuk pengguna lain."""
    sementara = jalur.parent / f".tmp-{secrets.token_hex(8)}"
    nomor = os.open(sementara, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(nomor, "w", encoding="utf-8") as berkas:
            os.fchmod(berkas.fileno(), 0o600)
            json.dump(isi, berkas)
            berkas.flush()
            os.fsync(berkas.fileno())
        os.replace(sementara, jalur)
    finally:
        sementara.unlink(missing_ok=True)
