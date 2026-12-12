"""Randevu, taşıma, iptal ve müsait aralık kuralları (SRS 5, BR-01…BR-06; Technical_Decisions Y-02…Y-11).

Kontroller ihlal yoksa None, varsa ilk ihlali döndürür. Değerlendirme sırası Test_Design DT-1 ve DT-2 ile aynıdır.
"""
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

RANDEVU_SURESI = timedelta(minutes=60)
DILIM = timedelta(minutes=30)
EN_ERKEN = timedelta(hours=2)  # BR-02 c
EN_GEC = timedelta(days=14)  # BR-02 d
IPTAL_SINIRI = timedelta(hours=2)  # BR-03
KISI_BASI_SINIR = 3  # BR-04
ARALIK_EN_KISA = timedelta(minutes=60)  # Y-03
ARALIK_ILK_SAAT, ARALIK_SON_SAAT = time(8, 0), time(21, 0)  # Y-03
ARALIK_GUN_PENCERESI = 14  # bugün ve sonraki 14 gün (Y-03)

AKTIF, IPTAL, TASINDI, TAMAMLANDI = "Aktif", "İptal", "Taşındı", "Tamamlandı"


@dataclass(frozen=True)
class Ihlal:
    kod: str
    mesaj: str


@dataclass(frozen=True)
class Aralik:
    tarih: date
    baslangic: time
    bitis: time

    @property
    def bas_dt(self) -> datetime:
        return datetime.combine(self.tarih, self.baslangic)

    @property
    def bit_dt(self) -> datetime:
        return datetime.combine(self.tarih, self.bitis)


def birlestir(araliklar: Iterable[Aralik]) -> list[Aralik]:
    """CR-01 (Y-02'nin v1.1 değişikliği): aynı gündeki uç uca (veya örtüşen) aralıklar tek aralık sayılır.
    Kayıtlar ayrı kalır; yalnızca randevu zamanı (BR-02 a) ve boş saat hesabında birleşik hâl kullanılır."""
    sonuc: list[Aralik] = []
    for a in sorted(araliklar, key=lambda x: (x.tarih, x.baslangic)):
        son = sonuc[-1] if sonuc else None
        if son and son.tarih == a.tarih and a.baslangic <= son.bitis:
            sonuc[-1] = Aralik(son.tarih, son.baslangic, max(son.bitis, a.bitis))
        else:
            sonuc.append(a)
    return sonuc


def _saat(dt: datetime) -> str:
    return dt.strftime("%d.%m.%Y %H:%M")


# ------------------------------------------------------------------ randevu zamanı (BR-02) ve çakışma (BR-01)

def zaman_ihlali(baslangic: datetime, simdi: datetime, araliklar: Iterable[Aralik]) -> Ihlal | None:
    """BR-02 b, c, d, a sırasıyla."""
    if baslangic.minute not in (0, 30) or baslangic.second or baslangic.microsecond:
        return Ihlal("BR-02", "Randevular yalnızca saat başı veya buçukta başlayabilir.")
    if baslangic - simdi < EN_ERKEN:
        return Ihlal("BR-02", "Randevu en erken şu andan 2 saat sonrası için alınabilir.")
    if baslangic - simdi > EN_GEC:
        return Ihlal("BR-02", "Randevu en geç 14 gün sonrası için alınabilir.")
    bitis = baslangic + RANDEVU_SURESI
    if not any(a.bas_dt <= baslangic and bitis <= a.bit_dt for a in birlestir(araliklar)):
        return Ihlal("BR-02", "Danışman bu saatte müsait değil; randevu danışmanın müsait aralığına sığmıyor.")
    return None


def cakisiyor_mu(baslangic: datetime, diger_baslangiclar: Iterable[datetime]) -> bool:
    """İki 60 dakikalık randevu, başlangıçları arasındaki fark 60 dakikadan azsa çakışır (BR-01)."""
    return any(abs(baslangic - d) < RANDEVU_SURESI for d in diger_baslangiclar)


def randevu_kurallarini_kontrol_et(*, ilan_durumu: str, baslangic: datetime, simdi: datetime,
                                   araliklar: Iterable[Aralik], danisman_randevulari: Iterable[datetime],
                                   telefon_aktif_randevu_sayisi: int) -> Ihlal | None:
    """Kayıttan hemen önce bütün kuralları kontrol eder (FR-08, DT-1). Girdi doğrulaması (C0) daha önce yapılır."""
    if ilan_durumu != "aktif":
        return Ihlal("BR-05", "Bu ilan artık müsait değil; randevu verilemez.")
    if ihlal := zaman_ihlali(baslangic, simdi, araliklar):
        return ihlal
    if telefon_aktif_randevu_sayisi >= KISI_BASI_SINIR:
        return Ihlal("BR-04", "Bir telefon numarasıyla en fazla 3 aktif randevu alınabilir.")
    if cakisiyor_mu(baslangic, danisman_randevulari):
        return Ihlal("BR-01", "Bu saat dolu; danışmanın bu saatte başka bir randevusu var.")
    return None


def dilimler(baslangic: datetime) -> list[datetime]:
    """Randevunun kapladığı iki yarım saatlik dilim (Technical_Decisions 4.4)."""
    return [baslangic, baslangic + DILIM]


# ------------------------------------------------------------------ durumlar (SRS 5.1, Y-11)

def etkin_durum(durum: str, baslangic: datetime, simdi: datetime) -> str:
    """Saklanan Aktif durum, başlangıçtan 60 dakika sonra Tamamlandı sayılır."""
    if durum == AKTIF and simdi >= baslangic + RANDEVU_SURESI:
        return TAMAMLANDI
    return durum


