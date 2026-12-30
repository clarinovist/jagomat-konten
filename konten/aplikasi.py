"""Perakitan server: konfigurasi, penyimpanan, pembatas, dan penanganan permintaan."""

import re
import sys
import threading
import traceback
from dataclasses import dataclass
from http.server import ThreadingHTTPServer
from urllib.parse import parse_qs

from . import auth, db, http_api, layanan_mini, skema
from .galat import Galat, tidak_ada
from .http_berkas import kirim_berkas, kirim_statis
from .http_dasar import PenanganDasar
from .jaringan import Jaringan
from .konfig import Konfig
from .konteks_sambungan import Konteks
from .layanan_sambungan import LayananSambungan
from .pembatas import Pembatas
from .penyimpanan import PenyimpananLokal
from .semua import semua, tafsir_sejak
from .tugas_latar import TugasLatar


@dataclass(frozen=True)
class Aplikasi:
    konfig: Konfig
    penyimpanan: PenyimpananLokal
    pembatas: Pembatas
    sambungan: LayananSambungan
    latar: TugasLatar | None = None


class Penangan(PenanganDasar):
    def do_GET(self):
        try:
            self.siapkan_badan()
            self._arahkan()
        except Galat as galat:
            self.kirim_json(galat.status, {"galat": galat.pesan})
        except (ConnectionError, TimeoutError):
            self.close_connection = True
            return
        except Exception as kejadian:
            self._galat_server(kejadian)
        self.kuras_sisa()

    do_POST = do_PUT = do_PATCH = do_DELETE = do_GET

    def _galat_server(self, kejadian):
        """Catat jenis dan letaknya saja; pesan galat bisa memuat isi permintaan."""
        jejak = "".join(traceback.format_tb(kejadian.__traceback__))
        print(f"Galat server {type(kejadian).__name__}:\n{jejak}", file=sys.stderr, flush=True)
        self.close_connection = True
        self.kirim_json(500, {"galat": "Terjadi kesalahan di server."})

    def _arahkan(self):
        jalur, _, query = self.path.partition("?")
        if self.command != "GET" and not self.asal_sah():
            raise Galat(403, "Permintaan ditolak: asal tidak dikenal.")
        if jalur == "/api" or jalur.startswith("/api/"):
            self._api(jalur, query)
        elif jalur.startswith("/berkas/"):
            self._berkas(jalur, query)
        elif self.command == "GET":
            kirim_statis(self, self.server.aplikasi.konfig.statis, jalur)
        else:
            raise tidak_ada("Alamat")

    def _wajib_masuk(self, con):
        """Bila ada Authorization, cookie diabaikan."""
        kepala = self.headers.get("Authorization")
        if kepala is not None:
            jenis, _, token = kepala.partition(" ")
            saya = auth.dari_token_api(con, token.strip()) if jenis.lower() == "bearer" else None
        else:
            token = self.token_sesi()
            saya = auth.dari_sesi(con, token) if token else None
        if saya is None:
            raise Galat(401, "Silakan masuk dulu.")
        return saya

    def _api(self, jalur, query):
        rute, args = http_api.cari(self.command, jalur)
        with db.sambungan(self.server.aplikasi.konfig.jalur_db) as con:
            saya = None if rute and rute.terbuka else self._wajib_masuk(con)
            if rute is None:
                raise tidak_ada("Alamat")
            data = self.baca_json() if rute.isi == "json" else {}
            isian = {k: v[0] for k, v in parse_qs(query, keep_blank_values=True).items()}
            sejak = tafsir_sejak(isian)  # sebelum aksi: query salah tidak boleh mengubah apa pun
            balasan = rute.aksi(http_api.Permintaan(self, con, saya, data, args, isian))
            hasil = balasan.data
            if hasil is None:
                aplikasi = self.server.aplikasi
                hasil = semua(con, saya, sejak, aplikasi.sambungan.tersambung(con), aplikasi.konfig.batas_unggah)
        self.kirim_json(200, hasil, balasan.header)

    def _berkas(self, jalur, query):
        aplikasi = self.server.aplikasi
        with db.sambungan(aplikasi.konfig.jalur_db) as con:
            self._wajib_masuk(con)
            cocok = re.fullmatch(r"/berkas/([0-9]{1,15})(/mini)?", jalur)
            if not cocok or self.command != "GET":
                raise tidak_ada("Berkas")
            if cocok.group(2):
                self._mini(con, int(cocok.group(1)))
                return
            unduh = parse_qs(query).get("unduh") == ["1"]
            kirim_berkas(self, con, aplikasi.penyimpanan, int(cocok.group(1)), unduh,
                         aplikasi.sambungan.pulihkan_berkas)

    def _mini(self, con, berkas_id: int):
        """no-cache karena gambar kecil bisa diganti di alamat yang sama."""
        tipe, isi = layanan_mini.ambil(con, berkas_id)
        self.kirim(200, isi, tipe, (("Cache-Control", "private, no-cache"),))


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, aplikasi: Aplikasi):
        self.aplikasi = aplikasi
        super().__init__((aplikasi.konfig.host, aplikasi.konfig.port), Penangan)

    def server_close(self):
        super().server_close()
        self.aplikasi.sambungan.konteks.berhenti.set()
        if self.aplikasi.latar:
            self.aplikasi.latar.berhenti()

    def handle_error(self, request, client_address):
        jenis = sys.exception()
        if not isinstance(jenis, (ConnectionError, TimeoutError)):
            print(f"Galat koneksi: {type(jenis).__name__}", file=sys.stderr, flush=True)


def buat_server(konfig: Konfig, isian: dict | None = None, jaringan=None,
                latar: bool = False) -> Server:
    """isian: kunci sambungan dari kunci_env.dari_env. latar=True menyalakan tarikan berkala."""
    skema.siapkan(konfig)
    penyimpanan = PenyimpananLokal(konfig.dir_berkas)
    konteks = Konteks(jaringan or Jaringan(), konfig.jalur_db, konfig.data, penyimpanan,
                      threading.Event())
    layanan = LayananSambungan(konteks, isian or {})
    layanan.siapkan()
    tugas = TugasLatar(layanan) if latar else None
    server = Server(Aplikasi(konfig, penyimpanan, Pembatas(), layanan, tugas))
    if tugas:
        tugas.mulai()
    return server
