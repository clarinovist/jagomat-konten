"""Instagram API (baca saja): followers, postingan sebagai konten, insight-nya, dan story hari ini.
Token login terpadu (aplikasi Meta baru) memakai host Facebook; token login Instagram memakai host lama."""

import re
import time
from dataclasses import replace
from datetime import datetime

from . import arsip_salinan, db, layanan_insight, salinan_otomatis, sasaran, token_ig, waktu
from .galat import GalatLayanan
from .graph import VERSI, ambil_json
from .konteks_sambungan import Konteks, Tarikan, bilangan, daftar_objek, nama_publik
from .postingan_instagram import SUMBER, kode_butir, kode_media, postingan, waktu_wib

HOST = "graph.instagram.com"
HOST_TERPADU = "graph.facebook.com"
AWALAN_TERPADU = "EAA"  # semua token yang diterbitkan Facebook
KOLOM_PROFIL = "username,followers_count"
KOLOM_MEDIA = "id,shortcode,permalink,timestamp,media_type,media_product_type,caption"
HARI_DETIK = 24 * 60 * 60
PERPANJANG_SETELAH = 7 * HARI_DETIK
UMUR_TOKEN = 60 * HARI_DETIK
HALAMAN_MAKS = 10
PER_HALAMAN = "50"
METRIK = {"reach": "reach", "views": "view", "likes": "like", "comments": "komen",
          "saved": "simpan", "shares": "bagi"}
METRIK_STORY = {"views": "view", "replies": "balas"}
POLA_ID = re.compile(r"[0-9]{1,30}")
BERHENTI_KODE = ("ditolak", "kuota")


def _nomor(nilai) -> str | None:
    """ID dari jawaban luar diperiksa sebelum dipakai di jalur permintaan."""
    teks = str(nilai) if isinstance(nilai, (str, int)) else ""
    return teks if POLA_ID.fullmatch(teks) else None


def _tanggal_wib(nilai) -> str | None:
    saat = waktu_wib(nilai)
    return saat.date().isoformat() if saat else None


def _terpadu(token: str) -> bool:
    return token.startswith(AWALAN_TERPADU)


def _minta(k: Konteks, token: str, jalur: str, query=()) -> dict:
    return ambil_json(k.jaringan, HOST_TERPADU if _terpadu(token) else HOST, f"/{VERSI}/{jalur}", token, query)


# -- token --
def _diperbarui(k: Konteks, token: token_ig.Token, kini: int) -> token_ig.Token:
    jawab = ambil_json(k.jaringan, HOST, "/refresh_access_token", token.token,
                       (("grant_type", "ig_refresh_token"),))
    nilai, umur = jawab.get("access_token"), bilangan(jawab.get("expires_in"))
    if not isinstance(nilai, str) or not token_ig.POLA_TOKEN.fullmatch(nilai) or not umur:
        raise GalatLayanan("jawaban")
    baru = replace(token, token=nilai, diperbarui=kini, habis=kini + umur)
    token_ig.simpan(k.dir_data, baru)
    return baru


def _perpanjang(k: Konteks, token_env: str) -> tuple[str, str]:
    """(token yang dipakai, peringatan). Gagal memperpanjang tidak menghentikan tarikan."""
    kini = int(time.time())
    token = token_ig.muat(k.dir_data, token_env, kini)
    if kini - token.diperbarui <= PERPANJANG_SETELAH:
        return token.token, ""
    try:
        return _diperbarui(k, token, kini).token, ""
    except GalatLayanan:
        habis = token.habis or token.diperbarui + UMUR_TOKEN
        tanggal = datetime.fromtimestamp(habis, waktu.WIB).date().isoformat()
        return token.token, f"token_habis:{tanggal}"


# -- media --
def _media(k: Konteks, token: str, pengguna: str) -> list[dict]:
    """Postingan yang masih menerima angka. Halaman berikutnya diminta lewat penanda, bukan URL dari jawaban."""
    hasil, penanda = [], None
    batas = sasaran.batas_tanggal(sasaran.HARI_INSIGHT)
    for _ in range(HALAMAN_MAKS):
        query = (("fields", KOLOM_MEDIA), ("limit", PER_HALAMAN))
        query = (*query, ("after", penanda)) if penanda else query
        jawab = _minta(k, token, f"{pengguna}/media", query)
        daftar = daftar_objek(jawab.get("data"))
        hasil = [*hasil, *daftar]
        halaman = jawab.get("paging") or {}
        penanda = (halaman.get("cursors") or {}).get("after") if halaman.get("next") else None
        terlama = _tanggal_wib(daftar[-1].get("timestamp")) if daftar else None
        if not isinstance(penanda, str) or (terlama and terlama < batas):
            break
    return hasil


def _catat_postingan(k: Konteks, media: list[dict]) -> None:
    """Hanya yang masih menerima angka; yang lebih lama akan selalu kosong."""
    batas = sasaran.batas_tanggal(sasaran.HARI_INSIGHT)
    calon = (postingan(b) for b in media)
    salinan_otomatis.catat_baru(
        k.jalur_db, SUMBER, [p for p in calon if p and p.terbit.date().isoformat() >= batas])
    arsip_salinan.arsipkan(k.jalur_db, SUMBER)


