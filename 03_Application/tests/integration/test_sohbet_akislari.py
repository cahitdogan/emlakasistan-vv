"""Sohbet entegrasyon testleri: API + SQLite + sahte LLM/STT/TTS (TC-I-01, TC-I-05, TC-I-07…11, TC-I-13…17,
TC-I-19, TC-I-20)."""
import io
import json
import logging
import wave

import pytest

from emlakasistan.adapters import Adapters, FakeLLM, FakeSTT, FakeTTS, sessiz_wav
from emlakasistan.adapters.llm import LLMCevabi, LLMHatasi, ZamanAsimliLLM, arac
from emlakasistan.adapters.stt import STTHatasi, STTSonucu
from emlakasistan.chat.templates_tr import DUSUNME_SESLERI
from emlakasistan.models import Musteri, Randevu, RandevuDilimi
from emlakasistan.services import randevu_service
from tests.yardimci import G, dt


def baslat(client) -> str:
    r = client.post("/api/gorusme")
    assert r.status_code == 200
    return r.json()["gorusme_id"]


def soyle(client, gid, metin):
    r = client.post(f"/api/gorusme/{gid}/metin", json={"metin": metin})
    assert r.status_code == 200, r.text
    return r.json()


def randevu_akisi_betigi(saat="14:00", gun=G, ad="Deniz Kaya", tel="05550000001"):
    """1024 → onay → G 14:00 → bilgiler; LLM yalnızca araç çağrısı üretir, cevaplar şablondandır."""
    return [arac("ilan_getir", ilan_no=1024), arac("bos_saatleri_bul", gun=gun.isoformat(), saat=saat),
            arac("randevu_bilgileri", baslangic=f"{gun.isoformat()}T{saat}", ad=ad, telefon=tel)]


def test_TC_I_01_randevu_olusur_ve_panelde_gorunur(client, adapters, giris, session, clock, uat_araliklari):
    clock.set(dt(G, "10:00", -1))
    adapters.llm.betik = randevu_akisi_betigi()
    gid = baslat(client)
    assert "Bahsettiğiniz ilan bu mu" in soyle(client, gid, "1024 numaralı ilan için aradım")["cevap"]
    assert "1024 numaralı ilan" in soyle(client, gid, "evet")["cevap"]
    assert "uygun" in soyle(client, gid, "yarın saat 14:00 olsun")["cevap"]
    onay = soyle(client, gid, "Adım Deniz Kaya, telefonum sıfır beş yüz elli beş, sıfır sıfır sıfır, "
                              "sıfır sıfır, sıfır bir")
    assert "sıfır beş beş beş sıfır sıfır sıfır sıfır sıfır sıfır bir" in onay["cevap"]
    ozet = soyle(client, gid, "evet")["cevap"]
    for parca in ("Randevunuz oluşturuldu", "1024", "14:00", "Mimar Sinan", "Selin Aydın"):
        assert parca in ozet
    r = session.query(Randevu).one()
    assert r.durum == "Aktif" and session.query(RandevuDilimi).filter_by(randevu_id=r.id).count() == 2
    liste = giris("d1").get("/api/panel/randevular").json()
    assert [x["ilan_no"] for x in liste] == [1024]


def test_TC_I_05_sohbette_tasima_hatasi_5xx_degil(randevu_al, client, adapters, session, clock, uat_araliklari,
                                                   monkeypatch, caplog):
    """TC-I-05'in API yüzü: sohbet içinden yapılan taşımada veritabanı hatası olursa genel mesaj döner (5xx değil),
    eski randevu değişmez, transkript korunur, ayrıntı yalnızca sunucu günlüğüne yazılır."""
    clock.set(dt(G, "09:00", -1))
    eski = randevu_al("14:00")
    adapters.llm.betik = [arac("randevularimi_bul", telefon="05550000001"),
                          arac("randevu_tasi", yeni_baslangic=dt(G, "11:00", 1).isoformat())]
    gid = baslat(client)
    soyle(client, gid, "randevumu taşımak istiyorum, numaram 05550000001")
    soyle(client, gid, "evet")
    assert "onaylıyor musunuz" in soyle(client, gid, "yarın 11:00'e alalım")["cevap"]

    def bozuk(*_a, **_k):
        raise RuntimeError("test: veritabanı hatası")
    monkeypatch.setattr(randevu_service, "_dilim_ekle", bozuk)
    with caplog.at_level(logging.ERROR):
        r = client.post(f"/api/gorusme/{gid}/metin", json={"metin": "evet"})
    assert r.status_code == 200 and r.json()["cevap"].startswith("Özür dilerim, bir sorun oluştu")
    assert "test: veritabanı hatası" not in r.text and "test: veritabanı hatası" in caplog.text
    session.expire_all()
    assert session.get(Randevu, eski.id).durum == "Aktif" and session.query(Randevu).count() == 1
    assert client.get(f"/api/gorusme/{gid}").json()["transkript"][-2] == {"konusan": "musteri", "metin": "evet"}


