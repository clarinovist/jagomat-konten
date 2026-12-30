"""Klien S3 kecil untuk Cloudflare R2 (AWS Signature V4), path-style, region auto."""

import datetime as dt
import hashlib
import hmac
import time
import xml.etree.ElementTree as ET
from urllib.parse import quote

from .galat import GalatLayanan
from .jaringan import BATAS_JAWABAN, kode_http, susun_query

REGION = "auto"
ALGORITMA = "AWS4-HMAC-SHA256"
HASH_KOSONG = hashlib.sha256(b"").hexdigest()
BLOK = 1024 * 1024
HALAMAN_MAKS = 200
TIMEOUT_DETIK = 120


def _hmac(kunci: bytes, pesan: str) -> bytes:
    return hmac.new(kunci, pesan.encode("utf-8"), hashlib.sha256).digest()


def tandatangani(metode, jalur, query, header: dict, hash_isi, id_kunci, rahasia) -> str:
    """Nilai header Authorization. jalur sudah dienkode; header memuat host dan x-amz-date."""
    waktu = header["x-amz-date"]
    baris = sorted((k.lower(), " ".join(v.split())) for k, v in header.items())
    daftar = ";".join(k for k, _ in baris)
    isi = "".join(f"{k}:{v}\n" for k, v in baris)
    kanonik = "\n".join((metode, jalur, susun_query(query), isi, daftar, hash_isi))
    lingkup = f"{waktu[:8]}/{REGION}/s3/aws4_request"
    sidik = hashlib.sha256(kanonik.encode("utf-8")).hexdigest()
    kunci = _hmac(("AWS4" + rahasia).encode("utf-8"), waktu[:8])
    for bagian in (REGION, "s3", "aws4_request"):
        kunci = _hmac(kunci, bagian)
    tanda = _hmac(kunci, "\n".join((ALGORITMA, waktu, lingkup, sidik))).hex()
    return f"{ALGORITMA} Credential={id_kunci}/{lingkup}, SignedHeaders={daftar}, Signature={tanda}"


def _ukuran_dan_hash(berkas) -> tuple[int, str]:
    sidik, ukuran = hashlib.sha256(), 0
    for blok in iter(lambda: berkas.read(BLOK), b""):
        sidik.update(blok)
        ukuran += len(blok)
    berkas.seek(0)
    return ukuran, sidik.hexdigest()


def _urai_daftar(isi: bytes) -> tuple[dict, str | None]:
    """({kunci: ukuran}, penanda halaman berikutnya). DTD/entity dan UTF-16 ditolak."""
    kecil = isi.lower()
    if b"\x00" in isi or b"<!doctype" in kecil or b"<!entity" in kecil:
        raise GalatLayanan("jawaban")
    objek, terpotong, lanjut = {}, False, None
    try:
        for simpul in ET.fromstring(isi):
            nama = simpul.tag.rsplit("}", 1)[-1]
            if nama == "IsTruncated":
                terpotong = simpul.text == "true"
            elif nama == "NextContinuationToken":
                lanjut = simpul.text
            elif nama == "Contents":
                kolom = {c.tag.rsplit("}", 1)[-1]: c.text or "" for c in simpul}
                objek[kolom["Key"]] = int(kolom["Size"])
    except (ET.ParseError, KeyError, ValueError):
        raise GalatLayanan("jawaban") from None
    return objek, lanjut if terpotong else None


class KlienS3:
    def __init__(self, jaringan, kunci, jam=time.time):
        """kunci: KunciR2 yang sudah tervalidasi."""
        self._jaringan, self._kunci, self._jam = jaringan, kunci, jam
        self._host = f"{kunci.id_akun}.r2.cloudflarestorage.com"

    def _kirim(self, metode, objek="", query=(), badan=None, panjang=0, hash_isi=HASH_KOSONG,
               ke=None, batas=BATAS_JAWABAN):
        nama = self._kunci.bucket + ("/" + objek if objek else "")
        jalur = "/" + quote(nama, safe="/-_.~")
        waktu = dt.datetime.fromtimestamp(self._jam(), dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        header = {"host": self._host, "x-amz-content-sha256": hash_isi, "x-amz-date": waktu}
        tanda = tandatangani(metode, jalur, query, header, hash_isi,
                             self._kunci.id_kunci, self._kunci.rahasia)
        header = {**header, "Authorization": tanda, "Content-Length": str(panjang)}
        jawaban = self._jaringan.minta(metode, self._host, jalur, query=query, header=header,
                                       badan=badan, ke=ke, batas=batas, timeout=TIMEOUT_DETIK)
        if jawaban.status >= 300:
            # Di S3, 400 dan 403 hampir selalu berarti kunci atau izinnya.
            raise GalatLayanan("ditolak" if jawaban.status in (400, 403) else kode_http(jawaban.status))
        return jawaban

    def tulis(self, objek: str, berkas) -> None:
        """berkas: objek berkas biner yang bisa seek."""
        ukuran, sidik = _ukuran_dan_hash(berkas)
        self._kirim("PUT", objek, badan=berkas, panjang=ukuran, hash_isi=sidik)

    def baca(self, objek: str) -> bytes:
        """Untuk objek kecil."""
        return self._kirim("GET", objek).isi

    def unduh(self, objek: str, ke, batas: int) -> None:
        self._kirim("GET", objek, ke=ke, batas=batas)

    def hapus(self, objek: str) -> None:
        self._kirim("DELETE", objek)

    def daftar(self, awalan: str) -> dict[str, int]:
        hasil, lanjut = {}, None
        for _ in range(HALAMAN_MAKS):
            query = (("list-type", "2"), ("prefix", awalan))
            if lanjut:
                query = (*query, ("continuation-token", lanjut))
            objek, lanjut = _urai_daftar(self._kirim("GET", query=query).isi)
            hasil.update(objek)
            if not lanjut:
                return hasil
        raise GalatLayanan("jawaban")