def _nilai_metrik(jawab: dict) -> dict:
    hasil = {}
    for butir in daftar_objek(jawab.get("data")):
        daftar = daftar_objek(butir.get("values"))
        total = butir.get("total_value")
        sumber = total if isinstance(total, dict) else (daftar[-1] if daftar else {})
        angka = bilangan(sumber.get("value"))
        if isinstance(butir.get("name"), str) and angka is not None:
            hasil = {**hasil, butir["name"]: angka}
    return hasil


def _insight(k: Konteks, token: str, media_id: str, metrik) -> tuple[dict, str]:
    """(nilai, kode galat). Bila satu metrik ditolak, sisanya diminta satu per satu."""
    def minta(nama: str) -> dict:
        return _nilai_metrik(_minta(k, token, f"{media_id}/insights", (("metric", nama),)))

    try:
        return minta(",".join(metrik)), ""
    except GalatLayanan as kejadian:
        if kejadian.kode != "permintaan":
            raise
    hasil = {}
    for nama in metrik:
        try:
            hasil = {**hasil, **minta(nama)}
        except GalatLayanan as kejadian:
            if kejadian.kode != "permintaan":
                raise
    return hasil, "" if hasil else "permintaan"


def _konten(k: Konteks, token: str, pengguna: str) -> str:
    """Kembalikan kode galat terakhir bila sebagian media gagal."""
    media = _media(k, token, pengguna)
    _catat_postingan(k, media)
    tujuan = sasaran.sasaran(k.jalur_db, "ig", kode_media)
    nomor = {kode: _nomor(b.get("id")) for b in media if (kode := kode_butir(b)) in tujuan}
    galat = ""
    for kode, media_id in nomor.items():
        if not media_id:
            continue
        if k.berhenti.is_set():
            break
        try:
            angka, sebagian = _insight(k, token, media_id, METRIK)
        except GalatLayanan as kejadian:
            if kejadian.kode in BERHENTI_KODE:
                raise
            galat = kejadian.kode
            continue
        galat = sebagian or galat
        nilai = {METRIK[n]: v for n, v in angka.items() if n in METRIK}
        with db.sambungan(k.jalur_db) as con:
            for konten_id in tujuan[kode]:
                layanan_insight.gabung_konten(con, konten_id, "ig", nilai)
    return galat


# -- story --
def _story(k: Konteks, token: str, pengguna: str) -> None:
    """View dan balasan semua story hari ini. Bila tidak tersedia, dilewati; jumlah yang
    hanya sebagian tidak dicatat."""
    hari_ini = waktu.hari_ini()
    try:
        jawab = _minta(k, token, f"{pengguna}/stories", (("fields", "id,timestamp"),))
        nomor = [_nomor(s.get("id")) for s in daftar_objek(jawab.get("data"))
                 if _tanggal_wib(s.get("timestamp")) == hari_ini]
        angka = [_insight(k, token, n, METRIK_STORY)[0] for n in nomor if n]
    except GalatLayanan:
        return
    jumlah = {kita: sum(a[n] for a in angka if n in a) for n, kita in METRIK_STORY.items()
              if any(n in a for a in angka)}
    with db.sambungan(k.jalur_db) as con:
        layanan_insight.gabung_story(con, hari_ini, jumlah)


# -- akun --
def _profil(k: Konteks, token: str) -> tuple[str, dict]:
    """(ID akun Instagram, profilnya)."""
    profil = _minta(k, token, "me", (("fields", f"user_id,{KOLOM_PROFIL}"),))
    if isinstance(profil.get("data"), list):  # bentuk yang dicontohkan dokumentasi
        profil = next(iter(daftar_objek(profil["data"])), {})
    pengguna = _nomor(profil.get("user_id") or profil.get("id"))
    if not pengguna:
        raise GalatLayanan("jawaban")
    return pengguna, profil


def _profil_terpadu(k: Konteks, token: str) -> tuple[str, dict]:
    """/me adalah pengguna sistem, jadi akunnya diambil dari yang ditugaskan (yang pertama)."""
    jawab = _minta(k, token, "me/assigned_instagram_accounts", (("fields", "id"),))
    akun = daftar_objek(jawab.get("data"))
    if not akun:
        raise GalatLayanan("tidak_ketemu")
    pengguna = _nomor(akun[0].get("id"))
    if not pengguna:
        raise GalatLayanan("jawaban")
    return pengguna, _minta(k, token, pengguna, (("fields", KOLOM_PROFIL),))


def ambil(k: Konteks, kunci, lapor) -> Tarikan:
    if _terpadu(kunci.token):
        token, peringatan = kunci.token, ""
        pengguna, profil = _profil_terpadu(k, token)
    else:
        token, peringatan = _perpanjang(k, kunci.token)
        pengguna, profil = _profil(k, token)
    nama = nama_publik(profil.get("username"))
    identitas = f"@{nama}" if nama else ""
    lapor(identitas)
    sasaran.catat_pengikut(k.jalur_db, "ig", bilangan(profil.get("followers_count")))
    galat = _konten(k, token, pengguna)
    _story(k, token, pengguna)
    return Tarikan(identitas=identitas, galat=galat, peringatan=peringatan)
