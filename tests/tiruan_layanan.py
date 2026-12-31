"""Jawaban tiruan YouTube, Instagram, TikTok, dan Meta dengan bentuk seperti dokumentasinya."""

import json
import time

from konten import waktu

YT = "youtube.googleapis.com"
YA = "youtubeanalytics.googleapis.com"
YA_TOKEN = "oauth2.googleapis.com"
IG = "graph.instagram.com"
META = "graph.facebook.com"
VIDEO = "vidUJI00001"
UNGGAHAN = "UU" + "a" * 22
KODE_IG = "KODEuji001"
TT = "open.tiktokapis.com"
TT_TOKEN = "/v2/oauth/token/"
TT_AKUN = "/v2/user/info/?fields=display_name,follower_count"
TT_DAFTAR = ("/v2/video/list/?fields=id,create_time,title,video_description,share_url,"
             "view_count,like_count,comment_count,share_count")
VIDEO_TT = "7400000000000000001"
TT_OK = {"code": "ok", "message": ""}


def pasang_youtube(tiruan, angka=None, pelanggan="1230") -> None:
    angka = angka or {"viewCount": "900", "likeCount": "40", "commentCount": "3"}
    kanal = {"items": [{"id": "UC" + "a" * 22, "snippet": {"title": "Kanal Uji"},
                        "statistics": {"subscriberCount": pelanggan, "hiddenSubscriberCount": False}}]}
    tiruan.pasang(YT, "/youtube/v3/channels", kanal)
    tiruan.pasang(YT, "/youtube/v3/videos", lambda p: {
        "items": [{"id": v, "statistics": angka} for v in p.query["id"].split(",")]})


def butir_video(kode: str, terbit="2026-01-05T03:30:00Z", judul="Video uji", privasi="public",
                siaran="none", view="900") -> dict:
    return {"id": kode, "snippet": {"title": judul, "publishedAt": terbit, "liveBroadcastContent": siaran},
            "status": {"privacyStatus": privasi}, "statistics": {"viewCount": view, "likeCount": "40"}}


def pasang_kanal(tiruan, *halaman: list) -> None:
    """Tiap halaman = daftar butir_video, urut seperti daftar unggahan kanal."""
    pasang_youtube(tiruan)
    kanal = {**tiruan.rute[(YT, "/youtube/v3/channels")]["items"][0],
             "contentDetails": {"relatedPlaylists": {"uploads": UNGGAHAN}}}
    tiruan.pasang(YT, "/youtube/v3/channels", {"items": [kanal]})
    semua = {b["id"]: b for isi in halaman for b in isi}

    def daftar(panggilan):
        nomor = int(panggilan.query.get("pageToken", 0))
        lanjut = {"nextPageToken": str(nomor + 1)} if nomor + 1 < len(halaman) else {}
        return {"items": [{"contentDetails": {"videoId": b["id"]}} for b in halaman[nomor]], **lanjut}

    tiruan.pasang(YT, "/youtube/v3/playlistItems", daftar)
    tiruan.pasang(YT, "/youtube/v3/videos", lambda p: {
        "items": [semua[v] for v in p.query["id"].split(",") if v in semua]})


def laporan(tonton=48.26, subs=3, views=900) -> dict:
    kolom = ("views", "averageViewPercentage", "subscribersGained")
    return {"columnHeaders": [{"name": n} for n in kolom], "rows": [[views, tonton, subs]]}


def pasang_analitik(tiruan, jawaban=None) -> None:
    tiruan.pasang(YA_TOKEN, "/token", {"access_token": "ya29.UJI-palsu-akses-0001", "expires_in": 3599})
    if (YT, "/youtube/v3/channels") not in tiruan.rute:
        pasang_youtube(tiruan)
    tiruan.pasang(YA, "/v2/reports", jawaban or laporan())


def metrik(**nilai) -> dict:
    return {"data": [{"name": n, "period": "lifetime", "values": [{"value": v}]} for n, v in nilai.items()]}


def pasang_instagram(tiruan, pengikut=321) -> None:
    profil = {"user_id": "17800000000001", "username": "akunuji", "followers_count": pengikut}
    tiruan.pasang(IG, "/v27.0/me", profil)
    media = {"data": [{"id": "1790001", "shortcode": KODE_IG, "timestamp": cap_graph()}]}
    tiruan.pasang(IG, "/v27.0/17800000000001/media", media)
    tiruan.pasang(IG, "/v27.0/1790001/insights",
                  metrik(reach=500, views=800, likes=30, comments=2, saved=7, shares=4))
    tiruan.pasang(IG, "/v27.0/17800000000001/stories", {"data": []})


def pasang_instagram_terpadu(tiruan) -> None:
    """Jawaban yang sama di host Facebook; akunnya dicari lewat akun yang ditugaskan."""
    pasang_instagram(tiruan)
    for (host, jalur), jawaban in tuple(tiruan.rute.items()):
        if host == IG and jalur != "/v27.0/me":
            tiruan.pasang(META, jalur, jawaban)
    tiruan.pasang(META, "/v27.0/me/assigned_instagram_accounts", {"data": [
        {"id": "17800000000001", "username": "akunuji"}]})
    tiruan.pasang(META, "/v27.0/17800000000001",
                  {"id": "17800000000001", "username": "akunuji", "followers_count": 321})


def cap_graph() -> str:
    """Bentuk timestamp Graph API, untuk saat ini."""
    return waktu.sekarang().strftime("%Y-%m-%dT%H:%M:%S%z")


def pasang_meta(tiruan, baris=None) -> None:
    baris = [{"spend": "15000.50", "impressions": "2000", "reach": "1500", "clicks": "25",
              "account_currency": "IDR"}] if baris is None else baris
    tiruan.pasang(META, "/v27.0/act_1234567", {"name": "Akun Iklan Uji", "currency": "IDR"})
    tiruan.pasang(META, "/v27.0/act_1234567/insights", {"data": baris})


def butir_tiktok(nomor: str = VIDEO_TT, hari: float = 0, caption: str = "Video uji TikTok", jenis="video",
                 view: int = 1200) -> dict:
    """hari = berapa hari yang lalu terbitnya."""
    return {"id": nomor, "create_time": int(time.time() - hari * 86400), "title": caption,
            "video_description": caption, "view_count": view, "like_count": 50, "comment_count": 6,
            "share_count": 7, "share_url": f"https://www.tiktok.com/@akuntt/{jenis}/{nomor}?utm_source=x"}


def pasang_tiktok(tiruan, *halaman: list, pengikut=654) -> None:
    """Tiap halaman = daftar butir_tiktok; penandanya int yang mengecil, seperti cursor TikTok."""
    halaman = halaman or ([butir_tiktok()],)
    akun = {"display_name": "Akun TikTok Uji", "follower_count": pengikut}
    tiruan.pasang(TT, TT_AKUN, {"data": {"user": akun}, "error": TT_OK})

    def daftar(panggilan):
        nomor = 1000 - json.loads(panggilan.badan).get("cursor", 1000)
        data = {"videos": halaman[nomor], "cursor": 999 - nomor, "has_more": nomor + 1 < len(halaman)}
        return {"data": data, "error": TT_OK}

    tiruan.pasang(TT, TT_DAFTAR, daftar)


def pasang_semua(tiruan) -> None:
    pasang_youtube(tiruan)
    pasang_analitik(tiruan)
    pasang_instagram(tiruan)
    pasang_tiktok(tiruan)
    pasang_meta(tiruan)
