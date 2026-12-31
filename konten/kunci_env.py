"""Kunci sambungan dari environment (KONTEN_*). Dibaca sekali saat server mulai; tidak pernah
ditulis atau ditampilkan."""

import re
from dataclasses import dataclass

KOSONG, TIDAK_LENGKAP, ADA = "kosong", "tidak_lengkap", "ada"
BUCKET_BAWAAN = "jagomat-konten"
# Tanpa spasi, tanda petik, atau $, supaya aman di header dan di berkas env compose.
HURUF_TOKEN = r"[A-Za-z0-9._~+/=|-]"


class _Tersamar:
    """repr tidak boleh memuat nilai, supaya tidak bocor lewat log atau jejak galat."""

    def __repr__(self) -> str:
        return f"<{type(self).__name__} tersamar>"


@dataclass(frozen=True, repr=False)
class KunciR2(_Tersamar):
    id_akun: str
    bucket: str
    id_kunci: str
    rahasia: str


@dataclass(frozen=True, repr=False)
class KunciYoutube(_Tersamar):
    kunci: str
    kanal: str


@dataclass(frozen=True, repr=False)
class KunciInstagram(_Tersamar):
    token: str


@dataclass(frozen=True, repr=False)
class KunciTiktok(_Tersamar):
    """Client key dan secret aplikasi; izin akunnya disimpan terpisah (token_tiktok)."""
    kunci: str
    rahasia: str


@dataclass(frozen=True, repr=False)
class KunciAnalitik(_Tersamar):
    """Client OAuth Google; izin pemilik kanal disimpan terpisah (token_analitik)."""
    id_klien: str
    rahasia: str


@dataclass(frozen=True, repr=False)
class KunciMeta(_Tersamar):
    token: str
    akun: str


@dataclass(frozen=True)
class Isian:
    keadaan: str = KOSONG
    nilai: object = None


# nama layanan -> (kelas, {kolom: (variabel, pola, bawaan)})
SPEK = {
    "r2": (KunciR2, {
        "id_akun": ("KONTEN_R2_ID_AKUN", r"[0-9a-f]{32}", ""),
        "bucket": ("KONTEN_R2_BUCKET", r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", BUCKET_BAWAAN),
        "id_kunci": ("KONTEN_R2_ID_KUNCI", r"[A-Za-z0-9]{10,128}", ""),
        "rahasia": ("KONTEN_R2_RAHASIA", HURUF_TOKEN + "{16,200}", ""),
    }),
    "youtube": (KunciYoutube, {
        "kunci": ("KONTEN_YT_KUNCI", r"[A-Za-z0-9_-]{20,200}", ""),
        "kanal": ("KONTEN_YT_KANAL", r"@[A-Za-z0-9._-]{3,60}|UC[A-Za-z0-9_-]{22}", ""),
    }),
    "instagram": (KunciInstagram, {
        "token": ("KONTEN_IG_TOKEN", HURUF_TOKEN + "{20,1000}", ""),
    }),
    "tiktok": (KunciTiktok, {
        "kunci": ("KONTEN_TT_KUNCI", r"[A-Za-z0-9]{8,64}", ""),
        "rahasia": ("KONTEN_TT_RAHASIA", HURUF_TOKEN + "{16,200}", ""),
    }),
    "analitik": (KunciAnalitik, {
        "id_klien": ("KONTEN_YA_ID", r"[0-9]{6,20}-[a-z0-9]{10,64}\.apps\.googleusercontent\.com", ""),
        "rahasia": ("KONTEN_YA_RAHASIA", HURUF_TOKEN + "{16,200}", ""),
    }),
    "meta": (KunciMeta, {
        "token": ("KONTEN_META_TOKEN", HURUF_TOKEN + "{20,1000}", ""),
        "akun": ("KONTEN_META_AKUN", r"act_[0-9]{1,20}", ""),
    }),
}


def _isian(env, kelas, kolom: dict) -> Isian:
    mentah = {k: (env.get(var) or "").strip() for k, (var, _, _) in kolom.items()}
    if not any(mentah.values()):
        return Isian()
    isi = {k: mentah[k] or bawaan for k, (_, _, bawaan) in kolom.items()}
    sah = all(re.fullmatch(pola, isi[k]) for k, (_, pola, _) in kolom.items())
    return Isian(ADA, kelas(**isi)) if sah else Isian(TIDAK_LENGKAP)


def dari_env(env) -> dict[str, Isian]:
    return {nama: _isian(env, kelas, kolom) for nama, (kelas, kolom) in SPEK.items()}
