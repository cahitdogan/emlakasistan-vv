"""Müsait aralık ekleme, silme ve listeleme (FR-13, FR-16, BR-06)."""
from datetime import date, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..clock import Clock
from ..domain.rules import ARALIK_GUN_PENCERESI, IPTAL, TASINDI, Aralik, aralik_dogrula, aralik_silme_ihlali
from ..models import MusaitAralik, Randevu
from . import Bulunamadi, KuralIhlali


def _aralik(m: MusaitAralik) -> Aralik:
    return Aralik(m.tarih, m.baslangic, m.bitis)


def danisman_araliklari(session: Session, danisman_id: int, gun: date | None = None) -> list[MusaitAralik]:
    q = select(MusaitAralik).where(MusaitAralik.danisman_id == danisman_id)
    if gun is not None:
        q = q.where(MusaitAralik.tarih == gun)
    return list(session.scalars(q.order_by(MusaitAralik.tarih, MusaitAralik.baslangic)))


def pencere_araliklari(session: Session, danisman_id: int, clock: Clock) -> list[MusaitAralik]:
    """Panelde gösterilen: bugün ve sonraki 14 gün (Y-03)."""
    bugun = clock.now().date()
    return [m for m in danisman_araliklari(session, danisman_id)
            if bugun <= m.tarih <= bugun + timedelta(days=ARALIK_GUN_PENCERESI)]


def ekle(session: Session, clock: Clock, *, danisman_id: int, tarih: date, baslangic: time, bitis: time,
         ekleyen_id: int) -> MusaitAralik:
    yeni = Aralik(tarih, baslangic, bitis)
    ayni_gun = [_aralik(m) for m in danisman_araliklari(session, danisman_id, tarih)]
    if ihlal := aralik_dogrula(yeni, clock.now(), ayni_gun):
        raise KuralIhlali(ihlal.kod, ihlal.mesaj)
    kayit = MusaitAralik(danisman_id=danisman_id, tarih=tarih, baslangic=baslangic, bitis=bitis,
                         ekleyen_id=ekleyen_id, eklenme_zamani=clock.now())
    session.add(kayit)
    session.commit()
    return kayit


def getir(session: Session, aralik_id: int) -> MusaitAralik:
    kayit = session.get(MusaitAralik, aralik_id)
    if kayit is None:
        raise Bulunamadi("ARALIK_YOK", "Aralık bulunamadı.")
    return kayit


def sil(session: Session, clock: Clock, aralik_id: int) -> None:
    kayit = getir(session, aralik_id)
    randevular = session.execute(
        select(Randevu.durum, Randevu.baslangic).where(
            Randevu.danisman_id == kayit.danisman_id, Randevu.durum.not_in([IPTAL, TASINDI]))).all()
    if ihlal := aralik_silme_ihlali(_aralik(kayit), [tuple(r) for r in randevular], clock.now()):
        raise KuralIhlali(ihlal.kod, ihlal.mesaj)
    session.delete(kayit)
    session.commit()
