"""Görüşme yöneticisi: bir konuşma turunu işler (FR-01, FR-02, FR-11, FR-14, FR-15; NFR-06, NFR-07, NFR-09).

Tur akışı:
 1. Müşteri cümlesi önce transkripte yazılır (NFR-07: hata olsa da kaybolmaz).
 2. Boş veya düşük güvenli tanıma tekrar istenir; art arda ikincisinde devir önerilir (FR-15, ST-3).
 3. Devredilmiş görüşmede asistan yalnızca danışmanın döneceğini söyler (AC-06.2).
 4. Sesli onay bekleniyorsa evet/hayır deterministik değerlendirilir (FR-14, ST-4).
 5. Devir konuları anahtar kelimeyle yakalanır (FR-11); kalan her şey LLM ve araçlarla işlenir.
 6. LLM'in serbest cevabı uydurma bilgi denetiminden ve kısaltmadan geçer (NFR-06, NFR-09).
"""
import json
import logging
import re
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from ..adapters import Adapters
from ..adapters.llm import LLMHatasi
from ..clock import Clock
from ..config import Settings
from ..domain.validation import GirdiHatasi, telefon_dogrula
from ..models import Gorusme, Ilan, Tur
from ..services import Bulunamadi, KuralIhlali, randevu_service
from . import templates_tr as T
from .grounding import ENGEL_CEVABI, dogrula_cevap, izinli_degerler, kisa_mi, kisalt
from .handoff import devir_nedeni
from .normalize import normallestir, tr_kucuk
from .states import ASISTANDA, DEVREDILDI, HAREKETSIZLIK_DK, gorusme_gecisi
from .tools import ARACLAR, ISLEYICILER, AracSonucu, Baglam, ilan_dict, ilan_onayla, kart, randevulari_listele

log = logging.getLogger("emlakasistan.sohbet")
ARAC_DONGUSU = 4
GECMIS_MESAJ = 12
BASARISIZ_SINIRI = 2  # FR-15

HAYIR = re.compile(r"\b(hayır|hayir|yanlış|yanlis|değil|degil|istemiyorum|vazgeçtim)\b")
# Günlük konuşmada onay anlamına gelen olumsuz kalıplar ("sorun değil") ve soru biçimi ("doğru değil mi")
ONAY_KALIPLARI = re.compile(r"\b(sorun|problem|mahzur)(u)? (yok|değil|degil)\b|\bfark etmez\b|\bfarketmez\b")
DEGIL_MI = re.compile(r"\b(değil|degil) m[ıi]\b")
EVET = re.compile(r"\b(evet|doğru|dogru|aynen|onaylıyorum|onayliyorum|tamam|olur|uygun|he)\b")
SORU = re.compile(r"\b(m[ıiuü]|m[ıiuü]s[ıiuü]n[ıiuü]z)\b|\?")
# Aday ilan seçilirken cümlede ayrıca bir soru olup olmadığı ("1025'in fiyatı ne kadar?", "1026'da otopark var mı")
ILAN_SORUSU = re.compile(r"\?|\b(ne|neler|nedir|kaç|nasıl|nerede|nereye|hangi|var m[ıi]|yok mu)\b")
# Model araç çağırmadan yalnızca bir alan adı döndürdüğünde ("asansör", "balkon"): cümle değil, küçük harfli 1-2 kelime
ALAN_ADI_CEVABI = re.compile(r"[a-zçğıöşü_]+(?: [a-zçğıöşü_]+)?")

