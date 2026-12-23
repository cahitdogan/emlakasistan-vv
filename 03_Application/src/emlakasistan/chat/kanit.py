"""Asistanın söylediği ilan bilgisinin cevabın neresinde geçtiği. Ekran, o bilgi okunurken aynı değeri işaretler.

Yalnızca karttaki (veritabanından gelen) değerler aranır; cevapta geçip kartta olmayan bir değer işaretlenmez."""
import re

from ..adapters.tts import okunus


def _sozler(alan: str, deger: str) -> list[str]:
    """Aynı bilginin cevaptaki yazılışları; en uzunu önce denenir."""
    if alan == "metrekare":
        return [deger.replace("m²", "metrekare"), deger]
    if alan == "otopark":
        return [f"otoparkı {deger}", f"otopark {deger}"]
    return [deger]


def _bul(cevap: str, soz: str, bas: int, son: int) -> int | None:
    m = re.compile(rf"(?<![\w.,]){re.escape(soz)}(?!\d|[.,]\d)").search(cevap, bas, son)
    return m.start() if m else None


def kanitlar(cevap: str, kartlar: list[dict]) -> list[dict]:
    """[{ilan, alan, bas, son, oran}]: `oran` söz sırası (0-1); okunuş uzunluğuna göre hesaplanır, çünkü
    "3.200.000 TL" yazıda kısa, okunurken uzundur."""
    toplam = max(1, len(okunus(cevap)))
    yerler = {k["ilan_no"]: _bul(cevap, str(k["ilan_no"]), 0, len(cevap)) for k in kartlar}
    baslar = sorted(y for y in yerler.values() if y is not None)
    liste = []
    for k in {k["ilan_no"]: k for k in kartlar}.values():
        yer = yerler[k["ilan_no"]]
        if len(yerler) > 1:  # birden çok ilan okunuyorsa her değer kendi ilanının bölümünde aranır
            if yer is None:
                continue
            bas, son = yer, next((b for b in baslar if b > yer), len(cevap))
        else:
            bas, son = 0, len(cevap)
        alanlar = [("fiyat", k["fiyat"]), ("semt", k["semt"]), *((o["alan"], o["deger"]) for o in k["ozellikler"])]
        if yer is not None:
            alanlar.append(("ilan_no", str(k["ilan_no"])))
        for alan, deger in alanlar:
            for soz in _sozler(alan, deger):
                if (i := _bul(cevap, soz, bas, son)) is not None:
                    liste.append({"ilan": k["ilan_no"], "alan": alan, "bas": i, "son": i + len(soz),
                                  "oran": round(len(okunus(cevap[:i])) / toplam, 3)})
                    break
    return sorted(liste, key=lambda x: x["bas"])
