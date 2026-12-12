"""Enjekte edilebilir saat (Technical_Decisions 4.5, Y-04).

Uygulama "şimdi"yi doğrudan okumaz. Bütün zamanlar Türkiye saatinde, saat dilimi bilgisi olmayan (naive)
datetime olarak tutulur; Türkiye yaz saati uygulamadığı için bu güvenlidir.
"""
from datetime import datetime, timedelta
from typing import Protocol
from zoneinfo import ZoneInfo

ISTANBUL = ZoneInfo("Europe/Istanbul")


class Clock(Protocol):
    def now(self) -> datetime: ...


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(ISTANBUL).replace(tzinfo=None, microsecond=0)


class FixedClock:
    """Testlerde kullanılan, elle ilerletilebilen saat."""

    def __init__(self, at: datetime):
        self._at = at

    def now(self) -> datetime:
        return self._at

    def set(self, at: datetime) -> None:
        self._at = at

    def advance(self, **kwargs: float) -> None:
        self._at += timedelta(**kwargs)
