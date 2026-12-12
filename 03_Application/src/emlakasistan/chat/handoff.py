"""İnsan danışmana devir (FR-11, UC-04, DT-4)."""
import re

from .normalize import tr_kucuk

DEVIR_KONULARI = {
    "pazarlık": r"\bpazarl[ıi]k|\bindirim|\bfiyat\w*\s+d[üu][şs]|\bson fiyat",
    "sözleşme": r"\bs[öo]zle[şs]me|\btapu|\bkapora",
    "kredi": r"\bkredi",
    "şikayet": r"\b[şs]ikayet|memnun de[ğg]il",
    "insanla görüşme isteği": (r"\binsan|ger[çc]ek (bir )?ki[şs]i|\byetkili|\btemsilci"
                               r"|dan[ıi][şs]man(la|a) (g[öo]r[üu][şs]|ba[ğg]la|aktar)"),
}


def devir_nedeni(metin: str) -> str | None:
    """Müşteri cümlesinde devir gerektiren bir konu varsa nedenini döndürür (deterministik ön kontrol).
    Türkçe küçük harfe çevrilir: Whisper cümle başını büyük yazar ("İndirim…")."""
    k = tr_kucuk(metin)
    for neden, desen in DEVIR_KONULARI.items():
        if re.search(desen, k):
            return neden
    return None


def devir_hedefi(konusulan_ilanlar: list[int], ilan_danismani: dict[int, int], varsayilan_id: int) -> int:
    """Konuşulan son ilanın danışmanı; hiç ilan konuşulmadıysa varsayılan danışman."""
    for no in reversed(konusulan_ilanlar):
        if no in ilan_danismani:
            return ilan_danismani[no]
    return varsayilan_id


def devir_ozeti_olustur(*, ad: str | None, telefon: str | None, ilanlar: list[int], neden: str) -> dict:
    ozet = {"musteri_ad": ad, "telefon": telefon, "ilanlar": ilanlar, "neden": neden}
    if not telefon:
        ozet["not"] = "iletişim bilgisi yok"
    return ozet
