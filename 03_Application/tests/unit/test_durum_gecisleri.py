"""Randevu durum geçişleri (ST-1) ve taşıma kararları (DT-2: Y-07, Y-08, Y-09)."""
import pytest

from emlakasistan.domain import rules
from emlakasistan.domain.rules import Aralik, etkin_durum, randevu_gecisi, tasima_kontrol, tasinabilir_mi
from tests.yardimci import G, dt


def test_TC_U_61_aktif_iptal_gecerli():
    assert randevu_gecisi("Aktif", "iptal") == "İptal"


def test_TC_U_62_son_durumlardan_gecis_yok():
    for durum in ("İptal", "Taşındı", "Tamamlandı"):
        for olay in ("iptal", "tasi"):
            with pytest.raises(rules.GecersizGecis):
                randevu_gecisi(durum, olay)


def test_TC_U_63_baslangictan_60_dk_sonra_tamamlandi():
    from datetime import datetime, time
    assert etkin_durum("Aktif", dt(G, "14:00"), datetime.combine(G, time(14, 59, 59))) == "Aktif"
    assert etkin_durum("Aktif", dt(G, "14:00"), dt(G, "15:00")) == "Tamamlandı"


# ------------------------------------------------------------------ DT-2
SIMDI = dt(G, "09:00")
GENIS = [Aralik(G.fromordinal(G.toordinal() + i), dt(G, "09:00").time(), dt(G, "18:00").time()) for i in range(4)]


def test_TC_U_84_pasif_ilanin_randevusu_tasinamaz_iptal_edilebilir():
    ihlal = tasinabilir_mi(dt(G, "14:00", 1), SIMDI, "satıldı")
    assert ihlal and ihlal.kod == "BR-05"
    assert rules.iptal_edilebilir_mi(dt(G, "14:00", 1), SIMDI) is None


def test_TC_U_85_ayni_saate_tasima_ret():
    ihlal = tasima_kontrol(eski_baslangic=dt(G, "14:00", 1), yeni_baslangic=dt(G, "14:00", 1), ilan_durumu="aktif",
                           simdi=SIMDI, araliklar=GENIS, diger_randevular=[])
    assert ihlal and ihlal.kod == "AYNI_SAAT"


def test_TC_U_86_uc_aktif_randevulu_numara_tasiyabilir():
    # tasima_kontrol BR-04 sayısını almaz bile; taşımada sınır uygulanmaz (Y-07)
    ihlal = tasima_kontrol(eski_baslangic=dt(G, "14:00", 1), yeni_baslangic=dt(G, "11:00", 2), ilan_durumu="aktif",
                           simdi=SIMDI, araliklar=GENIS, diger_randevular=[dt(G, "10:00", 3)])
    assert ihlal is None
