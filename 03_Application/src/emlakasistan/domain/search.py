"""Şartlara göre ilan arama ve sonuç yoksa engelleyen şartı bulma (FR-03, FR-05, BR-05; Y-05, Y-06)."""
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

SONUC_SAYISI = 3
# Kesin şartlar ve sabit değerlendirme sırası (Y-06)
SART_SIRASI = ["tur", "islem", "semt", "oda", "max_fiyat"]
SART_ADI = {"tur": "ilan türü", "islem": "kiralık veya satılık olması", "semt": "semt", "oda": "oda sayısı",
            "max_fiyat": "bütçe (en yüksek fiyat)"}


def tr_kucuk(s: str) -> str:
    return s.replace("I", "ı").replace("İ", "i").lower().strip()


def _uyar(ilan: Any, sart: str, deger: Any) -> bool:
    if sart == "max_fiyat":
        return ilan.fiyat <= deger
    alan = getattr(ilan, sart)
    return alan is not None and tr_kucuk(str(alan)) == tr_kucuk(str(deger))


def _filtrele(ilanlar: list, sartlar: dict) -> list:
    return [i for i in ilanlar if all(_uyar(i, s, d) for s, d in sartlar.items())]


@dataclass
class AramaSonucu:
    ilanlar: list = field(default_factory=list)
    engelleyenler: list[str] = field(default_factory=list)  # tek başına kaldırılınca sonuç veren şartlar

    @property
    def bos(self) -> bool:
        return not self.ilanlar


def ilan_ara(ilanlar: Iterable, sartlar: dict, adet: int = SONUC_SAYISI) -> AramaSonucu:
    """Yalnızca aktif ilanlar; fiyata göre artan, eşitlikte ilan numarasına göre (Y-05). Şartlar esnetilmez."""
    aktif = [i for i in ilanlar if i.durum == "aktif"]
    sartlar = {k: v for k, v in sartlar.items() if v not in (None, "") and k in SART_SIRASI}
    uyan = sorted(_filtrele(aktif, sartlar), key=lambda i: (i.fiyat, i.ilan_no))
    if uyan:
        return AramaSonucu(ilanlar=uyan[:adet])
    engelleyenler = []
    for sart in (s for s in SART_SIRASI if s in sartlar):
        kalan = {k: v for k, v in sartlar.items() if k != sart}
        if _filtrele(aktif, kalan):
            engelleyenler.append(sart)
    return AramaSonucu(engelleyenler=engelleyenler[:2])


def sebep_cumlesi(sonuc: AramaSonucu) -> str:
    if not sonuc.engelleyenler:
        return "Söylediğiniz şartların hepsine birden uyan bir ilan yok."
    adlar = " ve ".join(SART_ADI[s] for s in sonuc.engelleyenler)
    return f"Bu şartlara uyan ilan yok; sonucu {adlar} daraltıyor. İsterseniz bu şartı değiştirebilirsiniz."
