"""Skema basis data, dibuat idempoten dengan PRAGMA user_version."""

from . import db
from .konfig import Konfig

VERSI = 2

AKUN = (
    """CREATE TABLE pengguna (
        id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT NOT NULL, nama_kunci TEXT NOT NULL UNIQUE,
        sandi_hash TEXT NOT NULL, peran TEXT NOT NULL CHECK (peran IN ('pemilik','tim')),
        aktif INTEGER NOT NULL DEFAULT 1, terakhir_masuk TEXT)""",
    """CREATE TABLE sesi (
        hash TEXT PRIMARY KEY, pengguna_id INTEGER NOT NULL REFERENCES pengguna(id) ON DELETE CASCADE,
        kedaluwarsa INTEGER NOT NULL)""",
    "CREATE TABLE token_api (nama_kunci TEXT PRIMARY KEY, nama TEXT NOT NULL, hash TEXT NOT NULL UNIQUE)",
)

ISI = (
    """CREATE TABLE konten (
        id INTEGER PRIMARY KEY AUTOINCREMENT, kode TEXT NOT NULL UNIQUE,
        bentuk TEXT NOT NULL CHECK (bentuk IN ('reels','feed','soal')), judul TEXT NOT NULL,
        tgl TEXT, jam TEXT NOT NULL, caption TEXT NOT NULL DEFAULT '', pin TEXT NOT NULL DEFAULT '',
        tags TEXT NOT NULL DEFAULT '', catatan TEXT NOT NULL DEFAULT '', arsip INTEGER NOT NULL DEFAULT 0,
        kelompok TEXT NOT NULL DEFAULT '', dari_id INTEGER REFERENCES konten(id))""",
    """CREATE TABLE tayang (
        konten_id INTEGER NOT NULL REFERENCES konten(id), platform TEXT NOT NULL CHECK (platform IN ('ig','tt','yt')),
        status TEXT NOT NULL DEFAULT 'Draf' CHECK (status IN ('Draf','Terjadwal','Sudah tayang')),
        link TEXT NOT NULL DEFAULT '', caption TEXT, pin TEXT, alasan TEXT NOT NULL DEFAULT '',
        PRIMARY KEY (konten_id, platform))""",
    """CREATE TABLE story (
        tgl TEXT PRIMARY KEY, jam TEXT NOT NULL, tema TEXT NOT NULL DEFAULT '', catatan TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'Draf' CHECK (status IN ('Draf','Terjadwal','Sudah tayang')),
        link TEXT NOT NULL DEFAULT '')""",
    """CREATE TABLE insight (
        id INTEGER PRIMARY KEY AUTOINCREMENT, konten_id INTEGER REFERENCES konten(id), platform TEXT,
        story_tgl TEXT REFERENCES story(tgl), dicatat TEXT NOT NULL, nilai TEXT NOT NULL,
        CHECK ((konten_id IS NULL) <> (story_tgl IS NULL)))""",
    """CREATE TABLE bank (
        id INTEGER PRIMARY KEY AUTOINCREMENT, jenis TEXT NOT NULL CHECK (jenis IN ('ide','ref')),
        judul TEXT NOT NULL, catatan TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '',
        bentuk TEXT, platform TEXT, asal TEXT NOT NULL DEFAULT '', kelompok TEXT NOT NULL DEFAULT '',
        dibuat TEXT NOT NULL)""",
    """CREATE TABLE iklan (
        id INTEGER PRIMARY KEY AUTOINCREMENT, judul TEXT NOT NULL, pesan_ke INTEGER NOT NULL DEFAULT 1,
        format TEXT NOT NULL DEFAULT 'Gambar', teks TEXT NOT NULL DEFAULT '',
        judul_iklan TEXT NOT NULL DEFAULT '', tombol TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '')""",
)

LAIN = (
    """CREATE TABLE kampanye (
        id INTEGER PRIMARY KEY CHECK (id = 1), nama TEXT NOT NULL DEFAULT '', tujuan TEXT NOT NULL DEFAULT '',
        pesan TEXT NOT NULL DEFAULT '[]', dana_harian INTEGER, lama_hari INTEGER,
        status TEXT NOT NULL DEFAULT 'Menunggu dana')""",
    "INSERT INTO kampanye (id) VALUES (1)",
    "CREATE TABLE aturan (fitur TEXT PRIMARY KEY, isi TEXT NOT NULL, oleh TEXT NOT NULL, kapan TEXT NOT NULL)",
    """CREATE TABLE pengikut (platform TEXT NOT NULL, tgl TEXT NOT NULL, jumlah INTEGER NOT NULL,
        PRIMARY KEY (platform, tgl))""",
    """CREATE TABLE evaluasi (
        id INTEGER PRIMARY KEY AUTOINCREMENT, dari TEXT NOT NULL, sampai TEXT NOT NULL, kelompok TEXT NOT NULL,
        konten_id INTEGER REFERENCES konten(id), alasan TEXT NOT NULL DEFAULT '', ide TEXT NOT NULL DEFAULT '')""",
    """CREATE TABLE berkas (
        id INTEGER PRIMARY KEY AUTOINCREMENT, kunci TEXT NOT NULL, nama TEXT NOT NULL, tipe TEXT NOT NULL,
        ukuran INTEGER NOT NULL, konten_id INTEGER REFERENCES konten(id), platform TEXT,
        story_tgl TEXT REFERENCES story(tgl), iklan_id INTEGER REFERENCES iklan(id) ON DELETE CASCADE, slot TEXT,
        CHECK ((konten_id IS NOT NULL) + (story_tgl IS NOT NULL) + (iklan_id IS NOT NULL) = 1))""",
    "CREATE INDEX berkas_kunci ON berkas (kunci)",
    "CREATE TABLE mini (kunci TEXT PRIMARY KEY, tipe TEXT NOT NULL, isi BLOB NOT NULL)",
    "CREATE INDEX insight_konten ON insight (konten_id, platform, dicatat)",
    "CREATE INDEX insight_story ON insight (story_tgl, dicatat)",
)


# Versi 2: status sambungan dan antrean hapus di R2. Hanya menambah tabel.
SAMBUNGAN = (
    """CREATE TABLE sambungan (
        nama TEXT PRIMARY KEY, keadaan TEXT NOT NULL DEFAULT '', identitas TEXT NOT NULL DEFAULT '',
        berhasil TEXT, galat TEXT NOT NULL DEFAULT '', peringatan TEXT NOT NULL DEFAULT '',
        data TEXT NOT NULL DEFAULT '{}')""",
    "CREATE TABLE r2_hapus (kunci TEXT PRIMARY KEY)",
)

# MIGRASI[n] menaikkan versi n menjadi n + 1.
MIGRASI = ((*AKUN, *ISI, *LAIN), SAMBUNGAN)


def siapkan(konfig: Konfig) -> None:
    konfig.data.mkdir(parents=True, exist_ok=True, mode=0o700)
    konfig.dir_berkas.mkdir(exist_ok=True, mode=0o700)
    with db.sambungan(konfig.jalur_db) as con:
        con.execute("PRAGMA journal_mode = WAL")
        with db.transaksi(con):
            _naikkan(con)


def _naikkan(con) -> None:
    versi = con.execute("PRAGMA user_version").fetchone()[0]
    if versi > VERSI:
        raise RuntimeError(f"Basis data versi {versi} lebih baru daripada kode (versi {VERSI}).")
    if versi == VERSI:
        return
    for langkah in MIGRASI[versi:VERSI]:
        for pernyataan in langkah:
            con.execute(pernyataan)
    con.execute(f"PRAGMA user_version = {VERSI}")
