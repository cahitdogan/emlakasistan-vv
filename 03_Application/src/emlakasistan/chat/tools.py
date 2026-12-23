"""LLM'in çağırabildiği araçlar. Her araç girdiyi doğrular, kuralları servis katmanında uygular ve müşteriye
okunacak cevabı şablondan kurar (son_cevap). Böylece kritik bilgi LLM tarafından üretilmez (NFR-06)."""
import json
from dataclasses import dataclass, field
from datetime import date, datetime, time
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..clock import Clock
from ..domain.search import sebep_cumlesi
from ..domain.validation import GirdiHatasi, ad_dogrula, ilan_no_dogrula, telefon_dogrula
from ..models import Danisman, Gorusme, Ilan
from ..services import Bulunamadi, ilan_service, randevu_service
from . import templates_tr as T
from .handoff import devir_hedefi, devir_ozeti_olustur
from .states import gorusme_gecisi

TELEFON_DENEME_SINIRI = 3  # Y-10

ARACLAR = [
    {"type": "function", "function": {
        "name": "ilan_getir", "description": "Müşteri bir ilan numarası söylediğinde ilanı getirir.",
        "parameters": {"type": "object", "properties": {"ilan_no": {"type": "integer"}}, "required": ["ilan_no"]}}},
    {"type": "function", "function": {
        "name": "ilan_ara",
        "description": "Müşteri ilanı tarif ettiğinde veya ne aradığını anlattığında aktif ilanları arar. "
                       "Yalnızca müşterinin söylediği şartları ver.",
        "parameters": {"type": "object", "properties": {
            "tur": {"type": "string", "enum": ["daire", "arsa"]},
            "islem": {"type": "string", "enum": ["kiralık", "satılık"]},
            "semt": {"type": "string"}, "oda": {"type": "string", "description": "örn. 3+1"},
            "max_fiyat": {"type": "integer", "description": "TL"}}}}},
    {"type": "function", "function": {
        "name": "ilan_onayla", "description": "Müşteri okunan ilanlardan birini seçtiğinde veya onayladığında.",
        "parameters": {"type": "object", "properties": {"ilan_no": {"type": "integer"}}, "required": ["ilan_no"]}}},
    {"type": "function", "function": {
        "name": "ilan_bilgisi",
        "description": "İlan hakkındaki soruyu veritabanından cevaplar. alanlar: fiyat, metrekare, oda, kat, "
                       "bina_yasi, aidat, ada, parsel, imar, esya, otopark, semt, adres. Listede olmayan bir şey "
                       "sorulursa sorulan şeyin adını yaz (örn. banyo).",
        "parameters": {"type": "object", "properties": {
            "ilan_no": {"type": "integer"}, "alanlar": {"type": "array", "items": {"type": "string"}}},
            "required": ["alanlar"]}}},
    {"type": "function", "function": {
        "name": "bos_saatleri_bul",
        "description": "Onaylanan ilan için danışmanın boş randevu saatlerini bulur. Müşteri gün veya saat "
                       "söylediyse ver.",
        "parameters": {"type": "object", "properties": {
            "gun": {"type": "string", "description": "YYYY-AA-GG"},
            "saat": {"type": "string", "description": "SS:DD"}}}}},
    {"type": "function", "function": {
        "name": "randevu_bilgileri",
        "description": "Müşteri saat seçip adını ve telefonunu söylediğinde. Sesli onay için tekrar edilir.",
        "parameters": {"type": "object", "properties": {
            "baslangic": {"type": "string", "description": "YYYY-AA-GGTSS:DD"}, "ad": {"type": "string"},
            "telefon": {"type": "string", "description": "yalnızca rakamlar"}},
            "required": ["baslangic", "ad", "telefon"]}}},
    {"type": "function", "function": {
        "name": "randevularimi_bul", "description": "İptal veya taşıma için müşterinin telefon numarasını alır.",
        "parameters": {"type": "object", "properties": {"telefon": {"type": "string"}}, "required": ["telefon"]}}},
    {"type": "function", "function": {
        "name": "randevu_iptal", "description": "Telefonu doğrulanmış müşterinin randevusunu iptal etmek için. "
                                                "Müşteri 'ikincisi' gibi sıra söylerse sira ver.",
        "parameters": {"type": "object", "properties": {"sira": {"type": "integer", "description": "okunan listedeki "
                                                                                             "sıra, 1'den başlar"}}}}},
    {"type": "function", "function": {
        "name": "randevu_tasi", "description": "Telefonu doğrulanmış müşterinin randevusunu yeni saate taşımak için.",
        "parameters": {"type": "object", "properties": {
            "sira": {"type": "integer", "description": "okunan listedeki sıra, 1'den başlar"},
            "yeni_baslangic": {"type": "string", "description": "YYYY-AA-GGTSS:DD"}},
            "required": ["yeni_baslangic"]}}},
    {"type": "function", "function": {
        "name": "devret",
        "description": "Pazarlık, indirim, sözleşme, kredi, şikayet veya müşteri bir insanla görüşmek isterse.",
        "parameters": {"type": "object", "properties": {"neden": {"type": "string"}}, "required": ["neden"]}}},
]


