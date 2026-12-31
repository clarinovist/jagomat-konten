"""Video yang sama sering tayang di beberapa platform dengan caption yang sama. Modul ini mencari konten
yang sudah ada untuk sebuah postingan, supaya tidak menjadi konten kedua."""

from datetime import date, timedelta

from .daftar_sumber import kunci_link
from .hasil import TAYANG

JARAK_HARI = 3  # selisih terbesar antara jadwal konten dan waktu terbit postingan
MIN_AWALAN = 20  # caption yang lebih pendek dari ini terlalu umum untuk dicocokkan
EKOR = " .…"  # tanda elipsis di ujung caption yang terpotong


def _rapikan(teks: str | None) -> str:
    """Spasi dan baris digabung, tanpa beda huruf besar/kecil, tanpa elipsis di ujung."""
    return " ".join((teks or "").split()).rstrip(EKOR).casefold()


def serupa(satu: str | None, lain: str | None) -> bool:
    """Salah satu awalan dari yang lain (TikTok memotong caption)."""
    pendek, panjang = sorted((_rapikan(satu), _rapikan(lain)), key=len)
    return len(pendek) >= MIN_AWALAN and panjang.startswith(pendek)


def _calon(con, platform: str, tgl: date) -> list:
    """Konten di sekitar tgl, termasuk arsip, yang sudah tayang di platform LAIN."""
    sql = """SELECT k.id, k.caption, k.tgl, k.arsip FROM konten k
             WHERE k.bentuk <> 'soal' AND k.tgl BETWEEN ? AND ? AND EXISTS (
                 SELECT 1 FROM tayang t WHERE t.konten_id = k.id AND t.platform <> ?
                 AND t.status = ? AND t.link <> '')"""
    jarak = timedelta(days=JARAK_HARI)
    return con.execute(sql, ((tgl - jarak).isoformat(), (tgl + jarak).isoformat(), platform, TAYANG)).fetchall()


def _tayang(con, konten_id: int) -> list:
    sql = "SELECT platform, link, caption FROM tayang WHERE konten_id = ?"
    return con.execute(sql, (konten_id,)).fetchall()


def _terisi(sumber, tayang: list) -> bool:
    """True bila link platform ini sudah menunjuk sebuah postingan."""
    return any(t["platform"] == sumber.platform and t["link"] and sumber.urai(t["link"]) for t in tayang)


def _cocok(con, sumber, konten, caption: str) -> bool:
    """False bila link platform ini sudah menunjuk postingan lain."""
    tayang = _tayang(con, konten["id"])
    if _terisi(sumber, tayang):
        return False
    return any(serupa(teks, caption) for teks in (konten["caption"], *(t["caption"] for t in tayang)))


def _pemegang(con, arsip: list[int], platform: str) -> list[int]:
    """Konten aktif yang sudah tayang dengan postingan platform LAIN yang juga dimiliki arsip itu."""
    dicari = {kunci_link(t["platform"], t["link"])
              for nomor in arsip for t in _tayang(con, nomor) if t["link"] and t["platform"] != platform}
    sql = """SELECT t.konten_id, t.platform, t.link FROM tayang t JOIN konten k ON k.id = t.konten_id
             WHERE k.arsip = 0 AND t.status = ? AND t.link <> '' AND t.platform <> ?"""
    baris = con.execute(sql, (TAYANG, platform))
    return sorted({b["konten_id"] for b in baris if kunci_link(b["platform"], b["link"]) in dicari})


def _dari_arsip(con, sumber, cocok: list, tgl: date) -> int | None:
    """Hanya arsip yang cocok. Bila postingannya sudah dipegang konten aktif, ke sanalah (None bila
    pemegangnya ganda atau platform ini di sana sudah terisi). Kalau tidak, arsip yang tgl-nya
    terdekat (lalu id terkecil): yang sudah diarsipkan tim tidak muncul lagi lewat platform lain."""
    pemegang = _pemegang(con, [k["id"] for k in cocok], sumber.platform)
    if not pemegang:
        return min(cocok, key=lambda k: (abs(date.fromisoformat(k["tgl"]) - tgl), k["id"]))["id"]
    if len(pemegang) > 1 or _terisi(sumber, _tayang(con, pemegang[0])):
        return None
    return pemegang[0]


def cari(con, sumber, p) -> int | None:
    """ID konten tempat postingan ini ditautkan; None berarti dibuat konten baru."""
    tgl = p.terbit.date()
    cocok = [k for k in _calon(con, sumber.platform, tgl) if _cocok(con, sumber, k, p.caption)]
    aktif = [k["id"] for k in cocok if not k["arsip"]]
    if aktif:
        return aktif[0] if len(aktif) == 1 else None
    return _dari_arsip(con, sumber, cocok, tgl) if cocok else None
