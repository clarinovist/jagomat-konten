"""Pengaturan dashboard: nilai bawaan konten, story, iklan, profil, dan batas dana."""

import json
from datetime import date

from . import db
from . import validasi as v
from .galat import Galat

TAGS_UMUM = "#belajarmatematika #anaksd #orangtuasd #temanibelajar"
TAGS_SOAL = "#soalmatematika #matematikasd #olimpiadematematika"
TEMA_STORY = (
    ("Soal 1 menit", "Pasang stiker kuis, pilihan jawabannya empat."),
    ("Reels baru", "Bagikan ulang Reels hari ini ke story."),
    ("Polling", "Pasang stiker polling dengan dua pilihan."),
    ("Postingan baru", "Bagikan ulang postingan feed hari ini ke story."),
    ("Kuis", "Pasang stiker kuis."),
    ("Main sambil hitung", "Pasang stiker pertanyaan."),
    ("Cek gratis", "Pasang stiker tautan ke Cek Kemampuan."),
)
# Tahap ini belum ada sambungan apa pun, dan kunci API tidak diterima atau disimpan.
SAMBUNGAN = ("r2", "instagram", "tiktok", "youtube", "meta")


def bawaan_awal() -> dict:
    return {
        "bawaan": {
            "reels": {"jam": "19.00", "tags": TAGS_UMUM},
            "feed": {"jam": "19.00", "tags": TAGS_UMUM},
            "soal": {"jam": "16.00", "tags": TAGS_SOAL},
        },
        "story_jam": "12.00",
        "tema_story": [{"tema": tema, "catatan": catatan} for tema, catatan in TEMA_STORY],
        "profil": {p: "" for p in v.PLATFORM},
        "iklan": {"batas_harian": 300000, "link": "https://jagomat.id/daftar?dari=ig"},
    }


def _sambungan(nama, nilai):
    """Hanya boleh dikirim balik apa adanya (semua false)."""
    utuh = isinstance(nilai, dict) and set(nilai) == set(SAMBUNGAN)
    if not utuh or any(x is not False for x in nilai.values()):
        raise Galat(400, f"{nama}: hanya bisa dibaca.")
    return nilai


_BAWAAN_BENTUK = v.objek({"jam": v.jam, "tags": v.teks(1000)})
_TEMA = v.objek({"tema": v.teks(200), "catatan": v.teks(5000)}, wajib=("tema", "catatan"))
SPEK = {
    "bawaan": v.objek({bentuk: _BAWAAN_BENTUK for bentuk in v.BENTUK}),
    "story_jam": v.jam,
    "tema_story": v.daftar(_TEMA, minimum=7, maks=7),
    "profil": v.objek({p: v.tautan for p in v.PLATFORM}),
    "iklan": v.objek({"batas_harian": v.bulat(0), "link": v.tautan}),
    "sambungan": _sambungan,
}


def _gabung(lama: dict, baru: dict) -> dict:
    """Objek digabung per kunci; daftar dan nilai tunggal diganti. Kunci asing diabaikan."""
    return {
        k: _gabung(isi, baru.get(k, {})) if isinstance(isi, dict) else baru.get(k, isi)
        for k, isi in lama.items()
    }


def tersimpan(con) -> dict:
    baris = con.execute("SELECT isi FROM pengaturan WHERE id = 1").fetchone()
    return _gabung(bawaan_awal(), json.loads(baris["isi"]) if baris else {})


def baca(con) -> dict:
    return {**tersimpan(con), "sambungan": {s: False for s in SAMBUNGAN}}


def ubah(con, saya, data: dict) -> None:
    if saya.peran != "pemilik":
        raise Galat(403, "Hanya Pemilik yang boleh mengubah pengaturan.")
    bersih = v.bersihkan(data, SPEK)
    with db.transaksi(con):
        isi = json.dumps(_gabung(tersimpan(con), bersih), ensure_ascii=False)
        con.execute(
            "INSERT INTO pengaturan (id, isi) VALUES (1, ?) ON CONFLICT (id) DO UPDATE SET isi = excluded.isi",
            (isi,),
        )


def bawaan_konten(con, bentuk: str) -> dict:
    return dict(tersimpan(con)["bawaan"][bentuk])


def bawaan_story(con, tgl: str) -> dict:
    """tgl sudah tervalidasi; daftar tema dimulai hari Senin."""
    isi = tersimpan(con)
    return {"jam": isi["story_jam"], **isi["tema_story"][date.fromisoformat(tgl).weekday()]}