@dataclass
class AracSonucu:
    veri: dict = field(default_factory=dict)
    son_cevap: str | None = None
    kartlar: list[dict] = field(default_factory=list)


@dataclass
class Baglam:
    session: Session
    clock: Clock
    gorusme: Gorusme
    durum: dict

    @property
    def simdi(self) -> datetime:
        return self.clock.now()


FOTOLAR = Path(__file__).resolve().parents[1] / "web" / "static" / "ilanlar"
TEMEL_ALANLAR = {"oda", "metrekare", "kat", "bina_yasi", "imar"}  # diğerleri konuşulunca ekrana gelir


def kart(ilan: Ilan) -> dict:
    """Ekrandaki ilan sahnesi. Değerler veritabanından gelir; verisi olmayan alan gönderilmez."""
    foto = FOTOLAR / f"{ilan.ilan_no}.jpg"
    alanlar = [("oda", ilan.oda, "oda"), ("metrekare", f"{ilan.metrekare} m²", "alan"),
               ("kat", None if ilan.kat is None else f"{ilan.kat}. kat", "konum"),
               ("bina_yasi", None if ilan.bina_yasi is None else f"{ilan.bina_yasi} yaşında", "bina"),
               ("imar", ilan.imar, "imar"), ("esya", ilan.esya, "eşya"),
               ("aidat", T.tl(ilan.aidat) if ilan.aidat else None, "aidat"),
               ("otopark", None if ilan.otopark is None else "var" if ilan.otopark else "yok", "otopark")]
    return {"ilan_no": ilan.ilan_no, "tur": ilan.tur, "islem": ilan.islem, "semt": ilan.semt,
            "fiyat": T.tl(ilan.fiyat), "foto": f"/static/ilanlar/{foto.name}" if foto.exists() else None,
            "ozellikler": [{"alan": a, "deger": d, "etiket": e, "temel": a in TEMEL_ALANLAR}
                           for a, d, e in alanlar if d]}


def ilan_dict(ilan: Ilan) -> dict:
    return {a: getattr(ilan, a) for a in ilan_service.BILGI_ALANLARI | {"ilan_no"}}


def _konusuldu(b: Baglam, *nolar: int) -> None:
    liste = [int(x) for x in b.gorusme.konusulan_ilanlar.split(",") if x]
    for no in nolar:
        if no in liste:
            liste.remove(no)
        liste.append(no)
    b.gorusme.konusulan_ilanlar = ",".join(str(x) for x in liste)


def _tarih(s: Any) -> date | None:
    try:
        return date.fromisoformat(str(s))
    except ValueError:
        return None


def _saat(s: Any) -> time | None:
    try:
        return time.fromisoformat(str(s))
    except ValueError:
        return None


