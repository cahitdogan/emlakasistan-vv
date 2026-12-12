"""İnsan danışmana devir (FR-11, UC-04, DT-4)."""
import re

DEVIR_KONULARI = {
    "pazarlık": r"pazarl[ıi]k|indirim|fiyat[ıi]? ?(d[üu]ş|in)|son fiyat",
    "sözleşme": r"s[öo]zle[şs]me|tapu|kapora",
    "kredi": r"kredi|banka",
    "şikayet": r"[şs]ikayet|memnun de[ğg]il",
    "insanla görüşme isteği": (r"insan|ger[çc]ek (bir )?ki[şs]i|yetkili|temsilci"
                               r"|dan[ıi][şs]man(la|a) (g[öo]r[üu][şs]|ba[ğg]la|aktar)"),
}


def devir_nedeni(metin: str) -> str | None:
    """Müşteri cümlesinde devir gerektiren bir konu varsa nedenini döndürür (deterministik ön kontrol)."""
    k = metin.lower()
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