def test_TC_I_07_llm_hatasinda_kibar_mesaj_transkript_korunur(client, adapters):
    adapters.llm.betik = [LLMHatasi("sahte hata")]
    gid = baslat(client)
    cevap = soyle(client, gid, "merhaba")
    assert cevap["cevap"].startswith("Özür dilerim, şu anda teknik bir sorun")
    turlar = client.get(f"/api/gorusme/{gid}").json()["transkript"]
    assert {"konusan": "musteri", "metin": "merhaba"} in turlar


def test_TC_I_08_llm_zaman_asimi(app, client):
    # Ölçek: 15 sn sınır ve 16 sn gecikme yerine 0,2 sn sınır ve 0,4 sn gecikme (aynı oran, hızlı test).
    app.state.adapters.llm = ZamanAsimliLLM(FakeLLM([LLMCevabi(metin="geç cevap")], gecikme_s=0.4), timeout_s=0.2)
    gid = baslat(client)
    cevap = soyle(client, gid, "merhaba")
    assert "teknik bir sorun" in cevap["cevap"]
    assert any(t["metin"] == "merhaba" for t in client.get(f"/api/gorusme/{gid}").json()["transkript"])


def test_TC_I_09_stt_ve_tts_hatasi(app, client):
    app.state.adapters.stt = FakeSTT([STTHatasi("sahte")])
    gid = baslat(client)
    r = client.post(f"/api/gorusme/{gid}/ses", files={"ses": ("t.wav", sessiz_wav(1.0), "audio/wav")})
    assert r.status_code == 200 and "teknik bir sorun" in r.json()["cevap"]
    app.state.adapters.tts = FakeTTS(hata=True)
    r = client.post(f"/api/gorusme/{gid}/metin", json={"metin": "merhaba"})
    assert r.status_code == 200 and r.json()["cevap"] and r.json()["ses"] is None


def test_TC_I_10_ses_ve_metin_ayni_cevap(app, client, adapters):
    adapters.llm.betik = [arac("ilan_getir", ilan_no=1024), arac("ilan_getir", ilan_no=1024)]
    app.state.adapters.stt = FakeSTT([STTSonucu("1024 numaralı ilan için aradım", 0.9)])
    g1 = baslat(client)
    sesli = client.post(f"/api/gorusme/{g1}/ses", files={"ses": ("t.wav", sessiz_wav(1.5), "audio/wav")}).json()
    g2 = baslat(client)
    yazili = soyle(client, g2, "1024 numaralı ilan için aradım")
    assert sesli["cevap"] == yazili["cevap"] and sesli["taninan"] == "1024 numaralı ilan için aradım"
    tr = client.get(f"/api/gorusme/{g1}").json()["transkript"]
    assert [t["konusan"] for t in tr] == ["asistan", "musteri", "asistan"]


