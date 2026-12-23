"""Ses zinciri iyileştirmeleri: gerçek Whisper çıktılarının düzeltilmesi, yedek modeller ve seslendirme.

Test_Cases.xlsx'te henüz ID'leri yoktur; katalog güncellenince adları TC-U-… ile başlayacak.
"""
import time

import httpx
import pytest

from emlakasistan.adapters import FakeLLM, FakeSTT, build_adapters, sessiz_wav, yedek
from emlakasistan.adapters.llm import GeminiLLM, KotaDoldu, LLMCevabi, LLMHatasi, OpenAICompatibleLLM, YedekliLLM
from emlakasistan.adapters.stt import GeminiSTT, GroqWhisperSTT, STTHatasi, STTSonucu, YedekliSTT
from emlakasistan.adapters.tts import SesSecici, TTSHatasi, YedekliTTS, okunus
from emlakasistan.chat.kanit import kanitlar
from emlakasistan.chat.normalize import normallestir, stt_guveni, stt_temizle, yanki_mi
from emlakasistan.config import Settings


@pytest.mark.parametrize(("whisper", "beklenen"), [
    ("Pazartesi öğleden sonra 4'te.", "Pazartesi öğleden sonra 16:00."),
    ("Perşembe saat 9'da 1026'yı görmek istiyorum.", "Perşembe saat 09:00 1026'yı görmek istiyorum."),
    ("Cuma günü 11.30'da gelebilirim.", "Cuma günü 11:30 gelebilirim."),
    ("2.30'da", "14:30"), ("sabah 10'da", "sabah 10:00"), ("akşam 8'de", "akşam 20:00"),
    ("4 buçukta uygun", "16:30 uygun"), ("saat 9 olur mu", "saat 09:00 olur mu"),
])
def test_rakamla_yazilan_saat(whisper, beklenen):
    assert normallestir(whisper) == beklenen


@pytest.mark.parametrize(("whisper", "beklenen"), [
    ("3 milyon 200 bine satılık", "3200000 satılık"), ("18 bine kadar", "18000 kadar"),
    ("2 buçuk milyon", "2500000"), ("1,5 milyona kadar", "1500000 kadar"),
    ("Merkezde 3-1 kiralık daire", "Merkezde 3+1 kiralık daire"), ("3 artı 1'lere", "3+1'lere"),
    ("telefonum 0555-000-00-02", "telefonum 05550000002"), ("0555 000 000 2", "05550000002"),
])
def test_rakamla_yazilan_tutar_oda_telefon(whisper, beklenen):
    assert normallestir(whisper) == beklenen


@pytest.mark.parametrize("metin", [
    "3 bina var mı", "1025'te asansör var mı", "saat 14:30 olur mu", "3. katta mı", "28'inde", "emsal 0,30",
    "3.200.000 TL", "3+1'de",
])
def test_sayi_kaliplari_ilgisiz_metni_bozmaz(metin):
    assert normallestir(metin) == metin
    assert "+" not in normallestir("1-2 gün içinde") and "+" not in normallestir("2026-12-28")


def test_stt_temizle_uydurma_cumle_ve_semt():
    assert stt_temizle("İzlediğiniz için teşekkür ederim.") == ""
    assert stt_temizle("Bir sonraki videoda görüşmek üzere.") == ""
    assert stt_temizle("Teşekkür ederim.") == "Teşekkür ederim."
    assert stt_temizle("Fiyatı ne? İzlediğiniz için teşekkürler.") == "Fiyatı ne?"
    assert stt_temizle("Şünür'deki 3+1") == "Çünür'deki 3+1"
    assert stt_temizle("Modern evlerde 2+1 olsun") == "Modernevlerde 2+1 olsun"
    assert stt_temizle("modern evler arıyorum") == "modern evler arıyorum"


def test_uydurma_cumle_modele_gitmez(app, client, adapters):
    app.state.adapters.stt = FakeSTT([STTSonucu("İzlediğiniz için teşekkür ederim.", 0.95)])
    gid = client.post("/api/gorusme").json()["gorusme_id"]
    r = client.post(f"/api/gorusme/{gid}/ses", files={"ses": ("t.wav", sessiz_wav(1.0), "audio/wav")}).json()
    assert "anlayamadım" in r["cevap"] and not adapters.llm.cagrilar


