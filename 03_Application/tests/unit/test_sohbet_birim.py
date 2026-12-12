"""Sohbet katmanı birim testleri: FR-11, FR-14, FR-15, NFR-06, NFR-09, Y-10, Y-13, Y-14; EG-1, EG-2."""
import json

import pytest

from emlakasistan.adapters import Adapters, FakeLLM, FakeSTT, FakeTTS
from emlakasistan.chat import templates_tr as T
from emlakasistan.chat.conversation import Asistan
from emlakasistan.chat.grounding import ENGEL_CEVABI, cumleler, dogrula_cevap, izinli_degerler, kisalt
from emlakasistan.chat.handoff import devir_hedefi, devir_ozeti_olustur
from emlakasistan.chat.normalize import normallestir
from emlakasistan.chat.tools import Baglam, randevulari_listele, randevularimi_bul
from emlakasistan.config import Settings
from emlakasistan.models import Gorusme


@pytest.fixture
def asistan(session, clock):
    return Asistan(session, clock, Adapters(FakeLLM(), FakeSTT(), FakeTTS()),
                   Settings(database_url="sqlite://", office_name="Örnek Emlak Ofisi", stt_min_confidence=0.55))


@pytest.fixture
def gorusme(asistan):
    gid, _ = asistan.baslat()
    return gid


def durum(asistan, gid) -> dict:
    return json.loads(asistan.getir(gid).durum_verisi)


# ------------------------------------------------------------------ FR-15 (BVA-12, ST-3)
def test_TC_U_68_stt_guven_esigi_sinirlari(asistan):
    sonuclar = {}
    for guven in (0.54, 0.55, 0.56):
        gid, _ = asistan.baslat()
        sonuclar[guven] = asistan.tur(gid, "merhaba", guven=guven).cevap != T.ANLASILAMADI
    assert sonuclar == {0.54: False, 0.55: True, 0.56: True}


def test_TC_U_69_bos_sonucta_tekrar_istenir_arac_cagrilmaz(asistan, gorusme):
    llm = asistan.adapters.llm
    s = asistan.tur(gorusme, "", guven=0.0)
    assert s.cevap == T.ANLASILAMADI and llm.cagrilar == []


def test_TC_U_70_art_arda_iki_basarisizlikta_devir_onerisi(asistan, gorusme):
    asistan.tur(gorusme, "", guven=0.0)
    assert asistan.tur(gorusme, "", guven=0.0).cevap == T.DEVIR_ONERISI


def test_TC_U_71_basarili_tur_sayaci_sifirlar(asistan, gorusme):
    asistan.tur(gorusme, "", guven=0.0)
    asistan.tur(gorusme, "merhaba", guven=0.9)
    assert asistan.tur(gorusme, "", guven=0.0).cevap == T.ANLASILAMADI


# ------------------------------------------------------------------ FR-11 (DT-4)
def test_TC_U_72_devir_son_konusulan_ilanin_danismanina():
    assert devir_hedefi([1024, 2051], {1024: 1, 2051: 2}, varsayilan_id=1) == 2


def test_TC_U_73_ilan_yoksa_varsayilan_danisman():
    assert devir_hedefi([], {}, varsayilan_id=1) == 1


def test_TC_U_87_telefon_vermeyen_musteri_devri(asistan, gorusme, danisman):
    asistan.adapters.llm.betik = [__import__("emlakasistan.adapters.llm", fromlist=["arac"]).arac("ilan_getir",
                                                                                                    ilan_no=1024)]
    asistan.tur(gorusme, "1024 numaralı ilan")
    s = asistan.tur(gorusme, "fiyatta indirim olur mu?")
    g = asistan.getir(gorusme)
    ozet = json.loads(g.devir_ozeti)
    assert g.durum == "Devredildi" and g.devir_danisman_id == danisman("D-1").id
    assert ozet["not"] == "iletişim bilgisi yok" and ozet["ilanlar"] == [1024]
    assert "telefon numaranızı" in s.cevap
    assert devir_ozeti_olustur(ad=None, telefon=None, ilanlar=[], neden="x")["not"] == "iletişim bilgisi yok"