def test_TC_I_11_gecersiz_girdiler_4xx(client, giris, session):
    gid = baslat(client)
    once = session.query(Randevu).count()
    yanitlar = [
        client.post(f"/api/gorusme/{gid}/metin", json={"metin": "a" * 1001}),
        client.post(f"/api/gorusme/{gid}/metin", json={"metin": "   "}),
        client.post(f"/api/gorusme/{gid}/metin", json={}),
        client.post(f"/api/gorusme/{gid}/ses", files={"ses": ("t.wav", b"bozuk veri", "audio/wav")}),
        client.post(f"/api/gorusme/{gid}/ses", files={"ses": ("t.wav", sessiz_wav(0.3), "audio/wav")}),
        client.post(f"/api/gorusme/{gid}/ses", files={"ses": ("t.txt", b"", "text/plain")}),
        client.post(f"/api/gorusme/{gid}/ses", data={"ses": "x"}),
        client.post(f"/api/gorusme/{gid}/metin", json={"metin": "Ali'; DROP TABLE randevu;--"}),
    ]
    d1 = giris("d1")
    yanitlar += [
        d1.post("/api/panel/araliklar", json={"tarih": "yanlış", "baslangic": "10:00", "bitis": "12:00"}),
        d1.post("/api/panel/araliklar", json={"tarih": G.isoformat(), "baslangic": "<script>", "bitis": "12:00"}),
        d1.get("/api/panel/randevular/abc"),
    ]
    kodlar = [r.status_code for r in yanitlar]
    assert kodlar[:7] == [422] * 7 and kodlar[7] == 200 and kodlar[8:] == [422, 422, 422], kodlar
    assert all("mesaj" in r.json() for r in yanitlar if r.status_code == 422)
    assert session.query(Randevu).count() == once


def test_TC_I_13_eklenen_aralik_sonraki_oneride_kullanilir(client, adapters, giris, clock):
    clock.set(dt(G, "09:00", -2))
    carsamba = G.fromordinal(G.toordinal() + 2)
    adapters.llm.betik = [arac("ilan_getir", ilan_no=1025), arac("bos_saatleri_bul", gun=carsamba.isoformat()),
                          arac("bos_saatleri_bul", gun=carsamba.isoformat())]
    gid = baslat(client)
    soyle(client, gid, "1025 numaralı ilan")
    soyle(client, gid, "evet")
    once = soyle(client, gid, "çarşamba uygun mu?")["cevap"]
    assert "boş randevu saati bulamadım" in once
    r = giris("d2").post("/api/panel/araliklar", json={"tarih": carsamba.isoformat(), "baslangic": "13:00",
                                                       "bitis": "16:00"})
    assert r.status_code == 201
    sonra = soyle(client, gid, "çarşamba için bakar mısınız?")["cevap"]
    assert "13:00, 13:30 ve 14:00" in sonra


def test_TC_I_14_yonetici_danisman_adina_aralik_ekler(client, adapters, giris, clock, danisman):
    clock.set(dt(G, "09:00", -2))
    persembe = G.fromordinal(G.toordinal() + 3)
    y = giris("yonetici")
    r = y.post("/api/panel/araliklar", json={"tarih": persembe.isoformat(), "baslangic": "10:00", "bitis": "12:00",
                                             "danisman_id": danisman("D-1").id})
    assert r.status_code == 201 and r.json()["ekleyen_id"] == danisman("Y-1").id
    assert [a["tarih"] for a in giris("d1").get("/api/panel/araliklar").json()] == [persembe.isoformat()]
    adapters.llm.betik = [arac("ilan_getir", ilan_no=1024), arac("bos_saatleri_bul", gun=persembe.isoformat())]
    gid = baslat(client)
    soyle(client, gid, "1024")
    soyle(client, gid, "evet")
    assert "10:00, 10:30 ve 11:00" in soyle(client, gid, "perşembe")["cevap"]


def test_TC_I_15_devir_ozeti_dogru_danisman_panelinde(client, adapters, giris, session):
    adapters.llm.betik = [arac("ilan_getir", ilan_no=1024)]
    gid = baslat(client)
    soyle(client, gid, "1024 numaralı ilan")
    soyle(client, gid, "fiyatta indirim olur mu?")
    d1 = giris("d1").get("/api/panel/devirler").json()
    assert len(d1) == 1 and d1[0]["neden"] == "pazarlık" and d1[0]["ozet"]["ilanlar"] == [1024]
    detay = giris("d1").get(f"/api/panel/devirler/{gid}").json()
    assert any("indirim" in t["metin"] for t in detay["transkript"])
    assert giris("d2").get("/api/panel/devirler").json() == []
    sonraki = soyle(client, gid, "peki ne kadar indirim?")["cevap"]
    assert sonraki == "Konunuzu danışmanımıza ilettim; danışmanınız size dönecek."