def test_stt_kotasi_dolunca_yedek_model(monkeypatch):
    denenen = []

    def sahte(self, wav, model):
        denenen.append(model)
        if model == "ana":
            raise STTHatasi("429")
        return STTSonucu("merhaba", 0.9)
    monkeypatch.setattr(GroqWhisperSTT, "_tani", sahte)
    assert GroqWhisperSTT("u", "k", "ana", yedek_model="yedek").tani(b"").metin == "merhaba"
    assert denenen == ["ana", "yedek"]
    with pytest.raises(STTHatasi):
        GroqWhisperSTT("u", "k", "ana").tani(b"")


def test_llm_yalnizca_kota_dolunca_yedege_gecer(monkeypatch):
    hata = [KotaDoldu("429")]

    def sahte(self, mesajlar, araclar, model):
        if model == "ana":
            raise hata[0]
        return LLMCevabi(metin="tamam")
    monkeypatch.setattr(OpenAICompatibleLLM, "_tamamla", sahte)
    llm = OpenAICompatibleLLM("u", "k", "ana", yedek_model="yedek")
    assert llm.tamamla([], []).metin == "tamam"
    with pytest.raises(KotaDoldu):
        OpenAICompatibleLLM("u", "k", "ana").tamamla([], [])
    hata[0] = LLMHatasi("500")
    with pytest.raises(LLMHatasi):
        llm.tamamla([], [])


class _Ses:
    def __init__(self, veri: bytes | None):
        self.veri, self.sayac = veri, 0

    def sentezle(self, metin):
        self.sayac += 1
        if self.veri is None:
            raise TTSHatasi("yok")
        return self.veri

    def akis(self, metin):
        yield self.sentezle(metin)


def test_tts_yedek_onbellek_ve_bekleme():
    ana, yedek = _Ses(b"ana"), _Ses(b"yedek")
    t = YedekliTTS([ana, yedek])
    assert t.sentezle("Merhaba") == t.sentezle("Merhaba") == b"ana"
    assert (ana.sayac, yedek.sayac) == (1, 0)
    ana.veri = None
    assert t.sentezle("Bir") == t.sentezle("İki") == b"yedek"
    assert (ana.sayac, yedek.sayac) == (2, 2)  # hatadan sonra ana ses bekleme süresince denenmez
    with pytest.raises(TTSHatasi):
        YedekliTTS([_Ses(None)]).sentezle("x")


def test_okunus():
    assert okunus("3+1 daire, 3.200.000 TL, 20 m²") == "üç artı bir daire, üç milyon iki yüz bin lira, yirmi metrekare"
    assert okunus("İmar emsali 0,30. Saat 14:30.") == "İmar emsali sıfır virgül otuz. Saat on dört otuz."
    assert okunus("3. katta, yarın 09:05 ve 14:00") == "üçüncü katta, yarın dokuz sıfır beş ve on dört"
    assert okunus("1025 numara, tel 05551234567").startswith("bin yirmi beş numara, tel sıfır beş beş beş bir")
    assert okunus("Fiyatı 24.000 TL, 10. kat") == "Fiyatı yirmi dört bin lira, onuncu kat"


def test_kisa_soz_dusuk_guvenle_kabul_edilir_onay_edilmez():
    assert stt_guveni("Selam.", 0.4, 0.55) == 0.55 and stt_guveni("Selam.", 0.2, 0.55) == 0.2
    assert stt_guveni("Evet.", 0.5, 0.55) == 0.5  # randevu onayı tam güven ister
    assert stt_guveni("1025 numaralı ilan", 0.5, 0.55) == 0.5 and stt_guveni("Selam.", 0.9, 0.55) == 0.9


def test_yanki_mi():
    soylenen = "1025 numaralı ilan, bina 20 yaşında; fiyatı 3.200.000 TL."
    assert yanki_mi("Bina 20 yaşında, fiyatı", soylenen)
    assert yanki_mi("Örnek Emlak Ofisi'nin Yapay Zeka Asistanıyım. Görüşmemiz yazıya dökülür.",
                    "Merhaba, ben Örnek Emlak Ofisi'nin yapay zekâ asistanıyım; görüşmemiz yazıya dökülüyor.")
    assert not yanki_mi("1025 numaralı ilan", soylenen)  # seçim olabilir
    assert not yanki_mi("Fiyatı", soylenen) and not yanki_mi("bina kaç yaşında peki", soylenen)


