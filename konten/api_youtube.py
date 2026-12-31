"""Panggilan YouTube Data API v3 dengan kunci API: kanal, daftar unggahan, dan video."""

import re

from .galat import GalatLayanan
from .jaringan import kode_http
from .konteks_sambungan import Konteks, daftar_objek

HOST = "youtube.googleapis.com"
PER_PANGGILAN = 50
MAKS_HALAMAN = 40  # 2.000 unggahan terbaru
POLA_ID = re.compile(r"[A-Za-z0-9_-]{11}")
POLA_DAFTAR = re.compile(r"[A-Za-z0-9_-]{10,64}")
KOLOM_VIDEO = ("items(id,snippet(title,publishedAt,liveBroadcastContent),status(privacyStatus),"
               "statistics(viewCount,likeCount,commentCount))")
ALASAN = {
    **dict.fromkeys(("keyInvalid", "API_KEY_INVALID"), "ditolak"),
    **dict.fromkeys(("quotaExceeded", "rateLimitExceeded", "dailyLimitExceeded"), "kuota"),
    **dict.fromkeys(("accessNotConfigured", "forbidden", "API_KEY_SERVICE_BLOCKED",
                     "API_KEY_IP_ADDRESS_BLOCKED", "API_KEY_HTTP_REFERRER_BLOCKED"), "izin"),
}
HENTIKAN = ("ditolak", "izin", "kuota")  # panggilan berikutnya pasti gagal juga


def kode_galat(jawaban) -> str:
    """Google menaruh sebabnya di error.errors[].reason atau error.details[].reason."""
    try:
        galat = jawaban.objek()["error"]
        for butir in daftar_objek(galat.get("details")) + daftar_objek(galat.get("errors")):
            if kode := ALASAN.get(butir.get("reason")):
                return kode
    except (GalatLayanan, KeyError, TypeError, AttributeError):
        pass
    return kode_http(jawaban.status)


def _minta(k: Konteks, kunci, jalur: str, query) -> dict:
    """Kunci dikirim lewat header, tidak lewat URL."""
    jawaban = k.jaringan.minta("GET", HOST, f"/youtube/v3/{jalur}", query=query,
                               header={"x-goog-api-key": kunci.kunci})
    if jawaban.status != 200:
        raise GalatLayanan(kode_galat(jawaban))
    return jawaban.objek()


def kanal(k: Konteks, kunci) -> dict:
    saring = ("forHandle" if kunci.kanal.startswith("@") else "id", kunci.kanal)
    isi = _minta(k, kunci, "channels", (("part", "snippet,statistics,contentDetails"), saring))
    items = daftar_objek(isi.get("items"))
    if not items:
        raise GalatLayanan("tidak_ketemu")
    return items[0]


def _id_unggahan(isi: dict) -> list[str]:
    calon = [(b.get("contentDetails") or {}).get("videoId") for b in daftar_objek(isi.get("items"))]
    return [c for c in calon if isinstance(c, str) and POLA_ID.fullmatch(c)]


def unggahan(k: Konteks, kunci, daftar) -> tuple[list[str], str]:
    """(ID video di daftar unggahan kanal, kode galat bila daftarnya tidak lengkap)."""
    if not isinstance(daftar, str) or not POLA_DAFTAR.fullmatch(daftar):
        return [], ""
    hasil: dict[str, None] = {}
    token, terpakai = "", set()
    while token not in terpakai and len(terpakai) < MAKS_HALAMAN and not k.berhenti.is_set():
        terpakai.add(token)
        halaman = (("pageToken", token),) if token else ()
        try:
            isi = _minta(k, kunci, "playlistItems", (
                ("part", "contentDetails"), ("playlistId", daftar), ("maxResults", str(PER_PANGGILAN)), *halaman))
        except GalatLayanan as kejadian:
            if kejadian.kode in HENTIKAN:
                raise
            kosong = kejadian.kode == "tidak_ketemu"  # kanal tanpa video tidak punya daftar unggahan
            return list(hasil), "" if kosong else kejadian.kode
        hasil.update(dict.fromkeys(_id_unggahan(isi)))
        token = isi.get("nextPageToken")
        if not isinstance(token, str) or not token:
            break
    return list(hasil), ""


def video(k: Konteks, kunci, daftar_id: list[str]) -> tuple[list[dict], str]:
    """(butir video, kode galat terakhir bila sebagian gagal)."""
    hasil, galat = [], ""
    for awal in range(0, len(daftar_id), PER_PANGGILAN):
        gugus = ",".join(daftar_id[awal:awal + PER_PANGGILAN])
        try:
            isi = _minta(k, kunci, "videos", (
                ("part", "snippet,statistics,status"), ("fields", KOLOM_VIDEO), ("id", gugus)))
        except GalatLayanan as kejadian:
            if kejadian.kode in HENTIKAN:
                raise
            galat = kejadian.kode
            continue
        hasil = [*hasil, *daftar_objek(isi.get("items"))]
    return hasil, galat
