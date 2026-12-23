"""Kritik cümleler sunucuda veritabanı değerleriyle şablondan kurulur; LLM'e yazdırılmaz (NFR-06, FR-08, FR-14)."""
from datetime import date, datetime

GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım",
         "Aralık"]
RAKAM_OKUNUS = ["sıfır", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]

KVKK = ("Randevu için adınızı ve telefonunuzu alacağım; bu bilgiler yalnızca randevunuz için kullanılır, "
        "aydınlatma metni ekranda.")
ANLASILAMADI = "Sizi anlayamadım, tekrar söyler misiniz?"
DEVIR_ONERISI = ("Sizi anlamakta zorlanıyorum. İsterseniz görüşmeyi bir danışmanımıza aktarabilirim; "
                 "danışmanınız size döner.")
TEKNIK_SORUN = "Özür dilerim, şu anda teknik bir sorun yaşıyorum. Lütfen biraz sonra tekrar deneyin."
# Cevap hazırlanırken çalınan kısa sesler; transkripte yazılmaz. Son sıradaki, bekleme uzarsa söylenir.
# Yeni söz eklemeden önce Ava ve Supertonic ile dinleyin: Ava "Hımm" ve "Hâlâ" sözlerini bozuk okuyor.
DUSUNME_SESLERI = ("Hemen bakıyorum.", "Hemen kontrol ediyorum.", "Tabii, bakıyorum.", "Bir dakika lütfen.",
                   "Kontrol etmem biraz sürdü, hemen söylüyorum.")
GENEL_HATA = "Özür dilerim, bir sorun oluştu ve işleminizi tamamlayamadım. Lütfen tekrar deneyin."
DEVIR_SONRASI = "Konunuzu danışmanımıza ilettim; danışmanınız size dönecek."
ILANDA_YOK = "Bu bilgi ilanda yok; danışmanınıza sormanızı öneririm."


def karsilama(ofis: str) -> str:
    return (f"Merhaba, ben {ofis}'nin yapay zekâ asistanıyım; görüşmemiz yazıya dökülüyor. "
            "Nasıl yardımcı olabilirim?")


def tl(tutar: int) -> str:
    return f"{tutar:,.0f}".replace(",", ".") + " TL"


def gun_metni(g: date, bugun: date) -> str:
    fark = (g - bugun).days
    if fark == 0:
        return "bugün"
    if fark == 1:
        return "yarın"
    return f"{g.day} {AYLAR[g.month - 1]} {GUNLER[g.weekday()]}"


def zaman_metni(t: datetime, simdi: datetime) -> str:
    return f"{gun_metni(t.date(), simdi.date())} {t:%H:%M}"


def saat_listesi(saatler: list[datetime], simdi: datetime) -> str:
    """Aynı gündeki saatleri gruplar: 'yarın 14:00, 14:30 ve 15:00'."""
    parcalar, onceki_gun = [], None
    for t in saatler:
        parcalar.append(f"{t:%H:%M}" if t.date() == onceki_gun else zaman_metni(t, simdi))
        onceki_gun = t.date()
    return parcalar[0] if len(parcalar) == 1 else ", ".join(parcalar[:-1]) + " ve " + parcalar[-1]


def telefon_okunusu(telefon: str) -> str:
    return " ".join(RAKAM_OKUNUS[int(c)] for c in telefon)


def ilan_ozeti(ilan) -> str:
    """AC-01.1: türü, semti ve fiyatı tek cümlede."""
    tur = f"{ilan.oda} daire" if ilan.tur == "daire" else f"{ilan.metrekare} metrekare arsa"
    return f"{ilan.ilan_no} numaralı ilan, {ilan.semt}'de {tl(ilan.fiyat)} {ilan.islem} {tur}"


def alan_metni(alan: str, deger) -> str:
    sablon = {
        "fiyat": lambda v: f"fiyatı {tl(v)}", "aidat": lambda v: f"aidatı {tl(v)}", "kat": lambda v: f"{v}. katta",
        "metrekare": lambda v: f"{v} metrekare", "oda": lambda v: f"{v}", "bina_yasi": lambda v: f"bina {v} yaşında",
        "esya": lambda v: f"{v}", "otopark": lambda v: "otoparkı var" if v else "otoparkı yok",
        "ada": lambda v: f"ada numarası {v}", "parsel": lambda v: f"parsel numarası {v}",
        "imar": lambda v: f"imar durumu: {v}", "semt": lambda v: f"{v} semtinde", "adres": lambda v: f"adresi {v}",
        "bulusma_noktasi": lambda v: f"buluşma noktası {v}", "tur": lambda v: f"{v}", "islem": lambda v: f"{v}",
        "durum": lambda v: f"durumu {v}",
    }
    return sablon[alan](deger)


def onay_metni(ad: str, telefon: str, ilan_no: int, baslangic: datetime, simdi: datetime) -> str:
    """FR-14: kayıttan önce sesli tekrar; telefon rakam rakam."""
    return (f"Kontrol ediyorum: adınız {ad}, telefonunuz {telefon_okunusu(telefon)}. {ilan_no} numaralı ilan için "
            f"{zaman_metni(baslangic, simdi)}. Doğru mu?")


def randevu_ozeti(randevu, simdi: datetime) -> str:
    """FR-08: ilan numarası, buluşma noktası, tarih, saat ve danışmanın adı."""
    return (f"Randevunuz oluşturuldu: {randevu.ilan_no} numaralı ilan, {zaman_metni(randevu.baslangic, simdi)}. "
            f"Buluşma noktası: {randevu.ilan.bulusma}. Danışmanınız {randevu.danisman.ad}.")
