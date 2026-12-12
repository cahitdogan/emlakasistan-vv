"""FR-03…FR-05, BR-04 sayımı ve BR-05 (EP-1, EP-6, EP-8, DT-3; Y-05, Y-06). Ortak seed verisi kullanılır."""
from types import SimpleNamespace

import pytest

from emlakasistan.domain.search import ilan_ara, sebep_cumlesi
from emlakasistan.models import Ilan
from emlakasistan.services import Bulunamadi, KuralIhlali, ilan_service, randevu_service
from tests.yardimci import G, dt


def ilan(no, fiyat, semt="Merkez", oda="3+1", islem="kiralık", tur="daire", durum="aktif"):
    return SimpleNamespace(ilan_no=no, fiyat=fiyat, semt=semt, oda=oda, islem=islem, tur=tur, durum=durum)


def test_TC_U_27_olmayan_ilan_bulunamaz(session):
    with pytest.raises(Bulunamadi) as e:
        ilan_service.ilan_getir(session, 9999)
    assert e.value.kod == "ILAN_YOK"


def test_TC_U_28_aktif_ilan_numarayla_bulunur(session):
    i = ilan_service.ilan_getir(session, 1024)
    assert (i.tur, i.semt, i.fiyat, i.durum) == ("daire", "Merkez", 18000, "aktif")


def test_TC_U_53_sartlarla_arama_yalnizca_uyan_aktifler(session):
    sonuc = ilan_service.ara(session, {"semt": "Merkez", "oda": "3+1", "islem": "kiralık", "max_fiyat": 20000})
    assert 1 <= len(sonuc.ilanlar) <= 3
    for i in sonuc.ilanlar:
        assert (i.durum, i.semt, i.oda, i.islem) == ("aktif", "Merkez", "3+1", "kiralık") and i.fiyat <= 20000
    assert 1030 not in [i.ilan_no for i in sonuc.ilanlar]


def test_TC_U_54_en_ucuz_uc_ve_esitlikte_kucuk_numara():
    ilanlar = [ilan(1101, 15000), ilan(1102, 16000), ilan(1100, 16000), ilan(1103, 19000)]
    sonuc = ilan_ara(ilanlar, {"semt": "Merkez", "oda": "3+1"})
    assert [i.ilan_no for i in sonuc.ilanlar] == [1101, 1100, 1102]


def test_TC_U_55_tek_engelleyen_sart_butce(session):
    sonuc = ilan_service.ara(session, {"semt": "Merkez", "oda": "3+1", "islem": "kiralık", "max_fiyat": 10000})
    assert sonuc.bos and sonuc.engelleyenler == ["max_fiyat"]
    assert "bütçe" in sebep_cumlesi(sonuc)


def test_TC_U_56_iki_engelleyen_sart():
    ilanlar = [ilan(1, 14000, oda="3+1"), ilan(2, 19000, oda="4+1")]
    sonuc = ilan_ara(ilanlar, {"semt": "Merkez", "oda": "4+1", "islem": "kiralık", "max_fiyat": 15000})
    assert sonuc.bos and sonuc.engelleyenler == ["oda", "max_fiyat"]


def test_TC_U_57_hicbir_sart_tek_basina_yetmiyor(session):
    sonuc = ilan_service.ara(session, {"tur": "arsa", "islem": "kiralık", "semt": "Çünür", "oda": "5+1",
                                       "max_fiyat": 1000})
    assert sonuc.bos and sonuc.engelleyenler == []
    assert sebep_cumlesi(sonuc) == "Söylediğiniz şartların hepsine birden uyan bir ilan yok."


def test_TC_U_24_iptal_ve_baslamis_randevular_sayilmaz(session, clock, aralik_ekle):
    """BR-04 sayımı servis katmanında: 2 aktif + 1 iptal + 1 başlamış randevu varken 3. randevu alınabilir."""
    for gun in range(0, 4):
        aralik_ekle("D-1", G.fromordinal(G.toordinal() + gun), "09:00", "18:00")
    tel = "05550000001"
    clock.set(dt(G, "06:00"))
    baslamis = randevu_service.olustur(session, clock, ilan_no=1024, baslangic=dt(G, "09:00"), ad="Deniz Kaya",
                                       telefon=tel)
    iptal_edilecek = randevu_service.olustur(session, clock, ilan_no=1024, baslangic=dt(G, "15:00"), ad="Deniz Kaya",
                                             telefon=tel)
    randevu_service.iptal(session, clock, iptal_edilecek.id, tel)
    for gun in (1, 2):
        randevu_service.olustur(session, clock, ilan_no=1024, baslangic=dt(G, "10:00", gun), ad="Deniz Kaya",
                                telefon=tel)
    clock.set(dt(G, "09:20"))  # ilk randevu başladı, durumu hâlâ Aktif
    assert session.get(type(baslamis), baslamis.id).durum == "Aktif"
    r = randevu_service.olustur(session, clock, ilan_no=1024, baslangic=dt(G, "11:00", 3), ad="Deniz Kaya",
                                telefon=tel)
    assert r.durum == "Aktif"
    with pytest.raises(KuralIhlali) as e:  # artık 3 aktif randevu var
        randevu_service.olustur(session, clock, ilan_no=1024, baslangic=dt(G, "14:00", 3), ad="Deniz Kaya",
                                telefon=tel)
    assert e.value.kod == "BR-04"


def test_ilan_bulusma_noktasi_dairede_adres_arsada_konum(session):
    assert session.get(Ilan, 1024).bulusma.startswith("Merkez Mah.")
    assert session.get(Ilan, 2051).bulusma == "Gazi Kemal Camii önü, Isparta"


def test_TC_U_101_semt_ekli_soylenince_de_eslesir():
    """BUG-07 (#11): model semti hâl ekiyle ('Çünürdeki', "Çünür'de") verse de arama aynı ilanları bulur."""
    ilanlar = [ilan(1025, 3_200_000, semt="Çünür", islem="satılık"),
               ilan(1026, 3_450_000, semt="Çünür", islem="satılık"),
               ilan(2051, 2_750_000, semt="Gazi Kemal", oda=None, tur="arsa", islem="satılık"),
               ilan(1024, 18_000, semt="Merkez")]
    for semt in ("Çünür", "Çünürdeki", "Çünür'deki", "Çünürde", "çünürden"):
        assert [i.ilan_no for i in ilan_ara(ilanlar, {"semt": semt, "oda": "3+1"}).ilanlar] == [1025, 1026], semt
    assert [i.ilan_no for i in ilan_ara(ilanlar, {"semt": "Gazi Kemal'de"}).ilanlar] == [2051]
    # Başka kelimeyle devam eden ya da ek olmayan uzantılar eşleşmez
    assert ilan_ara(ilanlar, {"semt": "Merkezefendi"}).bos
    assert ilan_ara(ilanlar, {"semt": "Çünürlüler"}).bos
