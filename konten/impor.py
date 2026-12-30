"""Impor benih planner. Idempoten: yang sudah ada dilewati, perubahan tim tidak ditimpa."""

import json
import sqlite3
from pathlib import Path

from . import berkas, db, layanan_bank, layanan_iklan, layanan_kampanye, layanan_konten
from . import layanan_story
from . import validasi as v
from .galat import Galat
from .impor_berkas import Penyalin
from .konfig import BatasUnggah

PLATFORM_BAWAAN = {"reels": ("ig", "tt"), "feed": ("ig", "tt"), "soal": ("ig", "tt", "yt")}


def _ambil(butir: dict, kunci) -> dict:
    return {k: butir[k] for k in kunci if k in butir}


def _ada(con, tabel: str, kolom: str, nilai) -> bool:
    """tabel dan kolom hanya dari kode."""
    return con.execute(f"SELECT 1 FROM {tabel} WHERE {kolom} = ?", (nilai,)).fetchone() is not None


def _tayang_khusus(tayang: dict) -> dict:
    """{platform: {caption?, pin?}} yang sudah divalidasi."""
    spek = {k: layanan_konten.SPEK_TAYANG[k] for k in ("caption", "pin")}
    return {
        v.pilihan(*v.PLATFORM)("tayang", p): v.bersihkan(_ambil(isi or {}, spek), spek)
        for p, isi in tayang.items()
    }


def _konten(con, salin: Penyalin, butir: dict) -> bool:
    kode = v.teks(30, wajib=True)("kode", butir.get("kode"))
    if _ada(con, "konten", "kode", kode):
        return False
    spek = layanan_konten.SPEK_KONTEN
    kolom = v.bersihkan(_ambil(butir, spek), spek, wajib=("judul", "bentuk"))
    tayang = butir.get("tayang") or {p: {} for p in PLATFORM_BAWAAN[kolom["bentuk"]]}
    khusus = _tayang_khusus(tayang)
    lampiran = [(None, salin.banyak(butir.get("berkas"), kode))]
    lampiran += [(p, salin.banyak((tayang[p] or {}).get("berkas"), f"{kode}/{p}")) for p in tayang]
    with salin.transaksi(con):
        if _ada(con, "konten", "kode", kode):
            return False
        konten_id = layanan_konten.sisipkan(con, {**kolom, "kode": kode}, list(khusus))
        for platform, isi in khusus.items():
            db.perbarui(con, "tayang", isi, {"konten_id": konten_id, "platform": platform})
        for platform, isi in lampiran:
            for satu in isi:
                berkas.pasang(con, satu, konten_id=konten_id, platform=platform)
    return True


def _story(con, salin: Penyalin, butir: dict) -> bool:
    tgl = v.tanggal("tgl", butir.get("tgl"))
    if _ada(con, "story", "tgl", tgl):
        return False
    spek = {k: layanan_story.SPEK_STORY[k] for k in ("jam", "tema", "catatan")}
    bersih = v.bersihkan(_ambil(butir, spek), spek)
    lampiran = salin.banyak(butir.get("berkas"), f"story {tgl}")
    with salin.transaksi(con):
        if _ada(con, "story", "tgl", tgl):
            return False
        layanan_story.pastikan_baris(con, tgl)
        db.perbarui(con, "story", bersih, {"tgl": tgl})
        for satu in lampiran:
            berkas.pasang(con, satu, story_tgl=tgl)
    return True


def _bank(con, salin: Penyalin, butir: dict) -> bool:
    judul = v.teks(200, wajib=True)("judul", butir.get("judul"))
    with db.transaksi(con):
        if _ada(con, "bank", "judul", judul):
            return False
        layanan_bank.sisipkan(con, _ambil(butir, layanan_bank.SPEK_BANK))
    return True


def _iklan(con, salin: Penyalin, butir: dict) -> bool:
    judul = v.teks(200, wajib=True)("judul", butir.get("judul"))
    if _ada(con, "iklan", "judul", judul):
        return False
    lampiran = {
        slot: salin.banyak([butir[slot]] if butir.get(slot) else [], f"iklan '{judul}' ({slot})")
        for slot in layanan_iklan.SLOT
    }
    with salin.transaksi(con):
        if _ada(con, "iklan", "judul", judul):
            return False
        iklan_id = layanan_iklan.sisipkan(con, _ambil(butir, layanan_iklan.SPEK_IKLAN))
        for slot, isi in lampiran.items():
            for satu in isi:
                berkas.pasang(con, satu, iklan_id=iklan_id, slot=slot)
    return True


def _kampanye(con, butir: dict) -> None:
    """Hanya mengisi kampanye yang masih kosong."""
    spek = {k: layanan_kampanye.SPEK_KAMPANYE[k] for k in ("nama", "tujuan", "pesan")}
    bersih = v.bersihkan(_ambil(butir, spek), spek)
    with db.transaksi(con):
        kosong = "SELECT 1 FROM kampanye WHERE nama = '' AND tujuan = '' AND pesan = '[]'"
        if con.execute(kosong).fetchone():
            layanan_kampanye.simpan(con, bersih)


def _baca_benih(jalur: Path) -> dict:
    try:
        benih = json.loads(jalur.read_text(encoding="utf-8"))
    except (OSError, ValueError) as galat:
        raise Galat(400, f"Benih tidak bisa dibaca: {galat}") from None
    if not isinstance(benih, dict):
        raise Galat(400, "Benih harus berupa objek JSON.")
    return benih


def _bagian(con, salin: Penyalin, nama: str, daftar, masukkan, lapor) -> None:
    baru = lewat = 0
    for nomor, butir in enumerate(daftar, 1):
        try:
            if masukkan(con, salin, butir):
                baru += 1
            else:
                lewat += 1
        except Galat as galat:
            salin.masalah(f"{nama} ke-{nomor} dilewati: {galat.pesan}")
        except (AttributeError, TypeError, KeyError, sqlite3.IntegrityError):
            salin.masalah(f"{nama} ke-{nomor} dilewati: bentuk data tidak sah.")
        finally:
            salin.buang_tak_terpakai()
    lapor(f"{nama}: {baru} ditambahkan, {lewat} sudah ada.")


def impor(con, penyimpanan, batas: BatasUnggah, jalur: Path, lapor=print) -> int:
    """Kembalikan jumlah masalah (0 = bersih)."""
    jalur = Path(jalur).expanduser()
    benih = _baca_benih(jalur)
    salin = Penyalin(con, penyimpanan, batas, jalur.parent, lapor)
    for nama, masukkan in (("konten", _konten), ("story", _story), ("bank", _bank), ("iklan", _iklan)):
        _bagian(con, salin, nama, benih.get(nama) or [], masukkan, lapor)
    try:
        _kampanye(con, benih.get("kampanye") or {})
    except Galat as galat:
        salin.masalah(f"kampanye dilewati: {galat.pesan}")
    except (AttributeError, TypeError):
        salin.masalah("kampanye dilewati: bentuk data tidak sah.")
    return salin.jumlah_masalah
