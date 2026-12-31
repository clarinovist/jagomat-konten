"""YouTube: pengikut, video kanal sebagai konten, serta tayangan, suka, dan komentarnya.
tonton dan subs perlu izin pemilik kanal, jadi diambil sambung_analitik."""

from . import api_youtube, arsip_salinan, db, layanan_insight, salinan_otomatis, sasaran
from .konteks_sambungan import Konteks, Tarikan, bilangan, nama_publik
from .video_youtube import SUMBER, id_video, postingan

KOLOM = {"viewCount": "view", "likeCount": "like", "commentCount": "komen"}


def _pelanggan(kanal: dict) -> int | None:
    """None bila disembunyikan."""
    angka = kanal.get("statistics") or {}
    return None if angka.get("hiddenSubscriberCount") is True else bilangan(angka.get("subscriberCount"))


def _sasaran(k: Konteks) -> dict:
    """Semua umur: satu panggilan memuat 50 video, jadi video lama tetap murah."""
    return sasaran.sasaran(k.jalur_db, "yt", id_video, hari=None)


def _catat_angka(k: Konteks, daftar: list[dict]) -> None:
    tujuan = _sasaran(k)
    with db.sambungan(k.jalur_db) as con:
        for butir in daftar:
            angka = butir.get("statistics") or {}
            nilai = {kita: bilangan(angka.get(asal)) for asal, kita in KOLOM.items()}
            for konten_id in tujuan.get(butir.get("id"), ()):
                layanan_insight.gabung_konten(con, konten_id, "yt", nilai)


def _video(k: Konteks, kunci, daftar_unggahan) -> str:
    """Kembalikan kode galat bila sebagian gagal; yang berhasil tetap dicatat."""
    unggahan, galat_daftar = api_youtube.unggahan(k, kunci, daftar_unggahan)
    daftar, galat_video = api_youtube.video(k, kunci, sorted({*unggahan, *_sasaran(k)}))
    milik_kanal = set(unggahan)
    calon = (postingan(b) for b in daftar if b.get("id") in milik_kanal)
    salinan_otomatis.catat_baru(k.jalur_db, SUMBER, [p for p in calon if p])
    arsip_salinan.arsipkan(k.jalur_db, SUMBER)
    _catat_angka(k, daftar)
    return galat_video or galat_daftar


def ambil(k: Konteks, kunci, lapor) -> Tarikan:
    kanal = api_youtube.kanal(k, kunci)
    judul = nama_publik((kanal.get("snippet") or {}).get("title"))
    lapor(judul)
    sasaran.catat_pengikut(k.jalur_db, "yt", _pelanggan(kanal))
    daftar = ((kanal.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    return Tarikan(identitas=judul, galat=_video(k, kunci, daftar))
