"""Randevu oluşturma, iptal, taşıma ve listeleme (FR-07…FR-10, FR-12, FR-16; BR-01…BR-05).

Kurallar kayıttan hemen önce sunucuda yeniden kontrol edilir. Çakışma ayrıca randevu_dilimi tablosundaki UNIQUE
kısıtla korunur: eş zamanlı iki istekten ikincisi IntegrityError alır ve BR-01 olarak döner (Technical_Decisions 4.4).
"""
from datetime import date, datetime, time, timedelta

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..clock import Clock
from ..domain import rules
from ..domain.rules import AKTIF, IPTAL, TASINDI, Aralik
from ..domain.slots import bos_baslangiclar, onerilecek_saatler
from ..domain.validation import ad_dogrula, telefon_dogrula
from ..models import Ilan, MusaitAralik, Musteri, Randevu, RandevuDilimi
from . import Bulunamadi, KuralIhlali
from .ilan_service import ilan_getir


def _araliklar(session: Session, danisman_id: int, gunler: set[date] | None = None) -> list[Aralik]:
    q = select(MusaitAralik).where(MusaitAralik.danisman_id == danisman_id)
    if gunler is not None:
        q = q.where(MusaitAralik.tarih.in_(gunler))
    return [Aralik(m.tarih, m.baslangic, m.bitis) for m in session.scalars(q)]


def _danisman_baslangiclari(session: Session, danisman_id: int, haric: int | None = None) -> list[datetime]:
    """Danışmanın çakışma kontrolüne giren randevuları: saklanan durumu Aktif olanlar."""
    q = select(Randevu.baslangic).where(Randevu.danisman_id == danisman_id, Randevu.durum == AKTIF)
    if haric is not None:
        q = q.where(Randevu.id != haric)
    return list(session.scalars(q))


def _musterinin_aktifleri(session: Session, telefon: str, simdi: datetime) -> list[Randevu]:
    q = (select(Randevu).join(Musteri).where(Musteri.telefon == telefon, Randevu.durum == AKTIF)
         .order_by(Randevu.baslangic))
    return [r for r in session.scalars(q) if rules.musteri_icin_aktif_mi(r.durum, r.baslangic, simdi)]


def _dilim_ekle(session: Session, randevu: Randevu) -> None:
    for d in rules.dilimler(randevu.baslangic):
        session.add(RandevuDilimi(danisman_id=randevu.danisman_id, dilim_baslangic=d, randevu_id=randevu.id))


def _dilim_sil(session: Session, randevu_id: int) -> None:
    session.execute(delete(RandevuDilimi).where(RandevuDilimi.randevu_id == randevu_id))


# ------------------------------------------------------------------ boş saatler (FR-07)

def bos_saatler(session: Session, clock: Clock, ilan: Ilan, gun: date | None = None,
                saat: time | None = None) -> list[datetime]:
    simdi = clock.now()
    bos = bos_baslangiclar(_araliklar(session, ilan.danisman_id), _danisman_baslangiclari(session, ilan.danisman_id),
                           simdi)
    return onerilecek_saatler(bos, gun, saat)


def uygun_olmama_nedeni(session: Session, clock: Clock, ilan: Ilan, istenen: datetime) -> str | None:
    """İstenen saat neden verilemiyor: BR-02 veya BR-01 mesajı; uygunsa None (AC-03.2, AC-03.7)."""
    ihlal = rules.zaman_ihlali(istenen, clock.now(), _araliklar(session, ilan.danisman_id, {istenen.date()}))
    if ihlal is None and rules.cakisiyor_mu(istenen, _danisman_baslangiclari(session, ilan.danisman_id)):
        ihlal = rules.Ihlal("BR-01", "Bu saatte danışmanın başka bir randevusu var.")
    return ihlal.mesaj if ihlal else None


def en_yakin_musait_gun(session: Session, clock: Clock, ilan: Ilan, gun: date) -> date | None:
    """UC-01 6a: istenen günde boş saat yoksa sonraki ilk boş günü bulur."""
    simdi = clock.now()
    bos = bos_baslangiclar(_araliklar(session, ilan.danisman_id), _danisman_baslangiclari(session, ilan.danisman_id),
                           simdi)
    sonraki = [t.date() for t in bos if t.date() > gun]
    return min(sonraki) if sonraki else None


# ------------------------------------------------------------------ oluşturma (FR-08)

class _MusteriYarisi(Exception):
    """Müşteri kaydı eklenirken telefon tekilliği çakıştı; saat dolu değil."""


def _dilim_cakismasi_mi(e: IntegrityError) -> bool:
    """Hata randevu_dilimi tekilliğinden mi (BR-01), yoksa başka bir kısıttan mı (musteri.telefon) geliyor?"""
    mesaj = str(e.orig)
    return "randevu_dilimi" in mesaj or "uq_danisman_dilim" in mesaj


def olustur(session: Session, clock: Clock, *, ilan_no: int, baslangic: datetime, ad: str, telefon: str,
            kvkk_zamani: datetime | None = None) -> Randevu:
    ad, telefon = ad_dogrula(ad), telefon_dogrula(telefon)
    # Aynı yeni müşteri eş zamanlı başka istekte kaydedilirse kayıtlı müşteriyle kurallar bir kez daha denetlenir.
    for _deneme in range(2):
        try:
            return _olustur(session, clock, ilan_no, baslangic, ad, telefon, kvkk_zamani)
        except _MusteriYarisi:
            continue
    raise KuralIhlali("GECICI", "İşlem şu an tamamlanamadı. Lütfen tekrar deneyin.")


