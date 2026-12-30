"""Penangan HTTP dasar: kepala keamanan, badan permintaan, dan balasan."""

import ipaddress
import json
import socket
import sys
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlsplit

from .galat import Galat

JSON_MAKS = 1024 * 1024
KURAS_MAKS = 16 * 1024 * 1024
KURAS_DETIK = 3
NAMA_COOKIE = "konten_sesi"
CSP = "default-src 'self'; img-src 'self' blob:; media-src 'self' blob:; frame-ancestors 'none'"


class Badan:
    """Aliran badan permintaan yang tidak bisa dibaca melewati Content-Length."""

    def __init__(self, aliran, panjang: int):
        self._aliran = aliran
        self.panjang = panjang
        self.sisa = panjang

    def read(self, jumlah: int) -> bytes:
        data = self._aliran.read1(min(jumlah, self.sisa)) if self.sisa else b""
        self.sisa -= len(data)
        return data


def _tolak_konstanta(nama: str):
    raise ValueError(nama)


class PenanganDasar(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 60
    badan: Badan | None = None

    def version_string(self) -> str:
        return "konten"

    def end_headers(self):
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        super().end_headers()

    # -- log: tanpa query, kepala, atau isi badan --
    def log_message(self, format, *args):
        pass

    def log_request(self, code="-", size="-"):
        if not self.server.aplikasi.konfig.catat_log:
            return
        jalur = getattr(self, "path", "").split("?", 1)[0][:200]
        aman = jalur.encode("unicode_escape").decode("ascii")
        metode = (self.command or "?")[:10]
        print(f"{self.ip_klien()} {metode} {aman} {int(code)}", file=sys.stderr, flush=True)

    # -- permintaan --
    def ip_klien(self) -> str:
        """X-Real-IP hanya dipercaya bila server berada di belakang proksi sendiri."""
        kepala = getattr(self, "headers", None)
        if self.server.aplikasi.konfig.proxy and kepala:
            try:
                return str(ipaddress.ip_address(kepala.get("X-Real-IP", "").strip()))
            except ValueError:
                pass
        return self.client_address[0]

    def siapkan_badan(self) -> None:
        """Atur self.badan dari Content-Length; None bila tidak ada badan."""
        self.badan = None
        nilai = self.headers.get_all("Content-Length", [])
        if self.headers.get("Transfer-Encoding"):
            self.close_connection = True
            raise Galat(400, "Permintaan harus memakai Content-Length.")
        if not nilai:
            return
        teks = nilai[0].strip()
        if len(set(nilai)) > 1 or not (teks.isascii() and teks.isdigit()) or len(teks) > 15:
            self.close_connection = True
            raise Galat(400, "Content-Length tidak sah.")
        self.badan = Badan(self.rfile, int(teks))

    def wajib_badan(self) -> Badan:
        if self.badan is None:
            raise Galat(400, "Permintaan harus memakai Content-Length.")
        return self.badan

    def baca_json(self) -> dict:
        badan = self.wajib_badan()
        if badan.panjang > JSON_MAKS:
            raise Galat(413, "Isi permintaan terlalu besar.")
        potongan = []
        while badan.sisa:
            data = badan.read(badan.sisa)
            if not data:
                raise Galat(400, "Permintaan terputus.")
            potongan.append(data)
        try:
            isi = json.loads(b"".join(potongan).decode("utf-8"), parse_constant=_tolak_konstanta)
        except (ValueError, RecursionError):
            raise Galat(400, "Isi permintaan bukan JSON yang sah.") from None
        if not isinstance(isi, dict):
            raise Galat(400, "Isi permintaan harus berupa objek JSON.")
        return isi

    def asal_sah(self) -> bool:
        """Penangkal CSRF: kepala X-Konten, dan Origin (bila ada) sama dengan Host."""
        if self.headers.get("X-Konten") != "1":
            return False
        asal = self.headers.get("Origin")
        if asal is None:
            return True
        try:
            bagian = urlsplit(asal)
        except ValueError:
            return False
        host = self.headers.get("Host", "")
        return bagian.scheme in ("http", "https") and bool(host) and bagian.netloc.lower() == host.lower()

    def token_sesi(self) -> str | None:
        for butir in self.headers.get("Cookie", "").split(";"):
            nama, _, nilai = butir.strip().partition("=")
            if nama == NAMA_COOKIE and nilai:
                return nilai
        return None

    def cookie_sesi(self, token: str, umur: int) -> tuple:
        aman = "; Secure" if self.server.aplikasi.konfig.https else ""
        isi = f"{NAMA_COOKIE}={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={umur}{aman}"
        return ("Set-Cookie", isi)

    # -- balasan --
    def mulai_balasan(self, status: int, header) -> None:
        """Badan yang belum dibaca membuat koneksi tidak bisa dipakai lagi."""
        if self.badan is not None and self.badan.sisa:
            self.close_connection = True
        self.send_response(status)
        for nama, nilai in header:
            self.send_header(nama, nilai)
        if self.close_connection:
            self.send_header("Connection", "close")
        self.end_headers()

    def kirim(self, status: int, isi: bytes, tipe: str, header=()) -> None:
        dasar = (("Content-Type", tipe), ("Content-Length", str(len(isi))))
        self.mulai_balasan(status, (*dasar, *header))
        self.wfile.write(isi)

    def kirim_json(self, status: int, objek: dict, header=()) -> None:
        isi = json.dumps(objek, ensure_ascii=False, separators=(",", ":")).encode("utf-8", "replace")
        tambahan = (("Cache-Control", "no-store"), *header)
        self.kirim(status, isi, "application/json; charset=utf-8", tambahan)

    def kuras_sisa(self) -> None:
        """Buang sisa unggahan sebentar, supaya peramban sempat membaca balasan galatnya."""
        badan = self.badan
        if badan is None or not badan.sisa:
            return
        try:
            self.wfile.flush()
            self.connection.shutdown(socket.SHUT_WR)
            self.connection.settimeout(KURAS_DETIK)
            sisa = min(badan.sisa, KURAS_MAKS)
            while sisa > 0:
                data = badan.read(min(sisa, 65536))
                if not data:
                    break
                sisa -= len(data)
        except OSError:
            pass
