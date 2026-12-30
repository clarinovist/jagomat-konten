"""Waktu WIB (UTC+7 tetap)."""

from datetime import datetime, timedelta, timezone

WIB = timezone(timedelta(hours=7), "WIB")


def sekarang() -> datetime:
    return datetime.now(WIB)


def hari_ini() -> str:
    return sekarang().date().isoformat()


def cap_waktu() -> str:
    return sekarang().isoformat(timespec="seconds")
