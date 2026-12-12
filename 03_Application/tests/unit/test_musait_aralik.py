"""FR-13 müsait aralık doğrulama (BVA-11, EP-7; Y-02, Y-03) ve BR-06 aralık silme (DT-5)."""
from datetime import time

from emlakasistan.domain.rules import IPTAL, Aralik, aralik_dogrula, aralik_silme_ihlali
from tests.yardimci import G, dt

ONCEKI_GUN = dt(G, "09:00", -1)


def ihlal(bas, bit, *, gun=G, simdi=ONCEKI_GUN, diger=()):
    return aralik_dogrula(Aralik(gun, time.fromisoformat(bas), time.fromisoformat(bit)), simdi, list(diger))


def test_TC_U_41_bitis_baslangictan_once_ret():
    i = ihlal("16:00", "13:00")
    assert i and i.mesaj == "Bitiş saati başlangıçtan sonra olmalı."


def test_TC_U_42_bitis_baslangica_esit_ret():
    assert ihlal("13:00", "13:00") is not None


def test_TC_U_43_aralik_suresi_sinir_60_dk():
    kisa = ihlal("13:00", "13:30")
    assert kisa and "en az 60 dakika" in kisa.mesaj
    assert ihlal("13:00", "14:00") is None


def test_TC_U_44_ayni_gunde_cakisan_aralik_ret():
    i = ihlal("11:30", "14:00", diger=[Aralik(G, time(10), time(12))])
    assert i and "çakışıyor" in i.mesaj


def test_TC_U_45_uc_uca_aralik_kabul():
    assert ihlal("12:00", "14:00", diger=[Aralik(G, time(10), time(12))]) is None


def test_TC_U_46_gun_penceresi_bugun_arti_on_dort():
    simdi = dt(G, "09:00")
    assert ihlal("10:00", "12:00", gun=G.fromordinal(G.toordinal() + 14), simdi=simdi) is None
    assert ihlal("10:00", "12:00", gun=G.fromordinal(G.toordinal() + 15), simdi=simdi) is not None


def test_TC_U_47_saat_listesi_disi_ret():
    for bas, bit in (("07:30", "09:00"), ("20:00", "21:30"), ("10:15", "12:00")):
        assert ihlal(bas, bit) is not None, (bas, bit)


# ------------------------------------------------------------------ BR-06 / DT-5
ARALIK = Aralik(G, time(13), time(16))


def test_TC_U_58_aktif_randevulu_aralik_silinemez():
    i = aralik_silme_ihlali(ARALIK, [("Aktif", dt(G, "14:00"))], dt(G, "09:00", -1))
    assert i and i.kod == "BR-06" and "14:00" in i.mesaj


def test_TC_U_59_aktif_randevusu_olmayan_aralik_silinir():
    assert aralik_silme_ihlali(ARALIK, [(IPTAL, dt(G, "14:00"))], dt(G, "09:00", -1)) is None
    assert aralik_silme_ihlali(ARALIK, [], dt(G, "09:00", -1)) is None


def test_TC_U_60_suren_randevulu_aralik_silinemez():
    i = aralik_silme_ihlali(ARALIK, [("Aktif", dt(G, "14:00"))], dt(G, "14:20"))
    assert i and i.kod == "BR-06"


def test_TC_U_100_sinirdan_tasan_randevunun_ikinci_araligi_silinemez():
    """CR-01: 11:30 randevusu 12:00-14:00 aralığının ilk yarım saatini de kullanır; o aralık da silinemez."""
    ikinci = Aralik(G, time(12), time(14))
    i = aralik_silme_ihlali(ikinci, [("Aktif", dt(G, "11:30"))], ONCEKI_GUN)
    assert i and i.kod == "BR-06"
    # Aralığın hemen öncesinde biten randevu engellemez
    assert aralik_silme_ihlali(ikinci, [("Aktif", dt(G, "11:00"))], ONCEKI_GUN) is None