def musteri_icin_aktif_mi(durum: str, baslangic: datetime, simdi: datetime) -> bool:
    """SRS 1.3 "aktif randevu": durumu Aktif ve başlama saati gelmemiş. BR-04 ve müşteri işlemlerinde kullanılır."""
    return durum == AKTIF and baslangic > simdi


class GecersizGecis(Exception):
    pass


RANDEVU_GECISLERI = {(AKTIF, "iptal"): IPTAL, (AKTIF, "tasi"): TASINDI}


def randevu_gecisi(durum: str, olay: str) -> str:
    """ST-1. Son durumlardan (İptal, Taşındı, Tamamlandı) geçiş yoktur."""
    try:
        return RANDEVU_GECISLERI[(durum, olay)]
    except KeyError:
        raise GecersizGecis(f"'{durum}' durumundaki randevuya '{olay}' uygulanamaz.") from None


# ------------------------------------------------------------------ iptal ve taşıma (BR-03, DT-2)

def iptal_edilebilir_mi(baslangic: datetime, simdi: datetime) -> Ihlal | None:
    if baslangic - simdi < IPTAL_SINIRI:
        return Ihlal("BR-03", "Randevu en geç başlamasından 2 saat önceye kadar iptal edilebilir veya taşınabilir.")
    return None


def tasinabilir_mi(baslangic: datetime, simdi: datetime, ilan_durumu: str) -> Ihlal | None:
    """Eski randevu için BR-03; ilan pasifleştiyse taşıma yeni randevu açacağı için BR-05 (Y-08)."""
    if ihlal := iptal_edilebilir_mi(baslangic, simdi):
        return ihlal
    if ilan_durumu != "aktif":
        return Ihlal("BR-05", "İlan artık müsait olmadığı için randevu taşınamaz; isterseniz iptal edebilirsiniz.")
    return None


def tasima_kontrol(*, eski_baslangic: datetime, yeni_baslangic: datetime, ilan_durumu: str, simdi: datetime,
                   araliklar: Iterable[Aralik], diger_randevular: Iterable[datetime]) -> Ihlal | None:
    """DT-2. diger_randevular taşınan randevunun kendisini içermez (Y-09). BR-04 kontrol edilmez (Y-07)."""
    if ihlal := tasinabilir_mi(eski_baslangic, simdi, ilan_durumu):
        return ihlal
    if yeni_baslangic == eski_baslangic:
        return Ihlal("AYNI_SAAT", "Randevunuz zaten bu saatte.")
    if ihlal := zaman_ihlali(yeni_baslangic, simdi, araliklar):
        return ihlal
    if cakisiyor_mu(yeni_baslangic, diger_randevular):
        return Ihlal("BR-01", "Seçtiğiniz yeni saat dolu.")
    return None


# ------------------------------------------------------------------ müsait aralık (FR-13, BR-06, Y-02, Y-03)

def _listede_mi(t: time, ilk: time, son: time) -> bool:
    return t.minute in (0, 30) and t.second == 0 and ilk <= t <= son


def aralik_dogrula(aralik: Aralik, simdi: datetime, ayni_gun: Iterable[Aralik]) -> Ihlal | None:
    if not (_listede_mi(aralik.baslangic, ARALIK_ILK_SAAT, time(20, 0))
            and _listede_mi(aralik.bitis, time(9, 0), ARALIK_SON_SAAT)):
        return Ihlal("ARALIK", "Saatler 08:00-21:00 arasında ve 30 dakika arayla seçilmelidir.")
    if aralik.bitis <= aralik.baslangic:
        return Ihlal("ARALIK", "Bitiş saati başlangıçtan sonra olmalı.")
    if aralik.bit_dt - aralik.bas_dt < ARALIK_EN_KISA:
        return Ihlal("ARALIK", "Aralık en az 60 dakika olmalı.")
    if not simdi.date() <= aralik.tarih <= simdi.date() + timedelta(days=ARALIK_GUN_PENCERESI):
        return Ihlal("ARALIK", "Yalnızca bugün ve sonraki 14 gün için aralık eklenebilir.")
    if aralik.bit_dt <= simdi:
        return Ihlal("ARALIK", "Geçmiş bir saat için aralık eklenemez.")
    for diger in ayni_gun:
        if aralik.baslangic < diger.bitis and diger.baslangic < aralik.bitis:  # uç uca aralık çakışma sayılmaz
            return Ihlal("ARALIK", f"Bu aralık aynı gündeki {diger.baslangic:%H:%M}-{diger.bitis:%H:%M} "
                                   "aralığıyla çakışıyor.")
    return None


def aralik_silme_ihlali(aralik: Aralik, randevular: Iterable[tuple[str, datetime]], simdi: datetime) -> Ihlal | None:
    """BR-06 / DT-5: içinde başlamamış ya da süren (etkin durumu Aktif) randevu olan aralık silinemez.
    CR-01: uç uca aralıkların sınırını geçen randevu iki aralığı da kullanır; randevuyla kesişen aralık silinemez."""
    for durum, baslangic in randevular:
        icinde = baslangic < aralik.bit_dt and aralik.bas_dt < baslangic + RANDEVU_SURESI
        if icinde and etkin_durum(durum, baslangic, simdi) == AKTIF:
            return Ihlal("BR-06", f"Bu aralıkta {_saat(baslangic)} saatinde aktif bir randevu var; aralık silinemez.")
    return None
