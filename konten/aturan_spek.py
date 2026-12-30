"""Nilai bawaan dan pemeriksa aturan tiap fitur. Hari = 0 (Senin) sampai 6 (Minggu)."""

from . import validasi as v
from .galat import Galat

FITUR = ("home", "jadwal", "story", "evaluasi", "bank", "iklan")
KHUSUS_PEMILIK = {"iklan": ("batas_harian",)}

TAGS_UMUM = "#belajarmatematika #anaksd #orangtuasd #temanibelajar"
TAGS_SOAL = "#soalmatematika #matematikasd #olimpiadematematika"
KATA_DIHINDARI = ("pasti", "dijamin", "menjamin", "mendiagnosis lengkap", "menemukan semua kelemahan",
                  "ditinjau Guru")
PENGINGAT_JADWAL = (
    "Nyalakan label AI bila tokohnya buatan AI",
    "Tidak ada nama, foto, atau nilai anak asli",
    "Tulis (Percakapan rekaan) bila isi chat-nya dibuat sendiri",
)
TEMA_STORY = (
    ("Soal 1 menit", "Pasang stiker kuis, pilihan jawabannya empat."),
    ("Reels baru", "Bagikan ulang Reels hari ini ke story."),
    ("Polling", "Pasang stiker polling dengan dua pilihan."),
    ("Postingan baru", "Bagikan ulang postingan feed hari ini ke story."),
    ("Kuis", "Pasang stiker kuis."),
    ("Main sambil hitung", "Pasang stiker pertanyaan."),
    ("Cek gratis", "Pasang stiker tautan ke Cek Kemampuan."),
)


def _bawaan_jadwal() -> dict:
    return {
        "bentuk": {
            "reels": {"jam": "19.00", "tags": TAGS_UMUM, "hari": [1]},
            "feed": {"jam": "19.00", "tags": TAGS_UMUM, "hari": [3]},
            "soal": {"jam": "16.00", "tags": TAGS_SOAL, "hari": [2]},
        },
        "maks_per_hari": 1,
        "ingat_draf": 5,
        "syarat": {"berkas": True, "caption": True, "pin": False, "link": False},
        "maks_hashtag": 5,
        "kata_dihindari": list(KATA_DIHINDARI),
        "pengingat": list(PENGINGAT_JADWAL),
    }


def bawaan() -> dict:
    """Salinan baru setiap dipanggil."""
    return {
        "home": {"rentang": 30, "target": {p: None for p in v.PLATFORM},
                 "profil": {p: "" for p in v.PLATFORM}, "catat_hari": 0},
        "jadwal": _bawaan_jadwal(),
        "story": {"jam": "12.00", "hari": list(range(7)), "ingat_aset": 3,
                  "tema": [{"tema": tema, "catatan": catatan} for tema, catatan in TEMA_STORY]},
        "evaluasi": {"ukuran": {"ig": "bagi", "tt": "bagi", "yt": "tonton"}, "kali": 1.5, "min_tayangan": 500,
                     "min_konten": 5, "baca_hari": 7, "hari": 0, "tawarkan_iklan": True},
        "bank": {"kelompok": ["Guru menjawab", "Drama belajar", "Komedi grup WA", "Soal tebak", "SASMO", "OSN"],
                 "stok": 8, "basi_hari": 60, "jeda_ulang": 60, "ide_wajib_catatan": False, "ref_wajib_link": True,
                 "pengingat": "Tiru polanya, bukan gambar, musik, atau kalimatnya."},
        "iklan": {"batas_harian": 300000, "link": "https://jagomat.id/daftar?dari=ig", "tombol": "Daftar",
                  "pembeda": "pesan", "lama_min": 3, "kreatif_min": 3, "target_biaya": 25000,
                  "tinjau_biaya": 75000},
    }


def _pilihan_angka(*opsi):
    def periksa(nama, nilai):
        if type(nilai) is not int or nilai not in opsi:
            raise Galat(400, f"{nama}: harus salah satu dari {', '.join(map(str, opsi))}.")
        return nilai

    return periksa


def _daftar_hari(nama, nilai):
    hari = v.daftar(v.bulat(0, 6), maks=7)(nama, nilai)
    if len(set(hari)) != len(hari):
        raise Galat(400, f"{nama}: hari tidak boleh berulang.")
    return hari


def _per_platform(pemeriksa):
    return v.objek({p: pemeriksa for p in v.PLATFORM})


def _daftar_teks(panjang: int, maks: int):
    """Butir kosong ditolak: kata kosong akan cocok dengan apa pun."""
    return v.daftar(v.teks(panjang, wajib=True), maks=maks)


_BENTUK = v.objek({"jam": v.jam, "tags": v.teks(1000), "hari": _daftar_hari})
_TEMA = v.objek({"tema": v.teks(200), "catatan": v.teks(5000)}, wajib=("tema", "catatan"))
_UKURAN_UMUM = v.pilihan("bagi", "like", "view")

SPEK = {
    "home": {
        "rentang": _pilihan_angka(7, 14, 30, 90),
        "target": _per_platform(v.atau_null(v.bulat(0))),
        "profil": _per_platform(v.tautan),
        "catat_hari": v.bulat(0, 6),
    },
    "jadwal": {
        "bentuk": v.objek({bentuk: _BENTUK for bentuk in v.BENTUK}),
        "maks_per_hari": v.bulat(1, 10),
        "ingat_draf": v.bulat(0, 30),
        "syarat": v.objek({k: v.boolean for k in ("berkas", "caption", "pin", "link")}),
        "maks_hashtag": v.bulat(0, 30),
        "kata_dihindari": _daftar_teks(100, 100),
        "pengingat": _daftar_teks(200, 20),
    },
    "story": {
        "jam": v.jam,
        "hari": _daftar_hari,
        "ingat_aset": v.bulat(0, 30),
        "tema": v.daftar(_TEMA, minimum=7, maks=7),
    },
    "evaluasi": {
        "ukuran": v.objek({"ig": _UKURAN_UMUM, "tt": _UKURAN_UMUM,
                           "yt": v.pilihan("tonton", "subs", "view")}),
        "kali": v.desimal(1, 10),
        "min_tayangan": v.bulat(0),
        "min_konten": v.bulat(1, 100),
        "baca_hari": v.bulat(0, 60),
        "hari": v.bulat(0, 6),
        "tawarkan_iklan": v.boolean,
    },
    "bank": {
        "kelompok": _daftar_teks(50, 20),
        "stok": v.bulat(0, 1000),
        "basi_hari": v.bulat(1, 365),
        "jeda_ulang": v.bulat(1, 365),
        "ide_wajib_catatan": v.boolean,
        "ref_wajib_link": v.boolean,
        "pengingat": v.teks(500),
    },
    "iklan": {
        "batas_harian": v.bulat(0),
        "link": v.tautan,
        "tombol": v.teks(50),
        "pembeda": v.pilihan("pesan", "visual", "judul"),
        "lama_min": v.bulat(1, 30),
        "kreatif_min": v.bulat(0, 20),
        "target_biaya": v.bulat(0),
        "tinjau_biaya": v.bulat(0),
    },
}
