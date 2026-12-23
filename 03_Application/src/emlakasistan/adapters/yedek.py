"""Servis zinciri: ilk servis çalışmazsa sıradakine geçer ve çalışmayanı kısa süre atlar."""
import logging
import time
from collections.abc import Callable

log = logging.getLogger("emlakasistan.yedek")

KALAN: dict[str, int] = {}  # Groq'un son cevabında bildirdiği günlük kalan istek: {"anlama": …, "cevap": …}


def kalan_yaz(is_adi: str, basliklar) -> None:
    deger = basliklar.get("x-ratelimit-remaining-requests", "")
    if deger.isdigit():
        KALAN[is_adi] = int(deger)


class YedekZinciri:
    ATLAMA_SN = 60  # hata veren servis bu süre boyunca en sona alınır; her turda yeniden beklenmez

    def __init__(self, zincir: list):
        self.zincir = zincir
        self._atla = [0.0] * len(zincir)

    def _dene(self, islem: Callable, hata: type[Exception]):
        simdi = time.monotonic()
        # sorted sırayı korur: çalışan servisler önce, yakın zamanda hata verenler sonra
        sira = sorted(range(len(self.zincir)), key=lambda i: self._atla[i] > simdi)
        son: Exception = hata("tanımlı servis yok")
        for i in sira:
            try:
                sonuc = islem(self.zincir[i])
            except hata as e:
                self._atla[i] = time.monotonic() + self.ATLAMA_SN
                log.warning("%s hata verdi: %s", type(self.zincir[i]).__name__, e)
                son = e
            else:
                self._atla[i] = 0.0
                return sonuc
        raise son
