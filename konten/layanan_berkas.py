"""Unggah dan lepas lampiran."""

import re
from dataclasses import dataclass

from . import berkas, db
from . import validasi as v
from .galat import Galat, tidak_ada
from .jenis_berkas import PANJANG_KEPALA, kenali
from .konfig import MB, BatasUnggah
from .layanan_iklan import SLOT, pastikan as pastikan_iklan
from .layanan_konten import pastikan_ada, pastikan_tayang
from .layanan_story import pastikan_baris

POTONGAN = 256 * 1024


@dataclass(frozen=True)
class Tujuan:
    jenis: str
    ref: object
    platform: str | None = None
    slot: str | None = None


def tafsir_tujuan(query: dict) -> Tujuan:
    jenis = v.pilihan("konten", "story", "iklan")("jenis", query.get("jenis"))
    ref = query.get("ref", "")
    if jenis == "story":
        return Tujuan(jenis, v.tanggal("ref", ref))
    if not re.fullmatch(r"[0-9]{1,15}", ref):
        raise Galat(400, "ref: harus nomor yang sah.")
    if jenis == "iklan":
        return Tujuan(jenis, int(ref), slot=v.pilihan(*SLOT)("slot", query.get("slot")))
    platform = v.atau_null(v.pilihan(*v.PLATFORM))("platform", query.get("platform"))
    return Tujuan(jenis, int(ref), platform=platform)


def _periksa_tujuan(con, tujuan: Tujuan) -> None:
    """Story tidak diperiksa: barisnya dibuat saat lampiran dipasang."""
    if tujuan.jenis == "iklan":
        pastikan_iklan(con, tujuan.ref)
    elif tujuan.jenis == "konten" and tujuan.platform:
        pastikan_tayang(con, tujuan.ref, tujuan.platform)
    elif tujuan.jenis == "konten":
        pastikan_ada(con, tujuan.ref)


def _baca(aliran, jumlah: int) -> bytes:
    data = aliran.read(jumlah)
    if not data:
        raise Galat(400, "Unggahan terputus sebelum selesai.")
    return data


def _baca_kepala(aliran, panjang: int) -> bytes:
    perlu = min(PANJANG_KEPALA, panjang)
    kepala = b""
    while len(kepala) < perlu:
        kepala += _baca(aliran, perlu - len(kepala))
    return kepala


def _potongan(kepala: bytes, aliran, panjang: int):
    yield kepala
    sisa = panjang - len(kepala)
    while sisa > 0:
        data = _baca(aliran, min(POTONGAN, sisa))
        sisa -= len(data)
        yield data


def _pasang(con, tujuan: Tujuan, lampiran: dict) -> list[str]:
    """Di dalam transaksi. Kembalikan kunci berkas lama yang tergantikan."""
    _periksa_tujuan(con, tujuan)
    if tujuan.jenis == "konten":
        berkas.pasang(con, lampiran, konten_id=tujuan.ref, platform=tujuan.platform)
    elif tujuan.jenis == "story":
        pastikan_baris(con, tujuan.ref)
        berkas.pasang(con, lampiran, story_tgl=tujuan.ref)
    else:
        lama = berkas.lepas(con, "iklan_id = ? AND slot = ?", (tujuan.ref, tujuan.slot))
        berkas.pasang(con, lampiran, iklan_id=tujuan.ref, slot=tujuan.slot)
        return lama
    return []


def _periksa_ukuran(panjang: int, batas: int, apa: str = "Berkas") -> None:
    if panjang > batas:
        raise Galat(413, f"{apa} terlalu besar (paling besar {batas // MB} MB).")
    if panjang <= 0:
        raise Galat(400, "Berkas kosong.")


def unggah(con, penyimpanan, batas: BatasUnggah, query: dict, aliran) -> None:
    """aliran punya read() dan panjang. Semua penolakan murah dilakukan sebelum menulis."""
    tujuan = tafsir_tujuan(query)
    _periksa_tujuan(con, tujuan)
    _periksa_ukuran(aliran.panjang, batas.terbesar)  # sebelum badan dibaca
    kepala = _baca_kepala(aliran, aliran.panjang)
    tipe = kenali(kepala)
    if not tipe:
        raise Galat(400, "Jenis berkas tidak didukung. Pakai PNG, JPG, WEBP, MP4, atau MOV.")
    apa = "Video" if tipe.startswith("video/") else "Gambar"
    _periksa_ukuran(aliran.panjang, batas.untuk(tipe), apa)  # jenis dari isi, bukan dari nama
    kunci, ukuran = penyimpanan.simpan(_potongan(kepala, aliran, aliran.panjang))
    nama = berkas.nama_aman(query.get("nama", ""), tipe)
    try:
        with db.transaksi(con):
            lama = _pasang(con, tujuan, {"kunci": kunci, "nama": nama, "tipe": tipe, "ukuran": ukuran})
    except BaseException:
        penyimpanan.hapus(kunci)
        raise
    berkas.bersihkan(con, penyimpanan, lama)


def lepas(con, penyimpanan, berkas_id: int) -> None:
    with db.transaksi(con):
        kunci = berkas.lepas(con, "id = ?", (berkas_id,))
        if not kunci:
            raise tidak_ada("Berkas")
    berkas.bersihkan(con, penyimpanan, kunci)
