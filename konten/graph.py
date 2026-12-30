"""Panggilan baca ke Graph API (Instagram dan Meta) serta arti kode galatnya."""

from .galat import GalatLayanan
from .jaringan import kode_http

VERSI = "v27.0"
KODE_GALAT = {
    **dict.fromkeys((102, 190), "ditolak"),
    **dict.fromkeys((3, 10, *range(200, 300)), "izin"),
    **dict.fromkeys((4, 17, 32, 613, 80004), "kuota"),
    100: "permintaan",
}


def _kode(jawaban) -> str:
    try:
        nomor = jawaban.objek()["error"]["code"]
        return KODE_GALAT.get(nomor) or kode_http(jawaban.status)
    except (GalatLayanan, KeyError, TypeError):
        return kode_http(jawaban.status)


def ambil_json(jaringan, host: str, jalur: str, token: str, query=()) -> dict:
    """Hanya GET: dashboard tidak pernah mengubah apa pun di Meta."""
    jawaban = jaringan.minta("GET", host, jalur, query=(*query, ("access_token", token)))
    if jawaban.status != 200:
        raise GalatLayanan(_kode(jawaban))
    return jawaban.objek()