def _olustur(session: Session, clock: Clock, ilan_no: int, baslangic: datetime, ad: str, telefon: str,
             kvkk_zamani: datetime | None) -> Randevu:
    simdi = clock.now()
    ilan = ilan_getir(session, ilan_no)
    ihlal = rules.randevu_kurallarini_kontrol_et(
        ilan_durumu=ilan.durum, baslangic=baslangic, simdi=simdi,
        araliklar=_araliklar(session, ilan.danisman_id, {baslangic.date()}),
        danisman_randevulari=_danisman_baslangiclari(session, ilan.danisman_id),
        telefon_aktif_randevu_sayisi=len(_musterinin_aktifleri(session, telefon, simdi)))
    if ihlal:
        raise KuralIhlali(ihlal.kod, ihlal.mesaj)
    musteri = session.scalar(select(Musteri).where(Musteri.telefon == telefon))
    if musteri is None:
        musteri = Musteri(ad=ad, telefon=telefon, kvkk_zamani=kvkk_zamani)
        session.add(musteri)
    else:  # Y-17: sesli onaylanan son ad
        musteri.ad = ad
        musteri.kvkk_zamani = musteri.kvkk_zamani or kvkk_zamani
    randevu = Randevu(ilan_no=ilan.ilan_no, danisman_id=ilan.danisman_id, musteri=musteri, baslangic=baslangic,
                      durum=AKTIF, olusturulma=simdi)
    session.add(randevu)
    try:
        session.flush()
        _dilim_ekle(session, randevu)
        session.commit()
    except IntegrityError as e:
        session.rollback()
        if not _dilim_cakismasi_mi(e):
            raise _MusteriYarisi from None
        raise KuralIhlali("BR-01", "Seçtiğiniz saat az önce doldu.") from None
    return randevu


# ------------------------------------------------------------------ müşteri işlemleri (FR-09, FR-10)

def musteri_randevulari(session: Session, clock: Clock, telefon: str) -> list[Randevu]:
    return _musterinin_aktifleri(session, telefon_dogrula(telefon), clock.now())


def _musterinin_randevusu(session: Session, clock: Clock, randevu_id: int, telefon: str) -> Randevu:
    """Telefonla eşleşmeyen randevu hakkında bilgi verilmez (AC-05.4)."""
    for r in musteri_randevulari(session, clock, telefon):
        if r.id == randevu_id:
            return r
    raise Bulunamadi("RANDEVU_YOK", "Bu telefon numarasına kayıtlı böyle bir randevu bulamadım.")


def iptal(session: Session, clock: Clock, randevu_id: int, telefon: str) -> Randevu:
    randevu = _musterinin_randevusu(session, clock, randevu_id, telefon)
    if ihlal := rules.iptal_edilebilir_mi(randevu.baslangic, clock.now()):
        raise KuralIhlali(ihlal.kod, ihlal.mesaj)
    randevu.durum = rules.randevu_gecisi(randevu.durum, "iptal")
    _dilim_sil(session, randevu.id)
    session.commit()
    return randevu


def tasi(session: Session, clock: Clock, randevu_id: int, telefon: str, yeni_baslangic: datetime) -> Randevu:
    """Tek işlem: yeni saat alınamazsa eski randevu hiç değişmez (FR-10, DT-2)."""
    eski = _musterinin_randevusu(session, clock, randevu_id, telefon)
    ihlal = rules.tasima_kontrol(
        eski_baslangic=eski.baslangic, yeni_baslangic=yeni_baslangic, ilan_durumu=eski.ilan.durum,
        simdi=clock.now(), araliklar=_araliklar(session, eski.danisman_id, {yeni_baslangic.date()}),
        diger_randevular=_danisman_baslangiclari(session, eski.danisman_id, haric=eski.id))
    if ihlal:
        raise KuralIhlali(ihlal.kod, ihlal.mesaj)
    try:
        _dilim_sil(session, eski.id)
        eski.durum = rules.randevu_gecisi(eski.durum, "tasi")
        yeni = Randevu(ilan_no=eski.ilan_no, danisman_id=eski.danisman_id, musteri_id=eski.musteri_id,
                       baslangic=yeni_baslangic, durum=AKTIF, olusturulma=clock.now(), onceki_randevu_id=eski.id)
        session.add(yeni)
        session.flush()
        _dilim_ekle(session, yeni)
        session.commit()
    except IntegrityError:
        session.rollback()
        raise KuralIhlali("BR-01", "Seçtiğiniz yeni saat az önce doldu.") from None
    except Exception:
        session.rollback()
        raise
    return yeni


# ------------------------------------------------------------------ panel (FR-12, FR-16)

def panel_randevulari(session: Session, clock: Clock, danisman_id: int | None = None) -> list[Randevu]:
    """Saklanan durumu Aktif ve henüz tamamlanmamış randevular (süren gösterim dahil, Y-11), tarih sırasıyla."""
    simdi = clock.now()
    q = select(Randevu).where(Randevu.durum == AKTIF, Randevu.baslangic > simdi - timedelta(minutes=60))
    if danisman_id is not None:
        q = q.where(Randevu.danisman_id == danisman_id)
    return list(session.scalars(q.order_by(Randevu.baslangic, Randevu.id)))


def getir(session: Session, randevu_id: int) -> Randevu:
    r = session.get(Randevu, randevu_id)
    if r is None:
        raise Bulunamadi("RANDEVU_YOK", "Randevu bulunamadı.")
    return r


__all__ = ["IPTAL", "TASINDI", "bos_saatler", "en_yakin_musait_gun", "getir", "iptal", "musteri_randevulari",
           "olustur", "panel_randevulari", "tasi", "uygun_olmama_nedeni"]
