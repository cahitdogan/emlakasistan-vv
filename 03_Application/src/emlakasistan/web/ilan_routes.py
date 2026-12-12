"""Salt okunur ilan API'si: numarayla getirme ve şartlara göre arama (FR-03, FR-05). NFR-01 performans testi
(k6) bu uç noktaları ölçer; görüşme ekranındaki ilan kartları da bu bilgiyle aynı servisten beslenir."""
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..domain.validation import ilan_no_dogrula
from ..services import ilan_service
from .deps import get_session

# NFR-04: geçersiz tür/işlem değeri boş sonuç yerine 422 döner (değerler seed_ortak.json ile aynı).
IlanTuru = Literal["daire", "arsa"]
IslemTuru = Literal["kiralık", "satılık"]

router = APIRouter()


def ilan_ozet_json(i) -> dict:
    return {"ilan_no": i.ilan_no, "tur": i.tur, "islem": i.islem, "semt": i.semt, "oda": i.oda, "fiyat": i.fiyat,
            "metrekare": i.metrekare, "durum": i.durum}


@router.get("/api/ilanlar/{ilan_no}")
def ilan_getir(ilan_no: str, session: Session = Depends(get_session)):
    return ilan_ozet_json(ilan_service.ilan_getir(session, ilan_no_dogrula(ilan_no)))


@router.get("/api/ilanlar")
def ilan_ara(tur: IlanTuru | None = None, islem: IslemTuru | None = None, semt: str | None = Query(None, max_length=40),
             oda: str | None = Query(None, max_length=5), max_fiyat: int | None = Query(None, ge=0),
             session: Session = Depends(get_session)):
    sonuc = ilan_service.ara(session, {"tur": tur, "islem": islem, "semt": semt, "oda": oda, "max_fiyat": max_fiyat})
    return {"ilanlar": [ilan_ozet_json(i) for i in sonuc.ilanlar], "engelleyenler": sonuc.engelleyenler}
