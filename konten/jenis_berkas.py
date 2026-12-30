"""Kenali jenis berkas dari isi awalnya, bukan dari nama."""

PANJANG_KEPALA = 32
BUKAN_VIDEO = {b"heic", b"heix", b"hevc", b"heim", b"heis", b"mif1", b"msf1", b"avif", b"avis", b"M4A ", b"M4B "}
AKHIRAN = {
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/webp": "webp",
    "video/mp4": "mp4",
    "video/quicktime": "mov",
}


def kenali(kepala: bytes) -> str | None:
    if kepala.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if kepala.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if kepala[:4] == b"RIFF" and kepala[8:12] == b"WEBP":
        return "image/webp"
    merek = kepala[8:12]
    if kepala[4:8] != b"ftyp" or len(merek) < 4 or merek in BUKAN_VIDEO:
        return None
    return "video/quicktime" if merek == b"qt  " else "video/mp4"
