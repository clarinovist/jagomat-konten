#!/usr/bin/env python3
"""Perintah pengelolaan: siapkan, akun, sandi, token, impor, tiktok, youtube."""

import argparse
import getpass
import os
import sqlite3
import sys

from konten import auth, db, impor, izin_tiktok, izin_youtube, kunci_env, layanan_akun, skema
from konten.galat import Galat
from konten.jaringan import Jaringan
from konten.konfig import dari_env
from konten.penyimpanan import PenyimpananLokal
from konten.sandi import periksa_sandi_baru


def baca_sandi() -> str:
    """Dari prompt (diketik dua kali) atau stdin; tidak pernah dari argumen."""
    if not sys.stdin.isatty():
        return periksa_sandi_baru("sandi", sys.stdin.readline().rstrip("\r\n"))
    sandi = periksa_sandi_baru("sandi", getpass.getpass("Sandi baru: "))
    if getpass.getpass("Ulangi sandi: ") != sandi:
        raise Galat(400, "Kedua sandi tidak sama.")
    return sandi


def _siapkan(konfig, con, opsi) -> int:
    print(f"Siap. Data di {konfig.data}")
    return 0


def _akun(konfig, con, opsi) -> int:
    nama = layanan_akun.periksa_nama("nama", opsi.nama)
    layanan_akun.tambah(con, nama, opsi.peran, baca_sandi())
    print(f"Akun '{nama}' dibuat dengan peran {opsi.peran}.")
    return 0


def _sandi(konfig, con, opsi) -> int:
    layanan_akun.atur_sandi(con, opsi.nama.strip(), baca_sandi())
    print(f"Sandi '{opsi.nama}' diganti. Sesi lamanya dicabut.")
    return 0


def _token(konfig, con, opsi) -> int:
    nama = layanan_akun.periksa_nama("nama", opsi.nama)
    token = auth.buat_token_api(con, nama)
    print(f"Token untuk '{nama}' (hanya tampil sekali, token lama tidak berlaku):", file=sys.stderr)
    print(token)
    return 0


def _impor(konfig, con, opsi) -> int:
    penyimpanan = PenyimpananLokal(konfig.dir_berkas)
    jumlah = impor.impor(con, penyimpanan, konfig.batas_unggah, opsi.berkas)
    if jumlah:
        print(f"Impor selesai dengan {jumlah} masalah (lihat di atas).", file=sys.stderr)
        return 1
    print("Impor selesai.")
    return 0


def _tiktok(konfig, con, opsi) -> int:
    isian = kunci_env.dari_env(opsi.env)["tiktok"]
    izin_tiktok.jalankan(konfig.data, isian, opsi.jaringan)
    return 0


def _youtube(konfig, con, opsi) -> int:
    isian = kunci_env.dari_env(opsi.env)["analitik"]
    izin_youtube.jalankan(konfig.data, isian, opsi.jaringan)
    return 0


def pengurai() -> argparse.ArgumentParser:
    utama = argparse.ArgumentParser(prog="kelola.py", description="Kelola dashboard konten.")
    sub = utama.add_subparsers(dest="perintah", required=True)
    sub.add_parser("siapkan", help="buat basis data").set_defaults(jalankan=_siapkan)
    akun = sub.add_parser("akun", help="buat akun")
    akun.add_argument("nama")
    akun.add_argument("--peran", choices=layanan_akun.PERAN, default="tim")
    akun.set_defaults(jalankan=_akun)
    for nama, fungsi, bantuan in (("sandi", _sandi, "ganti sandi"), ("token", _token, "buat token API")):
        perintah = sub.add_parser(nama, help=bantuan)
        perintah.add_argument("nama")
        perintah.set_defaults(jalankan=fungsi)
    isi = sub.add_parser("impor", help="impor benih planner")
    isi.add_argument("berkas")
    isi.set_defaults(jalankan=_impor)
    sub.add_parser("tiktok", help="beri izin akun TikTok").set_defaults(jalankan=_tiktok)
    sub.add_parser("youtube", help="beri izin YouTube Analytics").set_defaults(jalankan=_youtube)
    return utama


def main(argumen=None, env=None, jaringan=None) -> int:
    env = os.environ if env is None else env
    dibaca = pengurai().parse_args(argumen)
    opsi = argparse.Namespace(**vars(dibaca), env=env, jaringan=jaringan or Jaringan())
    try:
        konfig = dari_env(env)
        skema.siapkan(konfig)
        with db.sambungan(konfig.jalur_db) as con:
            return opsi.jalankan(konfig, con, opsi)
    except Galat as galat:
        print(galat.pesan, file=sys.stderr)
    except (OSError, RuntimeError, sqlite3.Error) as galat:
        print(f"Gagal: {galat}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
