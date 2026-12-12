"""Boş randevu saatlerini bulma ve önerilecek saatleri seçme (FR-07, Technical_Decisions Y-01)."""
from collections.abc import Iterable
from datetime import date, datetime, time

from .rules import DILIM, RANDEVU_SURESI, Aralik, birlestir, cakisiyor_mu, zaman_ihlali

ONERI_SAYISI = 3


def bos_baslangiclar(araliklar: Iterable[Aralik], dolu: Iterable[datetime], simdi: datetime) -> list[datetime]:
    """Müsait aralıklar içinde BR-01 ve BR-02'ye uyan bütün başlangıçlar, kronolojik."""
    araliklar, dolu = birlestir(araliklar), list(dolu)  # CR-01: uç uca aralıklar tek aralık
    sonuc = []
    for a in araliklar:
        t = a.bas_dt
        while t + RANDEVU_SURESI <= a.bit_dt:
            if zaman_ihlali(t, simdi, araliklar) is None and not cakisiyor_mu(t, dolu):
                sonuc.append(t)
            t += DILIM
    return sorted(set(sonuc))


def onerilecek_saatler(bos: list[datetime], gun: date | None = None, saat: time | None = None,
                       adet: int = ONERI_SAYISI) -> list[datetime]:
    """Y-01: (a) zaman yok → en erken; (b) yalnızca gün → o günün en erkenleri;
    (c) gün ve saat → saat boşsa yalnızca o, değilse o güne ait en yakın saatler. Sonuç her zaman kronolojik."""
    if gun is not None:
        bos = [t for t in bos if t.date() == gun]
    if gun is None or saat is None:
        return bos[:adet]
    hedef = datetime.combine(gun, saat)
    if hedef in bos:
        return [hedef]
    en_yakin = sorted(bos, key=lambda t: (abs(t - hedef), t))[:adet]
    return sorted(en_yakin)
