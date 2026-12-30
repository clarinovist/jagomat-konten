"""Salin berkas lokal dari benih ke penyimpanan."""

from contextlib import contextmanager
from pathlib import Path

from . import berkas, db
from .jenis_berkas import PANJANG_KEPALA, kenali
from .konfig import BatasUnggah

POTONGAN = 256 * 1024


class Penyalin:
    """Jalur yang sama disalin sekali saja selama satu impor."""

    def __init__(self, con, penyimpanan, batas: BatasUnggah, dasar: Path, lapor):
        self._con = con
        self._penyimpanan = penyimpanan
        self._batas = batas
        self._dasar = dasar
        self._lapor = lapor
        self._tersimpan: dict[Path, dict] = {}
        self._baru: dict[Path, dict] = {}
        self.jumlah_masalah = 0

    def masalah(self, pesan: str) -> None:
        self.jumlah_masalah += 1
        self._lapor(f"MASALAH: {pesan}")

    def banyak(self, daftar, untuk: str) -> list[dict]:
        return [hasil for jalur in daftar or [] if (hasil := self._satu(jalur, untuk))]

    @contextmanager
    def transaksi(self, con):
        """Salinan baru dianggap terpakai hanya bila transaksinya berhasil."""
        with db.transaksi(con):
            yield
        self._tersimpan = {**self._tersimpan, **self._baru}

    def buang_tak_terpakai(self) -> None:
        """Panggil setelah tiap butir: hapus salinan yang tidak dipakai baris mana pun."""
        kunci = [isi["kunci"] for isi in self._baru.values()]
        self._baru = {}
        berkas.bersihkan(self._con, self._penyimpanan, kunci)

    def _satu(self, teks, untuk: str) -> dict | None:
        """Berkas bermasalah dicatat tanpa membatalkan butirnya."""
        if not isinstance(teks, str) or not teks:
            self.masalah(f"{untuk}: jalur berkas tidak sah.")
            return None
        try:
            jalur = self._dasar / Path(teks).expanduser()
            ada = self._tersimpan.get(jalur) or self._baru.get(jalur)
            if ada:
                return ada
            lampiran = self._salin(jalur)
        except FileNotFoundError:
            self.masalah(f"{untuk}: berkas tidak ditemukan: {teks}")
            return None
        except (OSError, ValueError, RuntimeError) as galat:
            self.masalah(f"{untuk}: berkas gagal disalin ({galat}): {teks}")
            return None
        self._baru = {**self._baru, jalur: lampiran}
        return lampiran

    def _salin(self, jalur: Path) -> dict:
        with open(jalur, "rb") as sumber:
            tipe = kenali(sumber.read(PANJANG_KEPALA))
            if not tipe:
                raise ValueError("jenis berkas tidak didukung")
            if jalur.stat().st_size > self._batas.untuk(tipe):
                raise ValueError("berkas terlalu besar")
            sumber.seek(0)
            kunci, ukuran = self._penyimpanan.simpan(iter(lambda: sumber.read(POTONGAN), b""))
        nama = berkas.nama_aman(jalur.name, tipe)
        return {"kunci": kunci, "nama": nama, "tipe": tipe, "ukuran": ukuran}
