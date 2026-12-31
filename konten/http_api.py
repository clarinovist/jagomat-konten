"""Tabel jalur /api. Balasan dengan data None berarti bentuk penuh /api/semua."""

import re
from dataclasses import dataclass

from . import auth, layanan_akun, layanan_angka, layanan_aturan, layanan_bank, layanan_berkas
from . import layanan_evaluasi, layanan_iklan, layanan_insight, layanan_kampanye
from . import layanan_konten, layanan_mini, layanan_story, layanan_ulang, pustaka
from .aturan_spek import FITUR
from .galat import Galat

NOMOR = r"([0-9]{1,15})"


@dataclass(frozen=True)
class Balasan:
    data: dict | None = None
    header: tuple = ()


@dataclass(frozen=True)
class Permintaan:
    penangan: object
    con: object
    saya: object
    data: dict
    args: tuple
    query: dict

    @property
    def aplikasi(self):
        return self.penangan.server.aplikasi

    @property
    def nomor(self) -> int:
        return int(self.args[0])


@dataclass(frozen=True)
class Rute:
    metode: str
    pola: re.Pattern
    aksi: object
    isi: str | None  # "json", "mentah", atau None
    terbuka: bool


def _rute(metode, pola, aksi, isi=None, terbuka=False) -> Rute:
    return Rute(metode, re.compile(pola), aksi, isi, terbuka)


def _ubah(fungsi):
    """Aksi yang setelah berhasil membalas bentuk penuh."""

    def aksi(p: Permintaan) -> Balasan:
        fungsi(p)
        return Balasan()

    return aksi


def _masuk(p):
    token = auth.masuk(p.con, p.aplikasi.pembatas, p.data, p.penangan.ip_klien())
    return Balasan({"ok": True}, (p.penangan.cookie_sesi(token, auth.UMUR_SESI_DETIK),))


def _keluar(p):
    auth.keluar(p.con, p.saya)
    return Balasan({"ok": True}, (p.penangan.cookie_sesi("", 0),))


def _sandi(p):
    pembatas = p.aplikasi.pembatas
    layanan_akun.ganti_sandi(p.con, pembatas, p.saya, p.data, p.penangan.ip_klien())


def _akun(ubah=None):
    """Semua jalur akun hanya untuk Pemilik, dan membalas daftar akun."""

    def aksi(p: Permintaan) -> Balasan:
        layanan_akun.wajib_pemilik(p.saya)
        if ubah:
            ubah(p)
        return Balasan(layanan_akun.daftar(p.con))

    return aksi


def _unggah(p):
    a = p.aplikasi
    badan = p.penangan.wajib_badan()
    layanan_berkas.unggah(p.con, a.penyimpanan, a.konfig.batas_unggah, p.query, badan)
    if a.latar:
        a.latar.minta_r2()


def _sambungan(aksi=None):
    """Hanya Pemilik yang masuk lewat sesi (bukan tim, bukan token). Membalas status sambungan."""

    def jalankan(p: Permintaan) -> Balasan:
        if p.saya.peran != "pemilik" or not p.saya.sesi_hash:
            raise Galat(403, "Hanya Pemilik yang boleh melakukan ini.")
        if aksi:
            aksi(p)
        return Balasan(p.aplikasi.sambungan.tampil(p.con))

    return jalankan


def _mini(p):
    layanan_mini.pasang(p.con, p.nomor, p.penangan.wajib_badan())
    return Balasan({"ok": True})


RUTE_AKUN = (
    _rute("POST", "/api/masuk", _masuk, "json", terbuka=True),
    _rute("POST", "/api/keluar", _keluar),
    _rute("POST", "/api/sandi", _ubah(_sandi), "json"),
    _rute("GET", "/api/akun", _akun()),
    _rute("POST", "/api/akun", _akun(lambda p: layanan_akun.buat(p.con, p.data)), "json"),
    _rute("PATCH", f"/api/akun/{NOMOR}", _akun(lambda p: layanan_akun.ubah(p.con, p.nomor, p.data)), "json"),
)

_TAYANG = f"/api/konten/{NOMOR}/tayang/(ig|tt|yt)"