def test_TC_I_16_uydurma_deger_musteriye_ulasmaz(client, adapters, caplog):
    adapters.llm.betik = [arac("ilan_getir", ilan_no=2051), arac("ilan_bilgisi", ilan_no=2051, alanlar=["imar"]),
                          LLMCevabi(metin="İmar durumu %30 emsal, 4 kat izinli.")]
    gid = baslat(client)
    soyle(client, gid, "2051")
    assert soyle(client, gid, "imar durumu nedir?")["cevap"].startswith("Bu bilgi ilanda yok")
    with caplog.at_level(logging.WARNING, logger="emlakasistan.sohbet"):
        cevap = soyle(client, gid, "emsal oranı ne kadar?")["cevap"]
    assert cevap == "Bu bilgiyi ilanda bulamadım, danışmanınıza sormanızı öneririm." and "GROUNDING_RED" in caplog.text


def test_TC_I_17_kvkk_bilgilendirme_zamani_kaydedilir(client, adapters, session, clock, uat_araliklari):
    clock.set(dt(G, "10:00", -1))
    adapters.llm.betik = randevu_akisi_betigi()
    gid = baslat(client)
    for metin in ("1024", "evet", "yarın 14:00"):
        soyle(client, gid, metin)
    kvkk_turu = client.get(f"/api/gorusme/{gid}").json()["transkript"][-1]["metin"]
    assert "aydınlatma metni ekranda" in kvkk_turu.lower() and "adınızı ve telefonunuzu" in kvkk_turu
    soyle(client, gid, "Deniz Kaya, 05550000001")
    soyle(client, gid, "evet")
    m = session.query(Musteri).one()
    assert m.kvkk_zamani is not None and m.kvkk_zamani <= session.query(Randevu).one().olusturulma


def test_TC_I_19_baska_telefonla_iptal_edilemez(randevu_al, client, adapters, session, clock, uat_araliklari):
    clock.set(dt(G, "09:00", -1))
    r = randevu_al("14:00", tel="05321111111")
    adapters.llm.betik = [arac("randevularimi_bul", telefon="05550000009"), arac("randevu_iptal")]
    gid = baslat(client)
    assert "doğru mu" in soyle(client, gid, "randevumu iptal etmek istiyorum, numaram 05550000009")["cevap"]
    cevap = soyle(client, gid, "evet")["cevap"]
    assert cevap == "Bu numaraya kayıtlı aktif bir randevu bulamadım."
    cevap2 = soyle(client, gid, "iptal et")["cevap"]
    assert "telefon numarasını" in cevap2
    session.expire_all()
    assert session.get(Randevu, r.id).durum == "Aktif"
    for parca in ("14:00", "1024"):
        assert parca not in cevap + cevap2


def test_wav_suresi_okunur():
    buf = io.BytesIO(sessiz_wav(1.0))
    with wave.open(buf) as w:
        assert w.getnframes() == 16000
    assert json.dumps({"ok": True})


def test_TC_I_20_sohbetle_iptal_tasima_ve_sure_kurali(randevu_al, client, adapters, session, clock, uat_araliklari):
    """UC-03: telefon doğrulama → iptal (BR-03 reddi), taşıma ve iptal; FR-09, FR-10, FR-14."""
    clock.set(dt(G, "08:00"))  # G Pazartesi; G-1 Pazar olduğu için aralık yok
    yakin = randevu_al("10:30", tel="05550000001")
    uzak = randevu_al("14:00", 1, tel="05550000001")
    clock.set(dt(G, "09:00"))  # ilk randevuya 1 sa 30 dk kaldı (BR-03 ihlali)
    adapters.llm.betik = [arac("randevularimi_bul", telefon="05550000001"), arac("randevu_iptal", sira=1),
                          arac("randevu_tasi", sira=2, yeni_baslangic=dt(G, "10:00", 2).isoformat()),
                          arac("randevu_iptal", sira=1)]
    gid = baslat(client)
    assert "sıfır beş beş beş" in soyle(client, gid, "randevumu iptal edeceğim, numaram 05550000001")["cevap"]
    liste = soyle(client, gid, "evet")["cevap"]
    assert "2 randevu var" in liste and "1)" in liste and "2)" in liste
    assert "onaylıyor musunuz" in soyle(client, gid, "birincisini iptal et")["cevap"]
    red = soyle(client, gid, "evet")["cevap"]
    assert "2 saat önceye kadar" in red and session.get(Randevu, yakin.id).durum == "Aktif"
    assert "taşıyorum" in soyle(client, gid, "ikincisini öbür gün saat ona alın")["cevap"]
    tasindi = soyle(client, gid, "evet")["cevap"]
    assert tasindi.startswith("Randevunuz taşındı") and "10:00" in tasindi
    session.expire_all()
    assert session.get(Randevu, uzak.id).durum == "Taşındı"
    clock.set(dt(G, "08:05"))  # sabit saat geri alınır: ilk randevuya yeniden 2 sa 25 dk var
    soyle(client, gid, "ilk randevuyu iptal edin")
    assert soyle(client, gid, "evet")["cevap"] == "Randevunuz iptal edildi."
    session.expire_all()
    assert session.get(Randevu, yakin.id).durum == "İptal"


