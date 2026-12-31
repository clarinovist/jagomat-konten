"""Muatan bersama /api/semua dan /api/pustaka: konten, tayang, insight, berkas, dan label hasil."""

from collections import defaultdict
from dataclasses import dataclass

from . import berkas, hasil, layanan_aturan, layanan_insight
from .validasi import PLATFORM


@dataclass(frozen=True)
class Katalog:
    konten: list  # semua baris, termasuk yang diarsipkan; urut jadwal
    per_id: dict
    tayang: dict  # konten_id -> {platform: baris}
    insight: dict  # kunci -> (nilai atau None, tanggal catat)
    dari_api: dict  # kunci -> {kolom insight: tanggal ambil}
    lampiran: dict
    hasil: dict  # (konten_id, platform) -> H

    def hasil_konten(self, konten_id: int) -> dict:
        return {pf: self.hasil.get((konten_id, pf)) for pf in self.tayang.get(konten_id, {})}

    def label(self, konten_id: int) -> str | None:
        status = {pf: t["status"] for pf, t in self.tayang.get(konten_id, {}).items()}
        return hasil.label_konten(status, self.hasil_konten(konten_id))

    def rujukan(self, konten_id: int | None) -> dict | None:
        baris = self.per_id.get(konten_id)
        return {k: baris[k] for k in ("id", "kode", "tgl")} if baris else None

    def turunan(self) -> dict:
        """dari_id -> salinan yang tidak diarsipkan, urut pembuatan."""
        kelompok = defaultdict(list)
        for baris in sorted(self.konten, key=lambda b: b["id"]):
            if baris["dari_id"] is not None and not baris["arsip"]:
                kelompok[baris["dari_id"]].append(self.rujukan(baris["id"]))
        return kelompok

    def gambar(self, konten_id: int) -> dict | None:
        """Berkas pertama konten ini, umum maupun khusus platform."""
        semua = [b for pf in (None, *PLATFORM) for b in self.lampiran.get(("konten", konten_id, pf), ())]
        return min(semua, key=lambda b: b["id"], default=None)


def _lampiran(con) -> defaultdict:
    """Kelompokkan sekali jalan menurut pemiliknya."""
    kelompok = defaultdict(list)
    sql = """SELECT *, EXISTS (SELECT 1 FROM mini WHERE mini.kunci = berkas.kunci) AS ada_mini
             FROM berkas ORDER BY id"""
    for b in con.execute(sql):
        if b["konten_id"] is not None:
            kunci = ("konten", b["konten_id"], b["platform"])
        elif b["story_tgl"] is not None:
            kunci = ("story", b["story_tgl"])
        else:
            kunci = ("iklan", b["iklan_id"], b["slot"])
        kelompok[kunci].append(berkas.bentuk(b))
    return kelompok


def _insight(con) -> tuple[dict, dict]:
    """(insight, dari_api). Urut tanggal catat, jadi yang terbaru menimpa yang lama."""
    terakhir, dari_api = {}, {}
    for b in con.execute("SELECT * FROM insight ORDER BY dicatat, id"):
        if b["konten_id"] is not None:
            kunci = ("konten", b["konten_id"], b["platform"])
        else:
            kunci = ("story", b["story_tgl"])
        nilai, dari_api[kunci] = layanan_insight.pisah(b["nilai"])
        terakhir[kunci] = (nilai or None, b["dicatat"])
    return terakhir, dari_api


def _tayang(con) -> dict:
    kelompok = defaultdict(dict)
    for b in con.execute("SELECT * FROM tayang ORDER BY konten_id, platform"):
        kelompok[b["konten_id"]][b["platform"]] = dict(b)
    return dict(kelompok)


def _hasil(con, per_id: dict, tayang: dict, insight: dict) -> dict:
    angka = [
        hasil.Angka(konten_id, pf, per_id[konten_id]["tgl"],
                    *insight.get(("konten", konten_id, pf), (None, None)))
        for konten_id, per_platform in tayang.items()
        for pf, baris in per_platform.items()
        if baris["status"] == hasil.TAYANG
    ]
    return hasil.hitung(angka, layanan_aturan.baca(con, "evaluasi"))


def muat(con) -> Katalog:
    """Di dalam transaksi baca pemanggil. Selalu semua konten, supaya pembandingnya utuh."""
    sql = "SELECT * FROM konten ORDER BY tgl IS NULL, tgl, jam, id"
    konten = [dict(b) for b in con.execute(sql)]
    per_id = {b["id"]: b for b in konten}
    tayang = _tayang(con)
    insight, dari_api = _insight(con)
    return Katalog(konten, per_id, tayang, insight, dari_api, _lampiran(con), _hasil(con, per_id, tayang, insight))