# ------------------------------------------------------------------ FR-14 (ST-4)
def test_TC_U_74_telefon_rakam_rakam_okunur():
    from datetime import datetime
    metin = T.onay_metni("Deniz Kaya", "05321111111", 1024, datetime(2027, 1, 5, 14), datetime(2027, 1, 4, 9))
    assert "sıfır beş üç iki bir bir bir bir bir bir bir" in metin
    assert "Deniz Kaya" in metin and "1024" in metin and "yarın 14:00" in metin


def test_TC_U_75_onay_reddedilirse_kayit_yok(asistan, gorusme, session):
    from emlakasistan.models import Randevu
    g = asistan.getir(gorusme)
    g.durum_verisi = json.dumps({"asama": "onay_bekleniyor", "bekleyen": {
        "islem": "randevu", "ilan_no": 1024, "baslangic": "2027-01-04T14:00", "ad": "Deniz Kaya",
        "telefon": "05550000001"}})
    session.commit()
    s = asistan.tur(gorusme, "hayır, yanlış")
    assert session.query(Randevu).count() == 0
    assert durum(asistan, gorusme)["asama"] == "bilgi_bekleniyor"
    assert "Telefon numaranızı" in s.cevap


# ------------------------------------------------------------------ Türkçe sayı normalleştirme (EG-1)
def test_TC_U_76_sozlu_telefon():
    assert normallestir("sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, sıfır bir") == "05550000001"


def test_TC_U_77_sozlu_fiyat():
    assert [normallestir(x) for x in ("on sekiz bin", "üç milyon iki yüz bin", "20 bin")] == \
        ["18000", "3200000", "20000"]


def test_TC_U_78_oda_sayisi():
    assert {normallestir(x) for x in ("üç artı bir", "3 + 1", "üç bir")} == {"3+1"}


def test_TC_U_79_sozlu_saat():
    assert [normallestir(x) for x in ("ikide", "on dörtte", "iki buçukta", "sabah dokuzda")] == \
        ["14:00", "14:00", "14:30", "sabah 09:00"]


# ------------------------------------------------------------------ NFR-06 grounding, NFR-09 kısalık (EG-2, BVA-14)
def test_TC_U_80_arac_sonucundaki_sayilar_gecer():
    izinli = izinli_degerler({"ilan_no": 1024, "kat": 3, "aidat": 750})
    assert dogrula_cevap("İlan 3. katta, aidatı 750 TL.", izinli)


def test_TC_U_81_arac_sonucunda_olmayan_sayi_engellenir(asistan, gorusme, caplog):
    from emlakasistan.adapters.llm import LLMCevabi
    izinli = izinli_degerler({"ilan_no": 2051, "imar": None})
    assert not dogrula_cevap("İmar durumu %30 emsal.", izinli)
    asistan.adapters.llm.betik = [LLMCevabi(metin="İmar durumu %30 emsal.")]
    with caplog.at_level("WARNING"):
        s = asistan.tur(gorusme, "imar durumu nedir?")
    assert s.cevap == ENGEL_CEVABI and "GROUNDING_RED" in caplog.text


def test_TC_U_82_uzun_cevap_kisaltilir():
    uzun = " ".join(["Bu ilan çok güzel ve geniş bir dairedir ve çevresi de sakindir."] * 5)
    kisa = kisalt(uzun)
    assert len(cumleler(kisa)) <= 3 and len(kisa.split()) <= 40
    yeterli = "Bir iki üç. Dört beş altı. Yedi sekiz dokuz."
    assert kisalt(yeterli) == yeterli


# ------------------------------------------------------------------ Y-10 telefon deneme sınırı (BVA-15)
def test_TC_U_83_uc_farkli_numaradan_sonra_sorgu_kapanir(session, clock, asistan, gorusme):
    g = session.get(Gorusme, gorusme)
    b = Baglam(session, clock, g, {})
    for tel in ("05550000101", "05550000102", "05550000103"):
        assert randevularimi_bul(b, tel).veri.get("onay_bekleniyor")
        assert randevulari_listele(b, tel) == "Bu numaraya kayıtlı aktif bir randevu bulamadım."
    sonuc = randevularimi_bul(b, "05550000104")
    assert sonuc.veri == {"kod": "DENEME_SINIRI"} and "danışmanımıza aktarabilirim" in sonuc.son_cevap