def test_TC_I_22_stt_hatasinda_ozur_seslendirilir_ve_transkripte_yazilir(app, client):
    """BUG-05 (#8): STT hatasındaki özür mesajı diğer cevaplar gibi seslendirilir ve asistan turu olarak kaydedilir."""
    app.state.adapters.stt = FakeSTT([STTHatasi("sahte")])
    gid = baslat(client)
    r = client.post(f"/api/gorusme/{gid}/ses", files={"ses": ("t.wav", sessiz_wav(1.0), "audio/wav")})
    assert r.status_code == 200 and "teknik bir sorun" in r.json()["cevap"]
    assert r.json()["ses"] is not None
    tr = client.get(f"/api/gorusme/{gid}").json()["transkript"]
    assert tr[-1]["konusan"] == "asistan" and "teknik bir sorun" in tr[-1]["metin"]


@pytest.mark.parametrize(("sorgu", "gemini_kurulu", "beklenen"), [
    ("?zeka=gemini", True, "gemini"), ("?zeka=groq", True, "groq"), ("", True, "groq"), ("?zeka=gemini", False, "groq"),
])
def test_ses_ayarindaki_zeka_secimi(client, adapters, sorgu, gemini_kurulu, beklenen):
    adapters.llm = FakeLLM([LLMCevabi(metin="Size groq ile yardımcı oluyorum.")])
    if gemini_kurulu:
        adapters.gemini_once = Adapters(
            llm=FakeLLM([LLMCevabi(metin="Size gemini ile yardımcı oluyorum.")]), stt=adapters.stt, tts=adapters.tts)
    gid = client.post("/api/gorusme").json()["gorusme_id"]
    r = client.post(f"/api/gorusme/{gid}/metin{sorgu}", json={"metin": "Bana biraz yardım eder misiniz"})
    assert beklenen in r.json()["cevap"]


def test_dusunme_sesleri(client, adapters):
    assert client.get("/api/sesler").json()["dusunme_sesi"] == len(DUSUNME_SESLERI)
    r = client.get("/api/dusunme-sesi/1?ses=f1&hiz=1.1")
    assert (r.status_code, r.headers["content-type"], r.content[:4]) == (200, "audio/wav", b"RIFF")
    assert adapters.tts.metinler[-1] == DUSUNME_SESLERI[1]
    assert client.get(f"/api/dusunme-sesi/{len(DUSUNME_SESLERI)}").status_code == 404
    adapters.tts = FakeTTS(hata=True)
    assert client.get("/api/dusunme-sesi/0").status_code == 503


def test_dusunme_sesinin_yankisi_musteri_sozu_sayilmaz(client, adapters):
    adapters.stt = FakeSTT([STTSonucu("Hemen bakıyorum", 0.9)])
    gid = client.post("/api/gorusme").json()["gorusme_id"]
    r = client.post(f"/api/gorusme/{gid}/ses", files={"ses": ("a.wav", sessiz_wav(1.0), "audio/wav")},
                    data={"kesme": "true"})
    assert r.json() == {"yok_say": True}
