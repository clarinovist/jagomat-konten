"""Panggilan TikTok API (token, akun, dan daftar video) serta arti kode galatnya."""

import json
from urllib.parse import urlencode

from .galat import GalatLayanan
from .jaringan import Jawaban, kode_http

HOST = "open.tiktokapis.com"
JALUR_TOKEN = "/v2/oauth/token/"
JALUR_AKUN = "/v2/user/info/?fields=display_name,follower_count"
JALUR_VIDEO = ("/v2/video/list/?fields=id,create_time,title,video_description,share_url,"
               "view_count,like_count,comment_count,share_count")
KODE_GALAT = {
    **dict.fromkeys(("access_token_invalid", "invalid_grant", "invalid_client"), "ditolak"),
    **dict.fromkeys(("scope_not_authorized", "scope_permission_missed"), "izin"),
    "rate_limit_exceeded": "kuota",
    **dict.fromkeys(("invalid_params", "invalid_request"), "permintaan"),
}


def _galat(hasil: dict) -> str | None:
    """Endpoint token memberi error berupa teks; endpoint data berupa objek dengan code "ok".
    None bila tidak ada galat."""
    galat = hasil.get("error")
    if isinstance(galat, dict):
        kode = galat.get("code")
        return None if kode in (None, "", "ok") else str(kode)
    return galat if isinstance(galat, str) and galat else None


def _hasil(jawaban: Jawaban) -> dict:
    try:
        hasil = jawaban.objek()
    except GalatLayanan:
        raise GalatLayanan(kode_http(jawaban.status)) from None
    galat = _galat(hasil)
    if galat is not None or jawaban.status != 200:
        raise GalatLayanan(KODE_GALAT.get(galat) or kode_http(jawaban.status))
    return hasil


def _data(jawaban: Jawaban) -> dict:
    data = _hasil(jawaban).get("data")
    if not isinstance(data, dict):
        raise GalatLayanan("jawaban")
    return data


def minta_token(jaringan, isian: dict) -> dict:
    """Menukar kode izin atau menyegarkan token, tergantung isian."""
    header = {"Content-Type": "application/x-www-form-urlencoded"}
    badan = urlencode(isian).encode("ascii")
    return _hasil(jaringan.minta("POST", HOST, JALUR_TOKEN, header=header, badan=badan))


def akun(jaringan, token: str) -> dict:
    header = {"Authorization": f"Bearer {token}"}
    user = _data(jaringan.minta("GET", HOST, JALUR_AKUN, header=header)).get("user")
    if not isinstance(user, dict):
        raise GalatLayanan("jawaban")
    return user


def halaman_video(jaringan, token: str, isian: dict) -> dict:
    header = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    badan = json.dumps(isian).encode("utf-8")
    return _data(jaringan.minta("POST", HOST, JALUR_VIDEO, header=header, badan=badan))
