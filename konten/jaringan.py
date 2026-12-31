"""Satu-satunya pemanggil layanan luar: HTTPS ke host yang tetap, tanpa mengikuti pengalihan,
dengan batas waktu dan batas ukuran jawaban. URL tidak pernah masuk pesan galat."""

import http.client
import json
import re
import time
from dataclasses import dataclass
from urllib.parse import quote

from .galat import GalatLayanan

HOST_TETAP = frozenset(("graph.instagram.com", "graph.facebook.com", "youtube.googleapis.com",
                        "open.tiktokapis.com", "oauth2.googleapis.com", "youtubeanalytics.googleapis.com"))
POLA_HOST_R2 = re.compile(r"[0-9a-f]{32}\.r2\.cloudflarestorage\.com")
TIMEOUT_DETIK = 20
TOTAL_DETIK = 60
BATAS_JAWABAN = 2 * 1024 * 1024
BLOK = 64 * 1024


@dataclass(frozen=True, repr=False)
class Jawaban:
    status: int
    isi: bytes

    def objek(self) -> dict:
        """Isi sebagai objek JSON; selain itu dianggap jawaban rusak."""
        try:
            hasil = json.loads(self.isi.decode("utf-8"))
        except (ValueError, RecursionError):
            raise GalatLayanan("jawaban") from None
        if not isinstance(hasil, dict):
            raise GalatLayanan("jawaban")
        return hasil


def kode_http(status: int) -> str:
    """Kode galat untuk status yang bukan 2xx, bila layanannya tidak memberi keterangan lain."""
    tetap = {400: "permintaan", 401: "ditolak", 403: "izin", 404: "tidak_ketemu", 429: "kuota"}
    return tetap.get(status, "jaringan" if status >= 500 else "jawaban")


def susun_query(query) -> str:
    """Pengodean yang sama dengan bentuk kanonik SigV4."""
    pasangan = sorted((quote(k, safe="-_.~"), quote(v, safe="-_.~")) for k, v in query)
    return "&".join(f"{k}={v}" for k, v in pasangan)


def _https(host: str, timeout: float):
    return http.client.HTTPSConnection(host, timeout=timeout)


class Jaringan:
    def __init__(self, sambungkan=_https, total_detik: float = TOTAL_DETIK):
        """sambungkan(host, timeout) diganti di tes supaya menuju server tiruan."""
        self._sambungkan = sambungkan
        self._total_detik = total_detik

    def minta(self, metode: str, host: str, jalur: str, *, query=(), header=None, badan=None,
              ke=None, batas: int = BATAS_JAWABAN, timeout: float = TIMEOUT_DETIK) -> Jawaban:
        """ke: berkas tujuan untuk jawaban 2xx (dialirkan, tidak ditampung)."""
        if host not in HOST_TETAP and not POLA_HOST_R2.fullmatch(host):
            raise GalatLayanan("dalam")
        kueri = susun_query(query)
        sasaran = jalur + ("?" + kueri if kueri else "")
        try:
            sambungan = self._sambungkan(host, timeout)
            try:
                sambungan.request(metode, sasaran, body=badan, headers=dict(header or {}))
                return self._terima(sambungan.getresponse(), ke, batas)
            finally:
                sambungan.close()
        except (OSError, http.client.HTTPException, ValueError):
            raise GalatLayanan("jaringan") from None

    def _terima(self, balasan, ke, batas: int) -> Jawaban:
        with balasan:
            if 300 <= balasan.status < 400:
                raise GalatLayanan("pengalihan")
            if ke is not None and balasan.status < 300:
                _alirkan(balasan, ke.write, batas)
                return Jawaban(balasan.status, b"")
            potongan = []
            _alirkan(balasan, potongan.append, batas, time.monotonic() + self._total_detik)
            return Jawaban(balasan.status, b"".join(potongan))


def _alirkan(balasan, tulis, batas: int, tenggat: float | None = None) -> None:
    jumlah = 0
    while data := balasan.read1(BLOK):
        jumlah += len(data)
        if jumlah > batas:
            raise GalatLayanan("jawaban")
        if tenggat is not None and time.monotonic() > tenggat:
            raise GalatLayanan("jaringan")
        tulis(data)
    if balasan.length:  # sambungan putus sebelum Content-Length terpenuhi
        raise GalatLayanan("jawaban")