# ---------------------------------------------------------------- PR #3 code review sonrası (Cemil Can Öz)
def test_TC_U_88_buyuk_harfle_baslayan_devir_cumlesi():
    from emlakasistan.chat.handoff import devir_nedeni
    assert devir_nedeni(normallestir("İndirim yapar mısınız?")) == "pazarlık"
    assert devir_nedeni(normallestir("İnsanla görüşmek istiyorum")) == "insanla görüşme isteği"
    assert devir_nedeni(normallestir("KREDİ kullanabilir miyim")) == "kredi"


def test_TC_U_89_devir_yanlis_eslesmez():
    from emlakasistan.chat.handoff import devir_nedeni
    for metin in ("fiyatini öğrenebilir miyim", "bankaya yakın mı", "fiyatı ne kadar", "insaat yılı kaç"):
        assert devir_nedeni(normallestir(metin)) is None, metin
    assert devir_nedeni("fiyatı düşer mi") == "pazarlık"


def test_TC_U_90_onay_kaliplari():
    from emlakasistan.chat.conversation import evet_mi
    assert evet_mi("sorun değil olur") is True
    assert evet_mi("fark etmez") is True
    assert evet_mi("doğru değil mi") is None
    assert evet_mi("hayır, yanlış") is False
    assert evet_mi("değil") is False


def test_TC_U_91_es_sesli_kelimeler_sayiya_donmez():
    assert normallestir("evin altı otopark mı") == "evin altı otopark mı"
    assert normallestir("dairenin yüzü güneye mi") == "dairenin yüzü güneye mi"
    assert normallestir("kira yüzde on artar mı") == "kira yüzde 10 artar mı"
    assert normallestir("altı yüz bin lira") == "600000 lira"
    assert normallestir("saat altıda") == "saat 18:00"


def test_TC_U_92_devir_onerisi_yalnizca_sonraki_turda_gecerli(asistan, gorusme):
    from emlakasistan.adapters.llm import arac
    asistan.adapters.llm.betik = [arac("ilan_getir", ilan_no=1024)]
    asistan.tur(gorusme, "", guven=0.0)
    assert asistan.tur(gorusme, "", guven=0.0).cevap == T.DEVIR_ONERISI
    assert "Bahsettiğiniz ilan bu mu" in asistan.tur(gorusme, "1024 numaralı ilan").cevap
    s = asistan.tur(gorusme, "evet")
    assert asistan.getir(gorusme).durum == "Asistanda" and "1024 numaralı ilan" in s.cevap
    # Öneriden hemen sonra "evet" denirse devir yapılır
    gid, _ = asistan.baslat()
    asistan.tur(gid, "", guven=0.0)
    asistan.tur(gid, "", guven=0.0)
    asistan.tur(gid, "evet")
    assert asistan.getir(gid).durum == "Devredildi"


def test_TC_U_93_randevu_sira_ile_secilir_id_ile_karismaz(session, clock, gorusme):
    from emlakasistan.chat.tools import randevu_iptal
    g = session.get(Gorusme, gorusme)
    b = Baglam(session, clock, g, {"dogrulanmis_telefon": "05550000001", "randevular": [2, 5]})
    from unittest.mock import patch
    with patch("emlakasistan.chat.tools.randevu_service.getir") as getir:
        getir.return_value = type("R", (), {"ilan_no": 1024, "baslangic": clock.now()})()
        randevu_iptal(b, sira=2)
    assert b.durum["bekleyen"] == {"islem": "iptal", "randevu_id": 5}
    assert randevu_iptal(b, sira=None).son_cevap.startswith("Hangi randevuyla")
    assert randevu_iptal(b, sira=7).son_cevap.startswith("Hangi randevuyla")