SISTEM = """Türkçe konuşan sesli bir asistansın. Çalıştığın yer: {ofis}. Görevin: müşterinin ilgilendiği ilanı anlamak,
ilan sorularını cevaplamak ve gösterim randevusu almasına yardım etmek.
Kurallar:
- Bilgiyi YALNIZCA araç sonuçlarından al. Fiyat, adres, metrekare, imar, saat gibi hiçbir bilgiyi uydurma.
- İlan numarası söylenirse ilan_getir; tarif edilirse veya ne aradığı anlatılırsa ilan_ara kullan.
- Müşteri okunan ilanlardan birini seçerse ilan_onayla; ilan sorusu için ilan_bilgisi kullan.
- Randevu için önce bos_saatleri_bul; müşteri saat seçip ad ve telefon verince randevu_bilgileri.
- İptal veya taşıma için önce randevularimi_bul ile telefonu al.
- Pazarlık, indirim, sözleşme, kredi, şikayet veya insanla görüşme isteğinde devret.
- Cevabın sesli okunur: genelde tek kısa cümle, en fazla 2 cümle kur; kendini yeniden tanıtma, soruyu tekrarlama.
- Müşterinin sözü konuşma tanımadan gelir; yanlış yazılmış kelimeyi bağlama göre yorumla. Emin değilsen tahmin etme,
  tek bir kısa soruyla netleştir (ör. "Kiralık mı satılık mı?").
- İlanı övme, pazarlama yapma. Tarihleri YYYY-AA-GG, saatleri SS:DD ver.
Şu an: {simdi} ({gun}). Yarın: {yarin}.
Önümüzdeki günler: {gunler}. Müşteri gün adı söylerse ("Pazartesi") tarihi bu listeden al; kendin hesaplama.
Durum: onaylı ilan={onayli}, okunan adaylar={adaylar}, doğrulanmış telefon={telefon}."""


@dataclass
class TurSonucu:
    cevap: str
    durum: str
    kartlar: list[dict] = field(default_factory=list)
    taninan: str | None = None
    ses: bytes | None = None
    # NFR-02 ölçümü için bileşen süreleri (ms): stt, llm, tts
    sureler: dict[str, float] = field(default_factory=dict)


def evet_mi(metin: str) -> bool | None:
    """Sesli onay cevabı: True evet, False hayır, None belirsiz. 'Doğru değil' hayır sayılır."""
    k = tr_kucuk(metin)
    if DEGIL_MI.search(k):  # "doğru değil mi?" belirsiz: tekrar sorulur
        return None
    k = ONAY_KALIPLARI.sub("evet", k)
    if HAYIR.search(k):
        return False
    if SORU.search(k):  # "olur mu?", "uygun mu?" onay değil sorudur
        return None
    if EVET.search(k):
        return True
    return None