RUTE_KONTEN = (
    _rute("GET", "/api/semua", lambda p: Balasan()),
    _rute("POST", "/api/konten", _ubah(lambda p: layanan_konten.buat(p.con, p.data)), "json"),
    _rute("PATCH", f"/api/konten/{NOMOR}",
          _ubah(lambda p: layanan_konten.ubah(p.con, p.nomor, p.data)), "json"),
    _rute("DELETE", f"/api/konten/{NOMOR}", _ubah(lambda p: layanan_konten.arsipkan(p.con, p.nomor))),
    _rute("GET", f"/api/konten/{NOMOR}", lambda p: Balasan(layanan_ulang.info(p.con, p.nomor))),
    _rute("POST", f"/api/konten/{NOMOR}/ulang",
          _ubah(lambda p: layanan_ulang.ulang(p.con, p.nomor, p.data)), "json"),
    _rute("POST", f"/api/konten/{NOMOR}/kembalikan",
          _ubah(lambda p: layanan_ulang.kembalikan(p.con, p.nomor))),
    _rute("GET", "/api/pustaka", lambda p: Balasan(pustaka.pustaka(p.con, p.query))),
    _rute("POST", f"/api/berkas/{NOMOR}/mini", _mini, "mentah"),
    _rute("PUT", _TAYANG,
          _ubah(lambda p: layanan_konten.atur_tayang(p.con, p.nomor, p.args[1], p.data)), "json"),
    _rute("DELETE", _TAYANG, _ubah(lambda p: layanan_konten.lepas_tayang(
        p.con, p.aplikasi.penyimpanan, p.nomor, p.args[1]))),
    _rute("PUT", "/api/insight", _ubah(lambda p: layanan_insight.catat(p.con, p.data)), "json"),
    _rute("PATCH", "/api/story/([0-9]{4}-[0-9]{2}-[0-9]{2})",
          _ubah(lambda p: layanan_story.ubah(p.con, p.args[0], p.data)), "json"),
    _rute("POST", "/api/berkas", _ubah(_unggah), "mentah"),
    _rute("DELETE", f"/api/berkas/{NOMOR}",
          _ubah(lambda p: layanan_berkas.lepas(p.con, p.aplikasi.penyimpanan, p.nomor))),
)

_ATURAN = f"/api/aturan/({'|'.join(FITUR)})"

RUTE_LAIN = (
    _rute("POST", "/api/bank", _ubah(lambda p: layanan_bank.buat(p.con, p.saya, p.data)), "json"),
    _rute("PATCH", f"/api/bank/{NOMOR}",
          _ubah(lambda p: layanan_bank.ubah(p.con, p.nomor, p.data)), "json"),
    _rute("DELETE", f"/api/bank/{NOMOR}", _ubah(lambda p: layanan_bank.hapus(p.con, p.nomor))),
    _rute("POST", "/api/iklan", _ubah(lambda p: layanan_iklan.buat(p.con, p.data)), "json"),
    _rute("PATCH", f"/api/iklan/{NOMOR}",
          _ubah(lambda p: layanan_iklan.ubah(p.con, p.nomor, p.data)), "json"),
    _rute("DELETE", f"/api/iklan/{NOMOR}",
          _ubah(lambda p: layanan_iklan.hapus(p.con, p.aplikasi.penyimpanan, p.nomor))),
    _rute("PATCH", "/api/kampanye",
          _ubah(lambda p: layanan_kampanye.ubah(p.con, p.saya, p.data)), "json"),
    _rute("PATCH", _ATURAN,
          _ubah(lambda p: layanan_aturan.ubah(p.con, p.saya, p.args[0], p.data)), "json"),
    _rute("DELETE", _ATURAN, _ubah(lambda p: layanan_aturan.setel_ulang(p.con, p.saya, p.args[0]))),
    _rute("PUT", "/api/pengikut", _ubah(lambda p: layanan_angka.catat_pengikut(p.con, p.data)), "json"),
    _rute("POST", "/api/evaluasi", _ubah(lambda p: layanan_evaluasi.buat(p.con, p.data)), "json"),
    _rute("DELETE", f"/api/evaluasi/{NOMOR}", _ubah(lambda p: layanan_evaluasi.hapus(p.con, p.nomor))),
)

RUTE_SAMBUNGAN = (
    _rute("GET", "/api/sambungan", _sambungan()),
    _rute("POST", "/api/sambungan/(r2|youtube|analitik|instagram|tiktok|meta)/ambil",
          _sambungan(lambda p: p.aplikasi.sambungan.ambil_sekarang(p.args[0]))),
)

RUTE = (*RUTE_AKUN, *RUTE_KONTEN, *RUTE_LAIN, *RUTE_SAMBUNGAN)


def cari(metode: str, jalur: str) -> tuple[Rute | None, tuple]:
    for rute in RUTE:
        cocok = rute.pola.fullmatch(jalur) if rute.metode == metode else None
        if cocok:
            return rute, cocok.groups()
    return None, ()
