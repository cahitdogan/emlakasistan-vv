"""Girdi doğrulama (NFR-04). Geçersiz girdi, neyin yanlış olduğunu söyleyen bir GirdiHatasi ile reddedilir."""
import re

TELEFON_RE = re.compile(r"05\d{9}")
METIN_MIN, METIN_MAX = 1, 1000
AD_MIN, AD_MAX = 2, 50
SES_MIN_SN, SES_MAX_SN = 0.5, 60.0


class GirdiHatasi(ValueError):
    def __init__(self, alan: str, mesaj: str):
        super().__init__(mesaj)
        self.alan = alan
        self.mesaj = mesaj


def telefon_dogrula(telefon: str) -> str:
    """Boşluk ve tireler atılır; sonuç 05 ile başlayan 11 rakam olmalıdır."""
    sade = re.sub(r"[\s\-]", "", telefon or "")
    if not TELEFON_RE.fullmatch(sade):
        raise GirdiHatasi("telefon", "Telefon numarası 05 ile başlayan 11 haneli bir numara olmalı.")
    return sade


def ad_dogrula(ad: str) -> str:
    sade = " ".join((ad or "").split())
    if not AD_MIN <= len(sade) <= AD_MAX:
        raise GirdiHatasi("ad", f"Ad {AD_MIN} ile {AD_MAX} karakter arasında olmalı.")
    if not all(ch.isalpha() or ch == " " for ch in sade):
        raise GirdiHatasi("ad", "Ad yalnızca harf ve boşluk içerebilir.")
    return sade


def metin_dogrula(metin: str) -> str:
    if not METIN_MIN <= len((metin or "").strip()) <= METIN_MAX:
        raise GirdiHatasi("metin", f"Metin {METIN_MIN} ile {METIN_MAX} karakter arasında olmalı.")
    return metin.strip()


def ses_dogrula(sure_sn: float) -> float:
    if not SES_MIN_SN <= sure_sn <= SES_MAX_SN:
        raise GirdiHatasi("ses", "Ses kaydı 0,5 ile 60 saniye arasında olmalı.")
    return sure_sn


def ilan_no_dogrula(ilan_no: str | int) -> int:
    s = str(ilan_no).strip()
    if not s.isdigit() or not s.isascii():
        raise GirdiHatasi("ilan_no", "İlan numarası yalnızca rakamlardan oluşmalı.")
    return int(s)
