"""Galat yang pesannya boleh ditampilkan ke pengguna."""


class Galat(Exception):
    def __init__(self, status: int, pesan: str):
        super().__init__(pesan)
        self.status = status
        self.pesan = pesan


def tidak_ada(apa: str) -> Galat:
    return Galat(404, f"{apa} tidak ditemukan.")


# Kegagalan layanan luar hanya dicatat sebagai kode; pesannya tetap, tidak pernah memuat isi jawaban.
PESAN_LAYANAN = {
    "ditolak": "Kunci ditolak layanan.",
    "izin": "Izin kunci kurang untuk data ini.",
    "tidak_ketemu": "Kanal, akun, atau bucket tidak ditemukan.",
    "kuota": "Batas pemakaian layanan sedang habis. Dicoba lagi nanti.",
    "jaringan": "Layanan tidak bisa dihubungi. Dicoba lagi nanti.",
    "pengalihan": "Layanan mengalihkan permintaan, jadi tidak diikuti.",
    "jawaban": "Jawaban layanan tidak terbaca.",
    "permintaan": "Layanan menolak permintaan.",
    "dalam": "Terjadi kesalahan di server saat mengambil data.",
    "izin_analitik": "Izin YouTube Analytics belum diberikan atau sudah dicabut. Jalankan langkah izin di server.",
    "analitik_kosong": "Belum ada angka dari YouTube Analytics. Pastikan izinnya dari akun pemilik kanal.",
    "izin_tiktok": "Izin akun TikTok belum diberikan. Jalankan langkah izin di server.",
}


class GalatLayanan(Exception):
    def __init__(self, kode: str):
        super().__init__(kode)
        self.kode = kode
