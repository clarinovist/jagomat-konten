"""YouTube Data API v3 dengan kunci API: pengikut, tayangan, suka, dan komentar.
tonton dan subs perlu OAuth, jadi tetap diisi manual."""

import re
from urllib.parse import parse_qs, urlsplit

from . import db, layanan_insight, sasaran
from .galat import GalatLayanan
from .jaringan import kode_http
from .konteks_sambungan import Konteks, Tarikan, bilangan, daftar_objek, nama_publik

HOST = "youtube.googleapis.com"
PER_PANGGILAN = 50
POLA_ID = re.compile(r"[A-Za-z0-9_-]{11}")
KOLOM = {"viewCount": "view", "likeCount": "like", "commentCount": "komen"}
ALASAN = {
    **dict.fromkeys(("keyInvalid", "API_KEY_INVALID"), "ditolak"),
    **dict.fromkeys(("quotaExceeded", "rateLimitExceeded", "dailyLimitExceeded"), "kuota"),
    **dict.fromkeys(("accessNotConfigured", "forbidden", "API_KEY_SERVICE_BLOCKED",
                     "API_KEY_IP_ADDRESS_BLOCKED", "API_KEY_HTTP_REFERRER_BLOCKED"), "izin"),
}


def id_video(link: str) -> str | None:
    """ID video dari link YouTube; link-nya sendiri tidak pernah dipanggil."""
    try:
        bagian = urlsplit(link)
    except ValueError:
        return None
    host = (bagian.hostname or "").removeprefix("www.").removeprefix("m.")
    potongan = [p for p in bagian.path.split("/") if p]
    calon = None
    if host == "youtu.be" and potongan:
        calon = potongan[0]
    elif host == "youtube.com" and potongan[:1] == ["watch"]:
        calon = parse_qs(bagian.query).get("v", [None])[0]
    elif host == "youtube.com" and len(potongan) > 1 and potongan[0] in ("shorts", "live", "embed"):
        calon = potongan[1]
    return calon if calon and POLA_ID.fullmatch(calon) else None


def _kode(jawaban) -> str:
    """Google menaruh sebabnya di error.errors[].reason atau error.details[].reason."""
    try:
        galat = jawaban.objek()["error"]
        for butir in daftar_objek(galat.get("details")) + daftar_objek(galat.get("errors")):
            if kode := ALASAN.get(butir.get("reason")):
                return kode
    except (GalatLayanan, KeyError, TypeError, AttributeError):
        pass
    return kode_http(jawaban.status)


def _minta(k: Konteks, kunci, jalur: str, query) -> list[dict]:
    """Daftar items. Kunci dikirim lewat header, tidak lewat URL."""
    jawaban = k.jaringan.minta("GET", HOST, f"/youtube/v3/{jalur}", query=query,
                               header={"x-goog-api-key": kunci.kunci})
    if jawaban.status != 200:
        raise GalatLayanan(_kode(jawaban))
    return daftar_objek(jawaban.objek().get("items"))


def _kanal(k: Konteks, kunci) -> tuple[str, int | None]:
    """(judul kanal, pelanggan atau None bila disembunyikan)."""
    saring = ("forHandle" if kunci.kanal.startswith("@") else "id", kunci.kanal)
    items = _minta(k, kunci, "channels", (("part", "snippet,statistics"), saring))
    if not items:
        raise GalatLayanan("tidak_ketemu")
    angka = items[0].get("statistics") or {}
    judul = nama_publik((items[0].get("snippet") or {}).get("title"))
    tersembunyi = angka.get("hiddenSubscriberCount") is True
    return judul, None if tersembunyi else bilangan(angka.get("subscriberCount"))


def _catat_video(k: Konteks, butir: dict, tujuan: dict) -> None:
    angka = butir.get("statistics") or {}
    nilai = {kita: bilangan(angka.get(asal)) for asal, kita in KOLOM.items()}
    with db.sambungan(k.jalur_db) as con:
        for konten_id in tujuan.get(butir.get("id"), ()):
            layanan_insight.gabung_konten(con, konten_id, "yt", nilai)


def _video(k: Konteks, kunci) -> str:
    """Kembalikan kode galat terakhir bila sebagian gagal."""
    tujuan = sasaran.sasaran(k.jalur_db, "yt", id_video)
    daftar, galat = sorted(tujuan), ""
    for awal in range(0, len(daftar), PER_PANGGILAN):
        gugus = ",".join(daftar[awal:awal + PER_PANGGILAN])
        try:
            items = _minta(k, kunci, "videos", (("part", "statistics"), ("id", gugus)))
        except GalatLayanan as kejadian:
            if kejadian.kode in ("ditolak", "izin", "kuota"):
                raise
            galat = kejadian.kode
            continue
        for butir in items:
            _catat_video(k, butir, tujuan)
    return galat


def ambil(k: Konteks, kunci, lapor) -> Tarikan:
    judul, pelanggan = _kanal(k, kunci)
    lapor(judul)
    sasaran.catat_pengikut(k.jalur_db, "yt", pelanggan)
    return Tarikan(identitas=judul, galat=_video(k, kunci))
