"""Semua sumber postingan otomatis, untuk modul yang bekerja lintas platform."""

from . import postingan_instagram, video_tiktok, video_youtube

SUMBER = {s.platform: s for s in (postingan_instagram.SUMBER, video_tiktok.SUMBER, video_youtube.SUMBER)}
PENANDA = frozenset(s.penanda for s in SUMBER.values())


def kunci_link(platform: str, link: str) -> tuple[str, str]:
    """Dua link ke postingan yang sama menghasilkan kunci yang sama."""
    return platform, SUMBER[platform].urai(link) or link
