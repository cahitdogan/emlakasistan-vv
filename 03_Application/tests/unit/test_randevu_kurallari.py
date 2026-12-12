"""BR-01…BR-05 ve DT-1 (Test_Design 3, 4.1). Saf domain fonksiyonları; veritabanı yok."""
from datetime import datetime, time, timedelta

from emlakasistan.domain.rules import Aralik, iptal_edilebilir_mi, randevu_kurallarini_kontrol_et, tasinabilir_mi
from tests.yardimci import G, dt

ARALIK_10_12 = [Aralik(G, time(10), time(12))]
SIMDI = dt(G, "09:00", -2)  # PRE_SLOT: G-2 09:00


def kontrol(baslangic, *, simdi=SIMDI, araliklar=ARALIK_10_12, mevcut=(), sayi=0, durum="aktif"):
    return randevu_kurallarini_kontrol_et(ilan_durumu=durum, baslangic=baslangic, simdi=simdi, araliklar=araliklar,
                                          danisman_randevulari=list(mevcut), telefon_aktif_randevu_sayisi=sayi)


def kod(ihlal):
    return ihlal.kod if ihlal else None


# ------------------------------------------------------------------ BR-02 a (BVA-1), b (EP-4)
def test_TC_U_01_aralik_baslangici_kabul():
    assert kontrol(dt(G, "10:00")) is None


def test_TC_U_02_son_gecerli_baslangic_kabul():
    assert kontrol(dt(G, "11:00")) is None


def test_TC_U_03_aralik_sonunu_asan_ret():
    assert kod(kontrol(dt(G, "11:30"))) == "BR-02"


def test_TC_U_04_aralik_oncesi_ret():
    assert kod(kontrol(dt(G, "09:30"))) == "BR-02"


def test_TC_U_05_araligi_olmayan_gun_ret():
    assert kod(kontrol(dt(G, "10:00", 1))) == "BR-02"


def test_TC_U_06_dakika_00_30_disi_ret():
    for saat in ("10:15", "10:45"):
        assert kod(kontrol(dt(G, saat))) == "BR-02", saat


def test_TC_U_07_dakika_30_kabul():
    assert kontrol(dt(G, "10:30")) is None


# ------------------------------------------------------------------ BR-02 c (BVA-2), d (BVA-3)
GENIS = [Aralik(G + timedelta(days=i), time(9), time(18)) for i in range(16)]


def test_TC_U_08_tam_iki_saat_kabul():
    assert kontrol(dt(G, "12:00"), simdi=dt(G, "10:00"), araliklar=GENIS) is None


def test_TC_U_09_iki_saatten_bir_saniye_eksik_ret():
    simdi = datetime.combine(G, time(10, 0, 1))
    assert kod(kontrol(dt(G, "12:00"), simdi=simdi, araliklar=GENIS)) == "BR-02"


def test_TC_U_10_iki_saatten_bir_saniye_fazla_kabul():
    simdi = datetime.combine(G, time(9, 59, 59))
    assert kontrol(dt(G, "12:00"), simdi=simdi, araliklar=GENIS) is None


def test_TC_U_11_tam_on_dort_gun_kabul():
    assert kontrol(dt(G, "10:00", 14), simdi=dt(G, "10:00"), araliklar=GENIS) is None


def test_TC_U_12_on_dort_gunu_asan_ret():
    assert kod(kontrol(dt(G, "10:30", 14), simdi=dt(G, "10:00"), araliklar=GENIS)) == "BR-02"


def test_TC_U_13_on_dort_gunden_once_kabul():
    assert kontrol(dt(G, "09:30", 14), simdi=dt(G, "10:00"), araliklar=GENIS) is None


# ------------------------------------------------------------------ BR-01 (BVA-4, EP-5)
ARALIK_8_18 = [Aralik(G, time(8), time(18))]
MEVCUT_10 = [dt(G, "10:00")]


def test_TC_U_14_mevcut_randevu_basinda_biten_kabul():
    assert kontrol(dt(G, "09:00"), araliklar=ARALIK_8_18, mevcut=MEVCUT_10) is None