# ------------------------------------------------------------------ v1.1 hata düzeltmelerinin testleri (BUG-01…BUG-04)
def test_TC_U_94_bina_ve_onu_sayiya_donmez():
    """BUG-03 (#6): tek harfli hâl eki alan sayı kökü eş sesli kelimeyle çakışmaz."""
    assert normallestir("Bina kaç yaşında?") == "Bina kaç yaşında?"
    assert normallestir("onu görmek istiyorum") == "onu görmek istiyorum"
    # Sayının ek almış hâlleri çevrilmeye devam eder
    assert normallestir("on bine kadar") == "10000 kadar"
    assert normallestir("ikiye kadar") == "2 kadar"


def test_TC_U_95_ayiricili_ve_ondalikli_sayilar_bolunmez():
    """BUG-01 (#4): binlik ayırıcılı, ondalıklı ve saat biçimli rakamlar tek sayı kalır; doğru cevap engellenmez."""
    assert normallestir("1025 numaralı ilan fiyatı 3.200.000 TL.") == "1025 numaralı ilan fiyatı 3.200.000 TL."
    assert normallestir("imar durumu: Konut, emsal 0,30.") == "imar durumu: Konut, emsal 0,30."
    assert normallestir("18.000 TL aidat") == "18.000 TL aidat"
    assert normallestir("saat 14:30 olur mu") == "saat 14:30 olur mu"
    assert normallestir("1,5 milyon") == "1500000"
    assert dogrula_cevap("Fiyatı 3.200.000 TL.", izinli_degerler({"fiyat": 3200000}))
    assert dogrula_cevap("Emsal 0,30.", izinli_degerler({"imar": "Konut, emsal 0,30"}))


@pytest.mark.parametrize("model_cevabi", ["asansör", "balkon", "tadilat"])
def test_TC_U_96_arac_cagirmadan_tek_kelime_cevap_ilanda_yok_olur(asistan, gorusme, model_cevabi):
    """BUG-02 (#5): model araç çağırmadan yalnızca alan adı döndürürse müşteriye 'ilanda yok' söylenir."""
    from emlakasistan.adapters.llm import LLMCevabi, arac
    asistan.adapters.llm.betik = [arac("ilan_onayla", ilan_no=1024), LLMCevabi(metin=model_cevabi)]
    asistan.tur(gorusme, "1024 numaralı ilan")
    s = asistan.tur(gorusme, f"{model_cevabi} var mı?")
    assert s.cevap == T.ILANDA_YOK
    # İlan onaylanmamışsa numara müşterinin cümlesinden alınır (v1.1 NFR-06 ölçümünde S21, S23, S24)
    gid, _ = asistan.baslat()
    asistan.adapters.llm.betik = [LLMCevabi(metin=model_cevabi)]
    assert asistan.tur(gid, f"1024 numaralı ilanın {model_cevabi} var mı?").cevap == T.ILANDA_YOK


def test_TC_U_97_aday_numarasiyla_sorulan_soru_cevaplanir(asistan, gorusme, session):
    """BUG-04 (#7): okunan adaylardan biri numarasıyla sorulursa ilan seçilir ve soru da cevaplanır."""
    from emlakasistan.adapters.llm import arac
    g = asistan.getir(gorusme)
    g.durum_verisi = json.dumps({"aday_ilanlar": [1025, 1026]})
    session.commit()
    asistan.adapters.llm.betik = [arac("ilan_bilgisi", alanlar=["fiyat"])]
    s = asistan.tur(gorusme, "1025 numaralı ilanın fiyatı ne kadar?")
    assert durum(asistan, gorusme)["onayli_ilan"] == 1025
    assert s.cevap == "1025 numaralı ilan fiyatı 3.200.000 TL."
    # Yalnızca numara söylenirse eskisi gibi seçim yapılır, LLM çağrılmaz
    gid, _ = asistan.baslat()
    g = asistan.getir(gid)
    g.durum_verisi = json.dumps({"aday_ilanlar": [1025, 1026]})
    session.commit()
    onceki = len(asistan.adapters.llm.cagrilar)
    assert "Tamam, 1026 numaralı ilan" in asistan.tur(gid, "1026 olsun").cevap
    assert len(asistan.adapters.llm.cagrilar) == onceki
