"""Layanan luar tiruan (pengganti konten.jaringan.Jaringan) dan nilai kunci sintetis."""

import hashlib
import json
import threading
import time
from dataclasses import dataclass

from bantu import KasusServer
from konten import token_analitik, token_tiktok
from konten.galat import GalatLayanan
from konten.jaringan import Jawaban
from konten.kunci_env import dari_env

RAHASIA = {
    "KONTEN_R2_ID_KUNCI": "idkunciUJI0000000000",
    "KONTEN_R2_RAHASIA": "rahasiaR2-UJI-palsu-000000",
    "KONTEN_YT_KUNCI": "kunciYT-UJI-palsu-00000000",
    "KONTEN_IG_TOKEN": "tokenIG-UJI-palsu-000000000",
    "KONTEN_META_TOKEN": "tokenMeta-UJI-palsu-0000000",
    "KONTEN_YA_RAHASIA": "GOCSPX-UJI-palsu-000000",
    "KONTEN_TT_KUNCI": "kunciTTujiPalsu000000",
    "KONTEN_TT_RAHASIA": "rahasiaTT-UJI-palsu-000000",
}
# Bentuk token TikTok memuat "!" dan "*".
TOKEN_TT = {"akses": "act.UJI-palsu-akses!0001*va", "segar": "rft.UJI-palsu-segar!0001*va"}
TOKEN_YA = {"akses": "ya29.UJI-palsu-akses-0001", "segar": "1//UJI-palsu-segar-0001"}
ENV = {
    **RAHASIA,
    "KONTEN_R2_ID_AKUN": "0123456789abcdef" * 2,
    "KONTEN_YT_KANAL": "@kanaluji",
    "KONTEN_YA_ID": "123456789012-ujipalsu0000000000.apps.googleusercontent.com",
    "KONTEN_META_AKUN": "act_1234567",
}


@dataclass(frozen=True)
class Panggilan:
    metode: str
    host: str
    jalur: str
    query: dict
    header: dict
    badan: bytes = b""


class R2Tiruan:
    """Bucket di memori. mati=True meniru gangguan; status memaksa penolakan."""

    def __init__(self):
        self.objek: dict[str, bytes] = {}
        self.mati = False
        self.status = None
        self.per_halaman = 1000

    def minta(self, panggilan: Panggilan, badan, ke) -> Jawaban:
        if self.mati:
            raise GalatLayanan("jaringan")
        if self.status:
            return Jawaban(self.status, b"<Error><Code>AccessDenied</Code></Error>")
        nama = panggilan.jalur.split("/", 2)[2] if panggilan.jalur.count("/") > 1 else ""
        if panggilan.metode == "PUT":
            return self._tulis(nama, panggilan.header, badan)
        if panggilan.metode == "DELETE":
            self.objek.pop(nama, None)
            return Jawaban(204, b"")
        if not nama:
            return self._daftar(panggilan.query)
        if nama not in self.objek:
            return Jawaban(404, b"")
        if ke is None:
            return Jawaban(200, self.objek[nama])
        ke.write(self.objek[nama])
        return Jawaban(200, b"")

    def _tulis(self, nama: str, header: dict, badan) -> Jawaban:
        isi = badan.read()
        cocok = (header["x-amz-content-sha256"] == hashlib.sha256(isi).hexdigest()
                 and header["Content-Length"] == str(len(isi)))
        if not cocok:
            return Jawaban(400, b"")
        self.objek = {**self.objek, nama: isi}
        return Jawaban(200, b"")

    def _daftar(self, query: dict) -> Jawaban:
        semua = sorted(n for n in self.objek if n.startswith(query["prefix"]))
        awal = int(query.get("continuation-token", 0))
        akhir = awal + self.per_halaman
        butir = "".join(f"<Contents><Key>{n}</Key><Size>{len(self.objek[n])}</Size></Contents>"
                        for n in semua[awal:akhir])
        lanjut = (f"<IsTruncated>true</IsTruncated><NextContinuationToken>{akhir}</NextContinuationToken>"
                  if akhir < len(semua) else "<IsTruncated>false</IsTruncated>")
        isi = f'<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">{butir}{lanjut}</ListBucketResult>'
        return Jawaban(200, isi.encode())


class Tiruan:
    """rute[(host, jalur)] = objek | bytes | (status, objek) | fungsi(panggilan) -> salah satu itu."""

    def __init__(self):
        self.panggilan: list[Panggilan] = []
        self.r2 = R2Tiruan()
        self.rute: dict = {}
        self._kunci = threading.Lock()

    def pasang(self, host: str, jalur: str, jawaban) -> None:
        self.rute = {**self.rute, (host, jalur): jawaban}

    def ke(self, host: str) -> list[Panggilan]:
        return [p for p in self.panggilan if p.host.endswith(host)]

    def minta(self, metode, host, jalur, *, query=(), header=None, badan=None, ke=None, **_):
        panggilan = Panggilan(metode, host, jalur, dict(query), dict(header or {}),
                              badan if isinstance(badan, bytes) else b"")
        with self._kunci:
            self.panggilan.append(panggilan)
        if host.endswith(".r2.cloudflarestorage.com"):
            return self.r2.minta(panggilan, badan, ke)
        jawaban = self.rute.get((host, jalur), (404, {}))
        if callable(jawaban):
            jawaban = jawaban(panggilan)
        status, isi = jawaban if isinstance(jawaban, tuple) else (200, jawaban)
        return Jawaban(status, isi if isinstance(isi, bytes) else json.dumps(isi).encode())


class KasusSambungan(KasusServer):
    env: dict = ENV

    def setUp(self):
        self.tiruan = Tiruan()
        super().setUp()
        self.layanan = self.server.aplikasi.sambungan

    def argumen_server(self) -> dict:
        return {"isian": dari_env(self.env), "jaringan": self.tiruan}

    def status(self, klien, nama: str) -> dict:
        return self.ok(klien, "GET", "/api/sambungan")["sambungan"][nama]

    def izinkan_tiktok(self, akses_sisa: int = 3600, segar_sisa: int = 180 * 86400,
                       kunci: str = ENV["KONTEN_TT_KUNCI"]) -> None:
        """Berkas token seperti sesudah `kelola.py tiktok`; sisa umur dalam detik."""
        kini = int(time.time())
        token = token_tiktok.Token(token_tiktok.asal(kunci), TOKEN_TT["akses"], kini + akses_sisa,
                                   TOKEN_TT["segar"], kini + segar_sisa)
        token_tiktok.simpan(self.konfig.data, token)

    def izinkan_analitik(self) -> None:
        """Berkas izin seperti sesudah `kelola.py youtube`."""
        token_analitik.simpan(self.konfig.data, dari_env(ENV)["analitik"].nilai, TOKEN_YA["segar"])

    def ambil(self, klien, nama: str) -> dict:
        return self.ok(klien, "POST", f"/api/sambungan/{nama}/ambil")["sambungan"][nama]