def test_tts_akisi_yedege_gecer_ve_yarida_kalani_saklamaz():
    class Yarim(_Ses):
        def akis(self, metin):
            yield b"1"
            raise TTSHatasi("koptu")
    t = YedekliTTS([_Ses(None), _Ses(b"yedek")])
    assert list(t.akis("Merhaba")) == [b"yedek"]
    y = YedekliTTS([Yarim(b""), _Ses(b"yedek")])
    assert list(y.akis("Merhaba")) == [b"1"] and not y._onbellek
    ana = _Ses(b"ana")
    o = YedekliTTS([ana])
    assert list(o.akis("Merhaba")) == list(o.akis("Merhaba")) == [b"ana"] and ana.sayac == 1


def _ses_gonder(client, gid, **form):
    return client.post(f"/api/gorusme/{gid}/ses?akis=1", data=form,
                       files={"ses": ("t.wav", sessiz_wav(1.0), "audio/wav")}).json()


def test_akis_modunda_metin_hemen_ses_ayri_uctan(app, client):
    r = client.post("/api/gorusme?akis=1").json()
    assert r["ses"] is None and app.state.adapters.tts.metinler == []
    ses = client.get(f"/api/gorusme/{r['gorusme_id']}/son-ses")
    assert ses.status_code == 200 and ses.headers["content-type"] == "audio/wav" and ses.content[:4] == b"RIFF"
    assert app.state.adapters.tts.metinler == [r["cevap"]]
    app.state.adapters.tts.hata = True
    assert client.get(f"/api/gorusme/{r['gorusme_id']}/son-ses").status_code == 503


def test_soz_kesmede_yanki_ve_gurultu_yok_sayilir(app, client):
    app.state.adapters.stt = FakeSTT([STTSonucu("görüşmemiz yazıya dökülüyor", 0.9), STTSonucu("", 0.0),
                                      STTSonucu("bir dakika", 0.9)])
    gid = client.post("/api/gorusme?akis=1").json()["gorusme_id"]
    assert _ses_gonder(client, gid, kesme="true") == {"yok_say": True}
    assert _ses_gonder(client, gid, kesme="true") == {"yok_say": True}
    assert _ses_gonder(client, gid, kesme="true")["taninan"] == "bir dakika"
    assert len(client.get(f"/api/gorusme/{gid}").json()["transkript"]) == 3  # yok sayılanlar kaydedilmez


def _kart(no, fiyat, semt="Çünür", **ek):
    oz = [{"alan": a, "deger": d, "etiket": a, "temel": True} for a, d in ek.items()]
    return {"ilan_no": no, "semt": semt, "fiyat": fiyat, "ozellikler": oz}


def test_kanit_tek_ilanda_soylenen_alanlar():
    metin = "1025 numaralı ilan fiyatı 3.200.000 TL, 125 metrekare, otoparkı var."
    k = _kart(1025, "3.200.000 TL", metrekare="125 m²", otopark="var", oda="3+1")
    s = kanitlar(metin, [k])
    assert [x["alan"] for x in s] == ["ilan_no", "fiyat", "metrekare", "otopark"]  # oda söylenmedi
    assert metin[s[1]["bas"]:s[1]["son"]] == "3.200.000 TL" and [x["oran"] for x in s] == sorted(x["oran"] for x in s)


def test_kanit_iki_ilanda_deger_kendi_ilanina_yazilir():
    metin = "Uyan ilanlar: 1025 numara, Çünür, 3+1, 3.200.000 TL; 1026 numara, Çünür, 3+1, 3.450.000 TL."
    s = kanitlar(metin, [_kart(1025, "3.200.000 TL", oda="3+1"), _kart(1026, "3.450.000 TL", oda="3+1")])
    sira = ("ilan_no", "semt", "oda", "fiyat")
    assert [(x["ilan"], x["alan"]) for x in s] == [(i, a) for i in (1025, 1026) for a in sira]
    assert kanitlar("Fiyatı 13.200.000 TL", [_kart(1025, "3.200.000 TL")]) == []  # başka sayının parçası sayılmaz