def _zaman(s: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(str(s)).replace(second=0, microsecond=0, tzinfo=None)
    except ValueError:
        return None


# ------------------------------------------------------------------ ilan araçları (FR-03…FR-06)

def ilan_getir(b: Baglam, ilan_no: Any) -> AracSonucu:
    try:
        no = ilan_no_dogrula(ilan_no)
        ilan = ilan_service.ilan_getir(b.session, no)
    except (GirdiHatasi, Bulunamadi):
        return AracSonucu({"bulundu": False}, f"{ilan_no} numaralı bir ilan bulamadım. Numarayı tekrar söyler "
                                              "misiniz ya da ilanı tarif edebilir misiniz?")
    _konusuldu(b, no)
    if ilan.durum != "aktif":
        b.durum["aday_ilanlar"] = []
        return AracSonucu({"bulundu": True, "durum": ilan.durum, "tur": ilan.tur, "islem": ilan.islem,
                           "semt": ilan.semt, "oda": ilan.oda},
                          "Bu ilan artık müsait değil, bu yüzden randevu veremiyorum. İsterseniz benzer şartlardaki "
                          "ilanları önerebilirim.")
    b.durum["aday_ilanlar"] = [no]
    return AracSonucu(ilan_dict(ilan), f"{T.ilan_ozeti(ilan)}. Bahsettiğiniz ilan bu mu?", [kart(ilan)])


def ilan_ara(b: Baglam, **sartlar: Any) -> AracSonucu:
    sonuc = ilan_service.ara(b.session, sartlar)
    if sonuc.bos:
        return AracSonucu({"sonuc": [], "engelleyen": sonuc.engelleyenler}, sebep_cumlesi(sonuc))
    nolar = [i.ilan_no for i in sonuc.ilanlar]
    b.durum["aday_ilanlar"] = nolar
    _konusuldu(b, *nolar)
    if len(sonuc.ilanlar) == 1:
        return AracSonucu({"sonuc": [ilan_dict(sonuc.ilanlar[0])]},
                          f"{T.ilan_ozeti(sonuc.ilanlar[0])}. Bahsettiğiniz ilan bu mu?", [kart(sonuc.ilanlar[0])])
    liste = "; ".join(f"{i.ilan_no} numara, {i.semt}, {i.oda or 'arsa'}, {T.tl(i.fiyat)}" for i in sonuc.ilanlar)
    return AracSonucu({"sonuc": [ilan_dict(i) for i in sonuc.ilanlar]},
                      f"Uyan ilanlar: {liste}. Hangisiyle ilgileniyorsunuz?", [kart(i) for i in sonuc.ilanlar])


def ilan_onayla(b: Baglam, ilan_no: Any) -> AracSonucu:
    try:
        no = ilan_no_dogrula(ilan_no)
        ilan = ilan_service.ilan_getir(b.session, no)
    except (GirdiHatasi, Bulunamadi):
        return ilan_getir(b, ilan_no)
    if ilan.durum != "aktif":
        return ilan_getir(b, no)
    b.durum.update(onayli_ilan=no, aday_ilanlar=[])
    _konusuldu(b, no)
    return AracSonucu(ilan_dict(ilan), f"Tamam, {no} numaralı ilan. Görmek için randevu almak ister misiniz, yoksa "
                                       "ilanla ilgili sormak istediğiniz bir şey var mı?", [kart(ilan)])


def ilan_bilgisi(b: Baglam, alanlar: list | None = None, ilan_no: Any = None) -> AracSonucu:
    hedef = ilan_no or b.durum.get("onayli_ilan") or next(iter(b.durum.get("aday_ilanlar") or []), None)
    if hedef is None:
        return AracSonucu({}, "Hangi ilanı sorduğunuzu söyler misiniz?")
    try:
        ilan = ilan_service.ilan_getir(b.session, ilan_no_dogrula(hedef))
    except (GirdiHatasi, Bulunamadi):
        return ilan_getir(b, hedef)
    _konusuldu(b, ilan.ilan_no)
    degerler = ilan_service.bilgi(ilan, [str(a) for a in alanlar or []])
    var = [T.alan_metni(a, v) for a, v in degerler.items() if v not in (None, "")]
    eksik = any(v in (None, "") for v in degerler.values()) or not degerler
    cevap = f"{ilan.ilan_no} numaralı ilan {', '.join(var)}." if var else ""
    if eksik:
        cevap = f"{cevap} {T.ILANDA_YOK}".strip()
    return AracSonucu(degerler, cevap, [kart(ilan)] if ilan.durum == "aktif" else [])


# ------------------------------------------------------------------ randevu araçları (FR-07, FR-08, FR-14)

def _onayli_ilan(b: Baglam) -> Ilan | None:
    no = b.durum.get("onayli_ilan")
    return b.session.get(Ilan, no) if no else None


def _kvkk(b: Baglam) -> str:
    """SRS 2.4: randevu bilgileri alınmadan önce KVKK bilgilendirmesi bir kez söylenir ve zamanı kaydedilir."""
    if b.gorusme.kvkk_zamani is None:
        b.gorusme.kvkk_zamani = b.simdi
        return " " + T.KVKK
    return ""


def _neden_uygun_degil(b: Baglam, ilan: Ilan, istenen: datetime) -> str:
    return randevu_service.uygun_olmama_nedeni(b.session, b.clock, ilan, istenen) or "Bu saat dolu."


def bos_saatleri_bul(b: Baglam, gun: Any = None, saat: Any = None) -> AracSonucu:
    ilan = _onayli_ilan(b)
    if ilan is None:
        return AracSonucu({}, "Önce hangi ilanla ilgilendiğinizi netleştirelim; ilan numarasını söyler misiniz?")
    if ilan.durum != "aktif":
        return ilan_getir(b, ilan.ilan_no)
    g, s = _tarih(gun), _saat(saat)
    saatler = randevu_service.bos_saatler(b.session, b.clock, ilan, g, s)
    veri = {"saatler": [t.isoformat(timespec="minutes") for t in saatler]}
    if g and s and saatler == [datetime.combine(g, s)]:
        b.durum["secilen_saat"] = saatler[0].isoformat()
        return AracSonucu(veri, f"{T.zaman_metni(saatler[0], b.simdi)} uygun.{_kvkk(b)} Adınızı ve telefonunuzu "
                                "söyler misiniz?")
    on_ek = ""
    if g and s:
        istenen = datetime.combine(g, s)
        on_ek = f"{T.zaman_metni(istenen, b.simdi)} uygun değil: {_neden_uygun_degil(b, ilan, istenen)} "
    if not saatler and g:
        sonraki = randevu_service.en_yakin_musait_gun(b.session, b.clock, ilan, g)
        if sonraki:
            saatler = randevu_service.bos_saatler(b.session, b.clock, ilan, sonraki)
            on_ek += "O gün boş saat yok. "
    if not saatler:
        b.durum["devir_onerildi"] = True
        return AracSonucu(veri, "Önümüzdeki 14 gün içinde bu ilan için boş randevu saati bulamadım. İsterseniz sizi "
                                "danışmanımıza aktarabilirim.")
    veri["saatler"] = [t.isoformat(timespec="minutes") for t in saatler]
    return AracSonucu(veri, f"{on_ek}Uygun saatler: {T.saat_listesi(saatler, b.simdi)}; hangisi size uygun?"
                            f"{_kvkk(b)}")


def randevu_bilgileri(b: Baglam, baslangic: Any, ad: Any, telefon: Any) -> AracSonucu:
    ilan = _onayli_ilan(b)
    if ilan is None:
        return AracSonucu({}, "Önce hangi ilanla ilgilendiğinizi netleştirelim; ilan numarasını söyler misiniz?")
    zaman = _zaman(baslangic)
    if zaman is None:
        return AracSonucu({}, "Randevu saatini anlayamadım; hangi gün ve saat istersiniz?")
    try:
        ad_s, tel = ad_dogrula(str(ad)), telefon_dogrula(str(telefon))
    except GirdiHatasi as e:
        return AracSonucu({"hata": e.alan}, f"{e.mesaj} Yeniden söyler misiniz?")
    if randevu_service.bos_saatler(b.session, b.clock, ilan, zaman.date(), zaman.time()) != [zaman]:
        return bos_saatleri_bul(b, zaman.date().isoformat(), zaman.strftime("%H:%M"))
    b.durum.update(asama="onay_bekleniyor", bekleyen={
        "islem": "randevu", "ilan_no": ilan.ilan_no, "baslangic": zaman.isoformat(), "ad": ad_s, "telefon": tel})
    return AracSonucu({"onay_bekleniyor": True}, T.onay_metni(ad_s, tel, ilan.ilan_no, zaman, b.simdi))


# ------------------------------------------------------------------ iptal ve taşıma (FR-09, FR-10, Y-10)

def telefon_denemesi_engelli_mi(denenen: list[str], telefon: str) -> bool:
    """Y-10: bir görüşmede 3 farklı numarayla randevu bulunamadıysa yeni numara denenemez."""
    return telefon not in denenen and len(denenen) >= TELEFON_DENEME_SINIRI


def randevularimi_bul(b: Baglam, telefon: Any) -> AracSonucu:
    try:
        tel = telefon_dogrula(str(telefon))
    except GirdiHatasi as e:
        return AracSonucu({"hata": "telefon"}, f"{e.mesaj} Yeniden söyler misiniz?")
    if telefon_denemesi_engelli_mi(b.durum.get("denenen_telefonlar", []), tel):
        b.durum["devir_onerildi"] = True
        return AracSonucu({"kod": "DENEME_SINIRI"}, "Güvenliğiniz için bu görüşmede randevu sorgulamayı durdurdum. "
                                                    "İsterseniz sizi bir danışmanımıza aktarabilirim.")
    if tel == b.durum.get("dogrulanmis_telefon") and b.durum.get("randevular"):
        # BUG-08: numara bu görüşmede zaten teyit edildi; yeniden sorulmaz, model aynı turda iptal/taşımaya geçer
        liste = [{"sira": i, "ilan_no": r.ilan_no, "baslangic": r.baslangic.isoformat(timespec="minutes")}
                 for i, r in enumerate((randevu_service.getir(b.session, rid) for rid in b.durum["randevular"]), 1)]
        return AracSonucu({"telefon_dogrulandi": True, "randevular": liste})
    b.durum.update(asama="onay_bekleniyor", bekleyen={"islem": "telefon", "telefon": tel})
    return AracSonucu({"onay_bekleniyor": True}, f"Telefon numaranız {T.telefon_okunusu(tel)}, doğru mu?")


def randevulari_listele(b: Baglam, tel: str) -> str:
    randevular = randevu_service.musteri_randevulari(b.session, b.clock, tel)
    if not randevular:
        denenen = b.durum.setdefault("denenen_telefonlar", [])
        if tel not in denenen:
            denenen.append(tel)
        return "Bu numaraya kayıtlı aktif bir randevu bulamadım."
    b.durum.update(dogrulanmis_telefon=tel, randevular=[r.id for r in randevular])
    if len(randevular) == 1:
        r = randevular[0]
        b.durum["onayli_ilan"] = r.ilan_no
        return (f"Bu numaraya kayıtlı randevunuz: {r.ilan_no} numaralı ilan, {T.zaman_metni(r.baslangic, b.simdi)}. "
                "İptal etmek mi, başka bir saate taşımak mı istersiniz?")
    liste = "; ".join(f"{i}) {r.ilan_no} numaralı ilan, {T.zaman_metni(r.baslangic, b.simdi)}"
                      for i, r in enumerate(randevular, 1))
    return f"Bu numaraya kayıtlı {len(randevular)} randevu var: {liste}. Hangisiyle ilgili işlem yapmak istersiniz?"


def _secili_randevu(b: Baglam, sira: Any) -> tuple[int | None, str | None]:
    """Okunan listedeki sıraya göre randevu seçer (1'den başlar). Gerçek randevu ID'si LLM'e hiç verilmez;
    böylece sıra numarası ile ID karışamaz. Tek randevu varsa sıra gerekmez."""
    if not b.durum.get("dogrulanmis_telefon"):
        return None, "Önce randevunuzun kayıtlı olduğu telefon numarasını söyler misiniz?"
    ids = b.durum.get("randevular", [])
    try:
        s = int(sira) if sira is not None else None
    except (TypeError, ValueError):
        s = None
    if s is not None and 1 <= s <= len(ids):
        return ids[s - 1], None
    if len(ids) == 1:
        return ids[0], None
    return None, "Hangi randevuyla ilgili işlem yapmak istediğinizi söyler misiniz? Sırasını söylemeniz yeterli."


def randevu_iptal(b: Baglam, sira: Any = None) -> AracSonucu:
    rid, soru = _secili_randevu(b, sira)
    if rid is None:
        return AracSonucu({}, soru)
    r = randevu_service.getir(b.session, rid)
    b.durum.update(asama="onay_bekleniyor", bekleyen={"islem": "iptal", "randevu_id": rid})
    return AracSonucu({"onay_bekleniyor": True}, f"{r.ilan_no} numaralı ilan için "
                                                  f"{T.zaman_metni(r.baslangic, b.simdi)} randevunuzu iptal "
                                                  "ediyorum, onaylıyor musunuz?")


def randevu_tasi(b: Baglam, yeni_baslangic: Any, sira: Any = None) -> AracSonucu:
    rid, soru = _secili_randevu(b, sira)
    if rid is None:
        return AracSonucu({}, soru)
    yeni = _zaman(yeni_baslangic)
    if yeni is None:
        return AracSonucu({}, "Yeni saati anlayamadım; hangi gün ve saate taşımak istersiniz?")
    r = randevu_service.getir(b.session, rid)
    b.durum.update(asama="onay_bekleniyor", bekleyen={"islem": "tasi", "randevu_id": rid,
                                                       "yeni_baslangic": yeni.isoformat()})
    return AracSonucu({"onay_bekleniyor": True}, f"{T.zaman_metni(r.baslangic, b.simdi)} randevunuzu "
                                                  f"{T.zaman_metni(yeni, b.simdi)} saatine taşıyorum, onaylıyor "
                                                  "musunuz?")


# ------------------------------------------------------------------ devir (FR-11)

def devret(b: Baglam, neden: Any = "insanla görüşme isteği") -> AracSonucu:
    g = b.gorusme
    ilanlar = [int(x) for x in g.konusulan_ilanlar.split(",") if x]
    ilan_danismani = dict(b.session.execute(select(Ilan.ilan_no, Ilan.danisman_id)
                                            .where(Ilan.ilan_no.in_(ilanlar))).all())
    varsayilan = b.session.scalar(select(Danisman.id).where(Danisman.varsayilan.is_(True)))
    g.devir_danisman_id = devir_hedefi(ilanlar, ilan_danismani, varsayilan)
    g.devir_nedeni = str(neden)[:80]
    g.devir_ozeti = json.dumps(devir_ozeti_olustur(ad=g.musteri_ad, telefon=g.musteri_telefon, ilanlar=ilanlar,
                                                   neden=g.devir_nedeni), ensure_ascii=False)
    g.durum = gorusme_gecisi(g.durum, "devir")
    cevap = "Bu konuyu bir danışmanımıza ilettim; danışmanınız size dönecek."
    if not g.musteri_telefon:
        cevap += " Size dönebilmesi için telefon numaranızı söyler misiniz?"
    return AracSonucu({"devredildi": True}, cevap)


ISLEYICILER = {f.__name__: f for f in [ilan_getir, ilan_ara, ilan_onayla, ilan_bilgisi, bos_saatleri_bul,
                                        randevu_bilgileri, randevularimi_bul, randevu_iptal, randevu_tasi, devret]}
