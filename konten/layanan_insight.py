"""Angka insight: satu baris per tanggal catat, yang terbaru yang tampil.
Angka yang diambil dari API ditandai di dalam nilai ({"api": {kolom: tanggal ambil}}) dan tidak bisa diubah manual."""

import json

from . import db, waktu
from . import validasi as v
from .galat import Galat
from .layanan_konten import pastikan_tayang
from .layanan_story import pastikan_baris

KOLOM = {
    "ig": ("reach", "view", "like", "komen", "simpan", "bagi"),
    "tt": ("view", "like", "komen", "simpan", "bagi"),
    "yt": ("view", "like", "komen", "tonton", "subs"),
    "story": ("view", "balas", "ketuk"),
}
TANDA_API = "api"
TAYANG = "Sudah tayang"
KHUSUS = {"tonton": v.desimal(0, 100)}


def _apa_adanya(nama, nilai):
    """Diperiksa belakangan, setelah jenisnya diketahui."""
    return nilai


SPEK = {
    "jenis": v.pilihan("konten", "story"),
    "ref": _apa_adanya,
    "platform": v.atau_null(v.pilihan(*v.PLATFORM)),
    "nilai": _apa_adanya,
}


def _bersih_nilai(kelompok: str, nilai) -> dict:
    """Kolom yang kosong tidak disimpan."""
    spek = {k: v.atau_null(KHUSUS.get(k, v.bulat(0))) for k in KOLOM[kelompok]}
    return {k: isi for k, isi in v.objek(spek)("nilai", nilai).items() if isi is not None}


def catat(con, data: dict) -> None:
    bersih = v.bersihkan(data, SPEK, wajib=("jenis", "ref", "nilai"))
    catat_satu = _catat_konten if bersih["jenis"] == "konten" else _catat_story
    with db.transaksi(con):
        catat_satu(con, bersih)


def pisah(teks: str) -> tuple[dict, dict]:
    """Isi kolom nilai -> (angka, {kolom dari API: tanggal ambil})."""
    isi = json.loads(teks)
    return {k: n for k, n in isi.items() if k != TANDA_API}, isi.get(TANDA_API) or {}


def _terakhir(con, sasaran: dict) -> tuple[dict, dict]:
    syarat = " AND ".join(f"{k} = ?" for k in sasaran)
    sql = f"SELECT nilai FROM insight WHERE {syarat} ORDER BY dicatat DESC, id DESC LIMIT 1"
    baris = con.execute(sql, tuple(sasaran.values())).fetchone()
    return pisah(baris["nilai"]) if baris else ({}, {})


def _gabungan(con, sasaran: dict, baru: dict) -> tuple[dict, dict] | None:
    """Nilai terakhir ditimpa hanya oleh yang benar-benar didapat; kosong dan 0 tidak
    menghapus angka yang sudah ada. None bila tidak ada yang layak dicatat."""
    lama, dari_api = _terakhir(con, sasaran)
    didapat = {k: n for k, n in baru.items() if n is not None and (n != 0 or not lama.get(k))}
    if not didapat:
        return None
    return {**lama, **didapat}, {**dari_api, **dict.fromkeys(didapat, waktu.hari_ini())}


def _dengan_terkunci(con, sasaran: dict, nilai: dict) -> tuple[dict, dict]:
    """Isian manual ditambah angka dari API yang tetap. Nilai yang sama persis boleh ikut dikirim."""
    lama, dari_api = _terakhir(con, sasaran)
    terkunci = {k: lama[k] for k in dari_api if k in lama}
    if any(k in terkunci and n != terkunci[k] for k, n in nilai.items()):
        raise Galat(409, "Angka ini diambil otomatis dari platform, jadi tidak bisa diubah. Muat ulang halaman.")
    return {**nilai, **terkunci}, dari_api


def gabung_konten(con, konten_id: int, platform: str, baru: dict) -> None:
    """Angka otomatis dari platform; kolom yang diisi manual (mis. tonton, subs) dipertahankan."""
    sasaran = {"konten_id": konten_id, "platform": platform}
    with db.transaksi(con):
        isi = _gabungan(con, sasaran, baru)
        if isi is not None:
            _simpan(con, sasaran, *isi)


def gabung_story(con, tgl: str, baru: dict) -> None:
    with db.transaksi(con):
        isi = _gabungan(con, {"story_tgl": tgl}, baru)
        if isi is not None:
            pastikan_baris(con, tgl)
            _simpan(con, {"story_tgl": tgl}, *isi)


def _catat_konten(con, bersih: dict) -> None:
    konten_id = v.bulat(1)("ref", bersih["ref"])
    platform = bersih.get("platform")
    if not platform:
        raise Galat(400, "platform: wajib diisi untuk insight konten.")
    nilai = _bersih_nilai(platform, bersih["nilai"])
    pastikan_tayang(con, konten_id, platform)
    sasaran = {"konten_id": konten_id, "platform": platform}
    sql = "SELECT status FROM tayang WHERE konten_id = ? AND platform = ?"
    if con.execute(sql, tuple(sasaran.values())).fetchone()["status"] != TAYANG:
        raise Galat(409, "Insight baru bisa diisi setelah statusnya Sudah tayang.")
    _simpan(con, sasaran, *_dengan_terkunci(con, sasaran, nilai))


def _catat_story(con, bersih: dict) -> None:
    tgl = v.tanggal("ref", bersih["ref"])
    if bersih.get("platform") not in (None, "ig"):
        raise Galat(400, "platform: story hanya ada di Instagram.")
    nilai = _bersih_nilai("story", bersih["nilai"])
    pastikan_baris(con, tgl)
    _simpan(con, {"story_tgl": tgl}, *_dengan_terkunci(con, {"story_tgl": tgl}, nilai))


def _simpan(con, sasaran: dict, nilai: dict, dari_api: dict) -> None:
    baris = {**sasaran, "dicatat": waktu.hari_ini()}
    syarat = " AND ".join(f"{k} = ?" for k in baris)
    con.execute(f"DELETE FROM insight WHERE {syarat}", tuple(baris.values()))
    isi = {**nilai, TANDA_API: dari_api} if dari_api else nilai
    db.sisipkan(con, "insight", {**baris, "nilai": json.dumps(isi)})