def test_ses_secici_yerel_seste_internete_cikmaz():
    s = SesSecici("ava", _Ses(b"piper"))
    motorlar = lambda z: [type(x).__name__ for x in z.saglayicilar]  # noqa: E731
    assert motorlar(s.zincir("brian")) == ["EdgeTTS", "SupertonicTTS", "_Ses"]
    assert s.zincir("brian").saglayicilar[1].ses == "M1"  # yedek ses aynı cinsiyette
    assert motorlar(s.zincir("f1")) == ["SupertonicTTS", "_Ses"]
    assert s.zincir("yok") is s.zincir("ava", 1.01) and s.zincir("ava", 9).saglayicilar[0].oran == "+30%"


class _Yavas(_Ses):
    yarisir = True

    def __init__(self, veri, sure):
        super().__init__(veri)
        self.sure = sure

    def sentezle(self, metin):
        time.sleep(self.sure)
        return super().sentezle(metin)


def test_ana_ses_gecikirse_yerel_ses_okur():
    yavas = _Yavas(b"ana", 0.4)
    t = YedekliTTS([yavas, _Ses(b"yerel")], yaris_s=0.05)
    assert list(t.akis("Merhaba")) == [b"yerel"]
    assert list(t.akis("Selam")) == [b"yerel"] and t._atla[0] > 0  # bir süre yeniden beklenmez
    time.sleep(0.6)
    assert list(t.akis("Merhaba")) == [b"ana"]  # geç gelen ses boşa gitmez, önbellekten okunur
    assert list(YedekliTTS([_Yavas(b"ana", 0), _Ses(b"yerel")]).akis("Merhaba")) == [b"ana"]
    assert list(YedekliTTS([_Yavas(b"ana", 0.2), _Ses(None)], yaris_s=0.05).akis("Merhaba")) == [b"ana"]
    bas = time.monotonic()  # yedek daha yavaşsa beklenmez
    assert list(YedekliTTS([_Yavas(b"ana", 0.1), _Yavas(b"yerel", 1)], yaris_s=0.05).akis("Merhaba")) == [b"ana"]
    assert time.monotonic() - bas < 0.7
    assert list(YedekliTTS([_Yavas(None, 0), _Ses(b"yerel")]).akis("Merhaba")) == [b"yerel"]


def test_ses_uclari(app, client):
    v = client.get("/api/sesler").json()
    assert v["varsayilan"] in {s["id"] for s in v["sesler"]} and any(s["yerel"] for s in v["sesler"])
    assert client.get("/api/ses-ornek?ses=f1&hiz=1.1").headers["content-type"] == "audio/wav"
    assert client.get("/api/ses-ornek?hiz=abc").status_code == 422


def test_kart_ekran_icin_yeterli_ve_her_aktif_ilanin_fotografi_var(session):
    from sqlalchemy import select

    from emlakasistan.chat.tools import kart
    from emlakasistan.models import Ilan
    kartlar = [kart(i) for i in session.scalars(select(Ilan).where(Ilan.durum == "aktif"))]
    assert kartlar and all(k["islem"] in ("kiralık", "satılık") and k["ozellikler"] for k in kartlar)
    assert not any(o["alan"] in ("oda", "kat") for k in kartlar if k["tur"] == "arsa" for o in k["ozellikler"])
    assert [k["ilan_no"] for k in kartlar if not k["foto"]] == []


def test_ana_sayfa_ilanlari_ve_sesli_gorusmeyi_gosterir(client, session):
    from sqlalchemy import func, select

    from emlakasistan.models import Ilan
    aktif = session.scalar(select(func.count()).select_from(Ilan).where(Ilan.durum == "aktif"))
    pasif = session.scalars(select(Ilan.ilan_no).where(Ilan.durum != "aktif")).all()
    s = client.get("/").text
    assert s.count(' data-sor="') == aktif and not any(f'data-sor="{n}"' in s for n in pasif)
    assert s.index('id="ilanlar"') < s.index('id="sesli"') and 'data-tema="vitrin"' in s and 'class="temalar"' not in s
    assert 'data-tema="gol"' in client.get("/?tema=gol").text
    assert 'data-tema="vitrin"' in client.get("/?tema=<script>").text


def test_groq_calismazsa_gemini_cevaplar():
    llm = YedekliLLM([FakeLLM([LLMHatasi("bağlantı yok")]), FakeLLM([LLMCevabi(metin="4. katta")])])
    assert llm.tamamla([], []).metin == "4. katta"
    stt = YedekliSTT([FakeSTT([STTHatasi("bağlantı yok")]), FakeSTT([STTSonucu("merhaba", 0.7)])])
    assert stt.tani(b"").metin == "merhaba"