def test_TC_U_15_otuz_dk_once_baslayan_cakisir():
    assert kod(kontrol(dt(G, "09:30"), araliklar=ARALIK_8_18, mevcut=MEVCUT_10)) == "BR-01"


def test_TC_U_16_ortasinda_baslayan_cakisir():
    assert kod(kontrol(dt(G, "10:30"), araliklar=ARALIK_8_18, mevcut=MEVCUT_10)) == "BR-01"


def test_TC_U_17_bittiginde_baslayan_kabul():
    assert kontrol(dt(G, "11:00"), araliklar=ARALIK_8_18, mevcut=MEVCUT_10) is None


def test_TC_U_18_baska_danismana_ayni_saat_kabul():
    # D-2'nin kendi randevu listesi boş: çakışma danışman bazındadır
    assert kontrol(dt(G, "10:00"), araliklar=ARALIK_8_18, mevcut=[]) is None


# ------------------------------------------------------------------ BR-03 (BVA-5)
def test_TC_U_19_iki_saatten_bir_saniye_eksik_iptal_ret():
    ihlal = iptal_edilebilir_mi(dt(G, "12:00"), datetime.combine(G, time(10, 0, 1)))
    assert kod(ihlal) == "BR-03"


def test_TC_U_20_tam_iki_saat_kala_iptal_kabul():
    assert iptal_edilebilir_mi(dt(G, "12:00"), dt(G, "10:00")) is None


def test_TC_U_21_iki_saatten_fazla_kala_tasima_kabul():
    assert tasinabilir_mi(dt(G, "12:00"), datetime.combine(G, time(9, 59, 59)), "aktif") is None


# ------------------------------------------------------------------ BR-04 (BVA-6)
def test_TC_U_22_iki_aktif_randevuya_ucuncu_kabul():
    assert kontrol(dt(G, "10:00"), sayi=2) is None


def test_TC_U_23_uc_aktif_randevuda_dorduncu_ret():
    assert kod(kontrol(dt(G, "10:00"), sayi=3)) == "BR-04"


# ------------------------------------------------------------------ BR-05 (EP-1), DT-1
def test_TC_U_25_satilmis_ilana_randevu_yok():
    assert kod(kontrol(dt(G, "10:00"), durum="satıldı")) == "BR-05"


def test_TC_U_26_pasif_ilana_randevu_yok():
    assert kod(kontrol(dt(G, "10:00"), durum="pasif")) == "BR-05"


def test_TC_U_29_ilk_bozulan_kural_doner():
    assert kod(kontrol(dt(G, "10:15"), durum="satıldı")) == "BR-05"


def test_TC_U_30_butun_kosullar_saglaninca_gecerli():
    assert kontrol(dt(G, "10:00"), sayi=0, mevcut=[]) is None


# ------------------------------------------------------------------ CR-01 (v1.1): uç uca aralıklar birleşik sayılır
UC_UCA = [Aralik(G, time(10), time(12)), Aralik(G, time(12), time(14))]


def test_TC_U_98_uc_uca_araliklarin_sinirindaki_randevu_kabul():
    """CR-01: 10:00-12:00 + 12:00-14:00'te sınırı geçen 11:30 kabul; birleşik aralığın sonu yine sınırdır."""
    assert kontrol(dt(G, "11:30"), araliklar=UC_UCA) is None
    assert kontrol(dt(G, "13:00"), araliklar=UC_UCA) is None
    assert kod(kontrol(dt(G, "13:30"), araliklar=UC_UCA)) == "BR-02"
    # Aralarında boşluk olan aralıklar birleşmez
    bosluklu = [Aralik(G, time(10), time(12)), Aralik(G, time(12, 30), time(14))]
    assert kod(kontrol(dt(G, "11:30"), araliklar=bosluklu)) == "BR-02"
    # Başka günün aralığıyla birleşmez
    assert kod(kontrol(dt(G, "11:30"), araliklar=[UC_UCA[0], Aralik(G.fromordinal(G.toordinal() + 1),
                                                                         time(12), time(14))])) == "BR-02"
