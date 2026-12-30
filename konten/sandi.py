"""Hash sandi dengan scrypt dan garam acak."""

import functools
import hashlib
import hmac
import secrets

from .galat import Galat

SANDI_MIN = 10
SANDI_MAKS = 200
N, R, P = 2**14, 8, 1
PANJANG = 32


def periksa_sandi_baru(nama, nilai) -> str:
    if not isinstance(nilai, str) or not SANDI_MIN <= len(nilai) <= SANDI_MAKS:
        raise Galat(400, f"{nama}: sandi harus {SANDI_MIN} sampai {SANDI_MAKS} karakter.")
    return nilai


def _turunkan(sandi: str, garam: bytes, n: int, r: int, p: int) -> bytes:
    mentah = sandi.encode("utf-8", "surrogatepass")
    return hashlib.scrypt(mentah, salt=garam, n=n, r=r, p=p, dklen=PANJANG)


def buat_hash(sandi: str) -> str:
    garam = secrets.token_bytes(16)
    turunan = _turunkan(sandi, garam, N, R, P)
    return "$".join(("scrypt", str(N), str(R), str(P), garam.hex(), turunan.hex()))


@functools.cache
def _hash_palsu() -> str:
    return buat_hash(secrets.token_urlsafe(16))


def cocok(sandi: str, tersimpan: str | None) -> bool:
    """Tanpa hash tersimpan tetap menghitung, supaya lama balasannya sama."""
    _, n, r, p, garam, turunan = (tersimpan or _hash_palsu()).split("$")
    hasil = _turunkan(sandi, bytes.fromhex(garam), int(n), int(r), int(p))
    return hmac.compare_digest(hasil, bytes.fromhex(turunan)) and tersimpan is not None