def test_groq_calisiyorsa_gemini_cagrilmaz():
    yedek = FakeLLM()
    assert YedekliLLM([FakeLLM([LLMCevabi(metin="ana")]), yedek]).tamamla([], []).metin == "ana"
    assert yedek.cagrilar == []


def test_calismayan_servis_bir_sure_atlanir(monkeypatch):
    ana, yedek = FakeLLM([LLMHatasi("bağlantı yok")]), FakeLLM()
    llm = YedekliLLM([ana, yedek])
    llm.tamamla([], [])
    llm.tamamla([], [])
    assert (len(ana.cagrilar), len(yedek.cagrilar)) == (1, 2)
    monkeypatch.setattr(YedekliLLM, "ATLAMA_SN", -1)
    llm._atla = [0.0, 0.0]
    llm.tamamla([], [])
    assert len(ana.cagrilar) == 2


def test_butun_servisler_hata_verirse_hata_iletilir():
    with pytest.raises(LLMHatasi, match="ikinci"):
        YedekliLLM([FakeLLM([LLMHatasi("ilk")]), FakeLLM([LLMHatasi("ikinci")])]).tamamla([], [])
    with pytest.raises(STTHatasi, match="ikinci"):
        YedekliSTT([FakeSTT([STTHatasi("ilk")]), FakeSTT([STTHatasi("ikinci")])]).tani(b"")


def test_gemini_istegi_arac_cagrisini_imzalar_ve_gecmisi_degistirmez():
    mesajlar = [{"role": "user", "content": "x"}, {"role": "assistant", "tool_calls": [{"id": "1"}]}]
    govde = GeminiLLM("u", "k", "m")._govde(mesajlar, [], "m")
    assert govde["messages"][1]["tool_calls"][0]["extra_content"] == GeminiLLM.IMZA
    assert mesajlar[1]["tool_calls"] == [{"id": "1"}]


@pytest.mark.parametrize(("yanit", "beklenen"), [
    ("Kaçıncı katta?", STTSonucu("Kaçıncı katta?", GeminiSTT.GUVEN)), ("YOK", STTSonucu("", 0.0)),
    ("", STTSonucu("", 0.0)),
])
def test_gemini_stt_cevabi(monkeypatch, yanit, beklenen):
    govde = {"candidates": [{"content": {"parts": [{"text": yanit}]}}]}
    monkeypatch.setattr(httpx, "post", lambda url, **_: httpx.Response(
        200, json=govde, request=httpx.Request("POST", url)))
    assert GeminiSTT("https://g", "k", "m").tani(b"wav") == beklenen


@pytest.mark.parametrize("yanit", [(402, {"error": {}}), (200, {"candidates": []})])
def test_gemini_stt_hatasi(monkeypatch, yanit):
    monkeypatch.setattr(httpx, "post", lambda url, **_: httpx.Response(
        yanit[0], json=yanit[1], request=httpx.Request("POST", url)))
    with pytest.raises(STTHatasi):
        GeminiSTT("https://g", "k", "m").tani(b"wav")


@pytest.mark.parametrize(("anahtar", "yedekli"), [("", False), ("k", True)])
def test_gemini_yedegi_yalnizca_anahtar_varsa_kurulur(anahtar, yedekli):
    a = build_adapters(Settings(services="gercek", groq_api_key="g", llm_api_key="g", gemini_api_key=anahtar))
    assert isinstance(a.stt, YedekliSTT) is yedekli
    assert isinstance(a.llm.ic, YedekliLLM) is yedekli
    assert (a.gemini_once is not None) is yedekli
    if yedekli:
        assert isinstance(a.stt.zincir[0], GroqWhisperSTT)
        assert isinstance(a.gemini_once.stt.zincir[0], GeminiSTT)
        assert isinstance(a.gemini_once.llm.ic.zincir[0], GeminiLLM)


def test_kalan_istek_groq_basligindan_okunur(monkeypatch):
    monkeypatch.setattr(yedek, "KALAN", {})
    yedek.kalan_yaz("cevap", {"x-ratelimit-remaining-requests": "58"})
    yedek.kalan_yaz("anlama", {})
    assert yedek.KALAN == {"cevap": 58}
