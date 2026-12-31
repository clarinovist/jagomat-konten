"""Bentuk dasar sumber postingan otomatis: platformnya dan postingan yang dibawanya."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Sumber:
    platform: str
    penanda: str  # selama catatannya masih persis begini, konten itu dianggap salinan otomatis
    urai: Callable[[str], str | None]  # link -> kode postingan


@dataclass(frozen=True)
class Postingan:
    kode: str
    terbit: datetime  # WIB
    bentuk: str
    judul: str
    link: str
    caption: str = ""
