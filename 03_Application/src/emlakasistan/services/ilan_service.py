"""İlan getirme, arama ve ilan bilgisi (FR-03…FR-06). Bilgi yalnızca veritabanından gelir."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..domain.search import AramaSonucu, ilan_ara
from ..models import Ilan
from . import Bulunamadi

# FR-06'da sorulabilen alanlar
BILGI_ALANLARI = {"fiyat", "metrekare", "oda", "kat", "bina_yasi", "aidat", "ada", "parsel", "imar", "esya",
                  "otopark", "semt", "adres", "bulusma_noktasi", "tur", "islem", "durum"}


def ilan_getir(session: Session, ilan_no: int) -> Ilan:
    ilan = session.get(Ilan, ilan_no)
    if ilan is None:
        raise Bulunamadi("ILAN_YOK", f"{ilan_no} numaralı bir ilan bulamadım.")
    return ilan


def ara(session: Session, sartlar: dict) -> AramaSonucu:
    return ilan_ara(session.scalars(select(Ilan)).all(), sartlar)


def bilgi(ilan: Ilan, alanlar: list[str]) -> dict[str, object]:
    """İstenen alanların değerleri. Bilinmeyen veya boş alan None döner; asistan 'ilanda yok' der (FR-06)."""
    return {a: (getattr(ilan, a) if a in BILGI_ALANLARI else None) for a in alanlar}
