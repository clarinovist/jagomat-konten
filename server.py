#!/usr/bin/env python3
"""Titik masuk server dashboard konten."""

import os
import signal
import sys

from konten.aplikasi import buat_server
from konten.galat import Galat
from konten.konfig import dari_env
from konten.kunci_env import dari_env as kunci_dari_env


def _berhenti(*_):
    """docker stop mengirim SIGTERM; tutup dengan jalur yang sama seperti Ctrl+C."""
    raise KeyboardInterrupt


def main() -> int:
    try:
        konfig = dari_env(os.environ)
        server = buat_server(konfig, kunci_dari_env(os.environ), latar=True)
    except (Galat, OSError, RuntimeError) as galat:
        print(f"Server tidak bisa dijalankan: {galat}", file=sys.stderr)
        return 1
    host, port = server.server_address[:2]
    print(f"Dashboard konten di http://{host}:{port} (data: {konfig.data})", flush=True)
    signal.signal(signal.SIGTERM, _berhenti)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