class Asistan:
    def __init__(self, session: Session, clock: Clock, adapters: Adapters, settings: Settings, *, sesli: bool = True):
        self.sesli = sesli  # False: ses cevaba gömülmez, ekran /son-ses akışından alır
        self.session, self.clock, self.adapters, self.settings = session, clock, adapters, settings
        self._llm_ms = 0.0

    # ------------------------------------------------------------------ görüşme yaşam döngüsü

    def baslat(self) -> tuple[str, TurSonucu]:
        simdi = self.clock.now()
        g = Gorusme(id=str(uuid.uuid4()), baslangic=simdi, son_tur_zamani=simdi, durum=ASISTANDA,
                    konusulan_ilanlar="", durum_verisi="{}")
        self.session.add(g)
        cevap = T.karsilama(self.settings.office_name)
        self._tur_yaz(g, "asistan", cevap)
        self.session.commit()
        return g.id, self._sonuc(g, cevap)

    def getir(self, gorusme_id: str) -> Gorusme:
        g = self.session.get(Gorusme, gorusme_id)
        if g is None:
            raise Bulunamadi("GORUSME_YOK", "Görüşme bulunamadı.")
        if g.durum == ASISTANDA and self.clock.now() - g.son_tur_zamani > timedelta(minutes=HAREKETSIZLIK_DK):
            g.durum, g.bitis = gorusme_gecisi(g.durum, "hareketsizlik"), self.clock.now()
            self.session.commit()
        return g

    def kapat(self, gorusme_id: str) -> Gorusme:
        g = self.getir(gorusme_id)
        if g.durum in (ASISTANDA, DEVREDILDI):
            g.durum = gorusme_gecisi(g.durum, "kapat")
            g.bitis = g.bitis or self.clock.now()
            self.session.commit()
        return g

    # ------------------------------------------------------------------ tur

    def tur(self, gorusme_id: str, metin: str, guven: float | None = None) -> TurSonucu:
        g = self.getir(gorusme_id)
        if g.durum not in (ASISTANDA, DEVREDILDI):
            raise KuralIhlali("GORUSME_KAPALI", "Bu görüşme sona erdi; yeniden 'Ara' düğmesine basabilirsiniz.")
        if metin.strip():  # NFR-07: müşteri cümlesi işlemden önce kalıcı olarak yazılır
            self._tur_yaz(g, "musteri", metin)
            self.session.commit()
        durum = json.loads(g.durum_verisi or "{}")
        anlasildi = bool(metin.strip()) and (guven is None or guven >= self.settings.stt_min_confidence)
        try:
            if not anlasildi:
                cevap, kartlar = self._anlasilamadi(durum), []
            else:
                durum["basarisiz"] = 0
                cevap, kartlar = self._anlasilan_tur(g, durum, metin)
                if not kartlar and (no := durum.get("onayli_ilan")):  # sahnedeki ilan üzerine konuşuluyor
                    kartlar = [kart(self.session.get(Ilan, no))]
            g.durum_verisi = json.dumps(durum, ensure_ascii=False)
        except (KuralIhlali, Bulunamadi):
            raise
        except Exception:  # SRS 6.4: beklenmeyen hata; yarım kayıt bırakılmaz, ayrıntı yalnızca günlükte
            log.exception("Tur işlenirken beklenmeyen hata (görüşme %s)", gorusme_id)
            self.session.rollback()
            g = self.getir(gorusme_id)
            cevap, kartlar = T.GENEL_HATA, []
        self._tur_yaz(g, "asistan", cevap)
        self.session.commit()
        return self._sonuc(g, cevap, kartlar)

    def teknik_sorun_turu(self, gorusme_id: str) -> TurSonucu:
        """STT servisi çalışmadığında (NFR-07, BUG-05): özür mesajı transkripte yazılır ve seslendirilir."""
        g = self.getir(gorusme_id)
        self._tur_yaz(g, "asistan", T.TEKNIK_SORUN)
        self.session.commit()
        return self._sonuc(g, T.TEKNIK_SORUN)

    def basarisiz_tur(self, gorusme_id: str) -> TurSonucu:
        """Ses API'si kısa/uzun/boş kaydı reddettiğinde (Y-15) tur başarısız sayılır."""
        return self.tur(gorusme_id, "", guven=0.0)

    def _anlasilamadi(self, durum: dict) -> str:
        durum["basarisiz"] = durum.get("basarisiz", 0) + 1
        if durum["basarisiz"] >= BASARISIZ_SINIRI:
            durum["devir_onerildi"] = True
            return T.DEVIR_ONERISI
        return T.ANLASILAMADI

    def _anlasilan_tur(self, g: Gorusme, durum: dict, metin: str) -> tuple[str, list]:
        normal = normallestir(metin)
        b = Baglam(self.session, self.clock, g, durum)
        # Devir önerisi yalnızca hemen sonraki tur için geçerlidir; müşteri başka bir şey söylerse düşer.
        devir_onerisi_vardi = durum.pop("devir_onerildi", False)
        if g.durum == DEVREDILDI:
            return self._devir_sonrasi(g, normal), []
        if durum.get("asama") == "onay_bekleniyor":
            cevap = self._onay(b, metin)
            if cevap is not None:
                return cevap, []
        if (neden := devir_nedeni(normal)) or (devir_onerisi_vardi and evet_mi(normal)):
            return ISLEYICILER["devret"](b, neden or "insanla görüşme isteği").son_cevap, []
        if (len(durum.get("aday_ilanlar") or []) >= 1) and (secim := self._aday_secimi(b, normal)):
            secildi = secim.veri.get("ilan_no") is not None and secim.veri.get("ilan_no") == durum.get("onayli_ilan")
            if not (secildi and ILAN_SORUSU.search(tr_kucuk(normal))):
                return secim.son_cevap, secim.kartlar
            # BUG-04: "1025 numaralı ilanın fiyatı ne kadar?" ilanı seçer, soru da aynı turda cevaplanır
            cevap, kartlar = self._llm_turu(b, normal)
            return cevap, secim.kartlar + kartlar
        return self._llm_turu(b, normal)

    # ------------------------------------------------------------------ deterministik adımlar

    def _devir_sonrasi(self, g: Gorusme, normal: str) -> str:
        """UC-04 6: devirden sonra verilen telefon özete eklenir; diğer her şeye danışmanın döneceği söylenir."""
        for aday in re.findall(r"0\d{10}", normal):
            try:
                tel = telefon_dogrula(aday)
            except GirdiHatasi:
                continue
            g.musteri_telefon = tel
            ozet = json.loads(g.devir_ozeti or "{}")
            ozet["telefon"] = tel
            ozet.pop("not", None)
            g.devir_ozeti = json.dumps(ozet, ensure_ascii=False)
            return f"Teşekkürler, {T.telefon_okunusu(tel)} numaranızı danışmanınıza ilettim."
        return T.DEVIR_SONRASI

    def _aday_secimi(self, b: Baglam, normal: str) -> AracSonucu | None:
        """Okunan ilanlardan biri numarasıyla söylenirse veya tek aday 'evet' ile onaylanırsa ilan onaylanır."""
        adaylar = b.durum["aday_ilanlar"]
        for no in adaylar:
            if re.search(rf"\b{no}\b", normal):
                return ilan_onayla(b, no)
        if len(adaylar) == 1:
            karar = evet_mi(normal)
            if karar is True and not re.search(r"\d", normal):
                return ilan_onayla(b, adaylar[0])
            if karar is False and not re.search(r"\d", normal):
                b.durum["aday_ilanlar"] = []
                return AracSonucu({}, "Anladım. İlan numarasını söyler misiniz ya da ilanı tarif edebilir misiniz?")
        return None

    def _onay(self, b: Baglam, metin: str) -> str | None:
        karar = evet_mi(metin)
        bekleyen = b.durum.get("bekleyen") or {}
        if karar is None:
            return "Onaylıyorsanız 'evet', yanlışsa 'hayır' der misiniz?"
        b.durum.update(asama=None, bekleyen=None)
        if karar is False:
            if bekleyen.get("islem") in ("randevu", "telefon"):
                b.durum["asama"] = "bilgi_bekleniyor"
                return "Anladım, kaydetmedim. Telefon numaranızı ve gerekiyorsa adınızı yeniden söyler misiniz?"
            return "Anladım, işlemi yapmadım. Başka nasıl yardımcı olabilirim?"
        return self._bekleyeni_yap(b, bekleyen)

    def _bekleyeni_yap(self, b: Baglam, p: dict) -> str:
        islem = p.get("islem")
        try:
            if islem == "randevu":
                return self._randevu_olustur(b, p)
            if islem == "telefon":
                return randevulari_listele(b, p["telefon"])
            if islem == "iptal":
                randevu_service.iptal(self.session, self.clock, p["randevu_id"], b.durum["dogrulanmis_telefon"])
                return "Randevunuz iptal edildi."
            if islem == "tasi":
                yeni = randevu_service.tasi(self.session, self.clock, p["randevu_id"], b.durum["dogrulanmis_telefon"],
                                            datetime.fromisoformat(p["yeni_baslangic"]))
                b.durum["randevular"] = [yeni.id if i == p["randevu_id"] else i for i in b.durum.get("randevular", [])]
                return (f"Randevunuz taşındı: yeni randevunuz {T.zaman_metni(yeni.baslangic, b.simdi)}. "
                        f"Buluşma noktası: {yeni.ilan.bulusma}.")
        except KuralIhlali as e:
            return self._ihlal_cevabi(b, islem, e)
        except Bulunamadi as e:
            return e.mesaj
        return "Size nasıl yardımcı olabilirim?"

    def _randevu_olustur(self, b: Baglam, p: dict) -> str:
        r = randevu_service.olustur(self.session, self.clock, ilan_no=p["ilan_no"],
                                    baslangic=datetime.fromisoformat(p["baslangic"]), ad=p["ad"],
                                    telefon=p["telefon"], kvkk_zamani=b.gorusme.kvkk_zamani)
        b.gorusme.musteri_ad, b.gorusme.musteri_telefon = r.musteri.ad, r.musteri.telefon
        return T.randevu_ozeti(r, b.simdi)

    def _ihlal_cevabi(self, b: Baglam, islem: str | None, e: KuralIhlali) -> str:
        if e.kod in ("BR-01", "BR-02") and islem == "randevu":
            oneri = ISLEYICILER["bos_saatleri_bul"](b).son_cevap
            return f"Özür dilerim, {e.mesaj[0].lower()}{e.mesaj[1:]} {oneri}"
        if e.kod == "BR-01" and islem == "tasi":
            return f"{e.mesaj} Eski randevunuz değişmedi; başka bir saat söyler misiniz?"
        if e.kod == "BR-04":
            return f"{e.mesaj} İsterseniz mevcut randevularınızdan birini iptal edebilirsiniz."
        if e.kod == "BR-03":
            b.durum["devir_onerildi"] = True
            return f"{e.mesaj} İsterseniz sizi danışmanınıza aktarabilirim."
        return e.mesaj

    # ------------------------------------------------------------------ LLM

    def _sistem_mesaji(self, b: Baglam) -> str:
        simdi = b.simdi
        return SISTEM.format(ofis=self.settings.office_name, simdi=simdi.isoformat(timespec="minutes"),
                             gun=T.GUNLER[simdi.weekday()], yarin=(simdi + timedelta(days=1)).date().isoformat(),
                             gunler=self._gun_tablosu(simdi),
                             onayli=b.durum.get("onayli_ilan") or "yok", adaylar=b.durum.get("aday_ilanlar") or "yok",
                             telefon="var" if b.durum.get("dogrulanmis_telefon") else "yok")

    @staticmethod
    def _gun_tablosu(simdi: datetime) -> str:
        """BUG-09: bugünden itibaren 7 gün, 'Pazartesi=2027-01-04' biçiminde (gün adı → tarih modele bırakılmaz)."""
        gunler = []
        for i in range(7):
            t = (simdi + timedelta(days=i)).date()
            ek = " (bugün)" if i == 0 else " (yarın)" if i == 1 else ""
            gunler.append(f"{T.GUNLER[t.weekday()]}={t.isoformat()}{ek}")
        return ", ".join(gunler)

    def _llm_turu(self, b: Baglam, normal: str) -> tuple[str, list]:
        baslangic = time.perf_counter()
        try:
            return self._llm_dongusu(b, normal)
        finally:
            self._llm_ms += (time.perf_counter() - baslangic) * 1000

    def _llm_dongusu(self, b: Baglam, normal: str) -> tuple[str, list]:
        gecmis = b.durum.setdefault("gecmis", [])
        mesajlar = [{"role": "system", "content": self._sistem_mesaji(b)}, *gecmis[-GECMIS_MESAJ:],
                    {"role": "user", "content": normal}]
        sonuclar: list[AracSonucu] = []
        cevap, kartlar = None, []
        try:
            for _ in range(ARAC_DONGUSU):
                yanit = self.adapters.llm.tamamla(mesajlar, ARACLAR)
                if not yanit.araclar:
                    cevap = self._serbest_cevap(b, yanit.metin or "", sonuclar, normal)
                    break
                mesajlar.append({"role": "assistant", "content": yanit.metin, "tool_calls": [
                    {"id": c.id, "type": "function",
                     "function": {"name": c.ad, "arguments": json.dumps(c.argumanlar, ensure_ascii=False)}}
                    for c in yanit.araclar]})
                for c in yanit.araclar:
                    s = self._arac_calistir(b, c.ad, c.argumanlar)
                    sonuclar.append(s)
                    kartlar += s.kartlar
                    mesajlar.append({"role": "tool", "tool_call_id": c.id,
                                     "content": json.dumps({"veri": s.veri, "soylenen": s.son_cevap},
                                                           ensure_ascii=False, default=str)})
                    if s.son_cevap and cevap is None:
                        cevap = s.son_cevap
                if cevap is not None:
                    break
        except LLMHatasi as e:
            log.warning("LLM hatası: %s", e)
            return T.TEKNIK_SORUN, []
        cevap = cevap or "Size nasıl yardımcı olabilirim?"
        gecmis += [{"role": "user", "content": normal}, {"role": "assistant", "content": cevap}]
        del gecmis[:-GECMIS_MESAJ]
        return cevap, kartlar

    def _arac_calistir(self, b: Baglam, ad: str, argumanlar: dict) -> AracSonucu:
        isleyici = ISLEYICILER.get(ad)
        if isleyici is None:
            return AracSonucu({"hata": f"bilinmeyen araç {ad}"})
        try:
            return isleyici(b, **argumanlar)
        except TypeError as e:  # LLM eksik/fazla parametre verdi
            log.warning("Araç parametre hatası %s: %s", ad, e)
            return AracSonucu({"hata": "parametreler geçersiz"})

    @staticmethod
    def _alan_adi_kacmis(metin: str, normal: str) -> bool:
        """BUG-02: araç çağrısı metne kaçmış mı? Model 1-2 küçük harfli kelime döndürdü, müşteri bir soru sordu ve
        bu kelime(ler) sorunun içinde geçiyor ("asansör var mı?" → "asansör"). "tamam", "rica ederim" gibi normal
        kısa cevaplar bu üç koşulu birlikte sağlamaz (PR #9 incelemesi, TC-U-106)."""
        kelimeler = metin.strip()
        if not ALAN_ADI_CEVABI.fullmatch(kelimeler):
            return False
        soru = tr_kucuk(normal)
        return bool(ILAN_SORUSU.search(soru)) and all(k in soru for k in kelimeler.split())

    def _serbest_cevap(self, b: Baglam, metin: str, sonuclar: list[AracSonucu], normal: str) -> str:
        if not sonuclar and self._alan_adi_kacmis(metin, normal):
            # BUG-02: araç çağrısı metne kaçmış; alan ilanda varsa değeri, yoksa "bu bilgi ilanda yok" söylenir
            log.warning("ARAC_YERINE_METIN gorusme=%s cevap=%r", b.gorusme.id, metin)
            no = re.search(r"\b\d{4}\b", normal)  # ilan onaylanmadıysa müşterinin söylediği numara
            return ISLEYICILER["ilan_bilgisi"](b, alanlar=[metin.strip().replace(" ", "_")],
                                               ilan_no=no.group(0) if no else None).son_cevap
        ilanlar = [self.session.get(Ilan, no) for no in
                   [b.durum.get("onayli_ilan"), *(b.durum.get("aday_ilanlar") or [])] if no]
        # BUG-06: bu görüşmede önceden söylenenler (denetlenmiş asistan cevapları, müşteri cümleleri) de izinli
        onceki = [m["content"] for m in b.durum.get("gecmis", []) if m.get("content")]
        izinli = izinli_degerler([s.veri for s in sonuclar], [ilan_dict(i) for i in ilanlar if i], normal, onceki)
        if not dogrula_cevap(metin, izinli):
            log.warning("GROUNDING_RED gorusme=%s cevap=%r", b.gorusme.id, metin)
            return ENGEL_CEVABI
        return metin if kisa_mi(metin) else kisalt(metin)

    # ------------------------------------------------------------------ yardımcılar

    def _tur_yaz(self, g: Gorusme, konusan: str, metin: str) -> None:
        simdi = self.clock.now()
        g.turlar.append(Tur(konusan=konusan, metin=metin, zaman=simdi))
        g.son_tur_zamani = simdi

    def _sonuc(self, g: Gorusme, cevap: str, kartlar: list | None = None) -> TurSonucu:
        sonuc = TurSonucu(cevap=cevap, durum=g.durum, kartlar=kartlar or [], sureler={"llm": round(self._llm_ms, 1)})
        self._llm_ms = 0.0
        if not self.sesli:
            return sonuc
        baslangic = time.perf_counter()
        try:
            sonuc.ses = self.adapters.tts.sentezle(cevap)
        except Exception as e:  # NFR-07: TTS çalışmazsa cevap yalnızca yazılı gösterilir
            log.warning("TTS hatası: %s", e)
        sonuc.sureler["tts"] = round((time.perf_counter() - baslangic) * 1000, 1)
        return sonuc
