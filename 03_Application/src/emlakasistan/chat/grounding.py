"""LLM cevabını müşteriye okunmadan önce denetler (NFR-06, NFR-09; Technical_Decisions 4.3).

dogrula_cevap: cevaptaki her sayı bu turdaki araç sonuçlarında veya bağlamda geçmelidir; yoksa cevap engellenir.
kisalt: cevabı en fazla 3 cümle ve 40 kelimeye indirir.
"""
import re

from .normalize import normallestir

ENGEL_CEVABI = "Bu bilgiyi ilanda bulamadım, danışmanınıza sormanızı öneririm."
SAYI_RE = re.compile(r"\d+(?:[.,]\d+)*")
MAX_CUMLE, MAX_KELIME = 3, 40


def sayilar(metin: str) -> set[str]:
    """Metindeki sayılar, binlik ayırıcıları atılmış ve ondalık virgülü noktaya çevrilmiş hâliyle.
    Saat (14:30), oda (3+1) ve telefon gibi kalıplar parçalarına ayrılır."""
    out = set()
    for s in SAYI_RE.findall(metin):
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):  # 18.000 -> 18000
            out.add(s.replace(".", ""))
        else:
            out.add(s.replace(",", "."))
    return {_sade(x) for x in out}


def _sade(s: str) -> str:
    try:
        f = float(s)
    except ValueError:
        return s
    return str(int(f)) if f.is_integer() else str(f)


def izinli_degerler(*kaynaklar: object) -> set[str]:
    """Araç sonuçları, ilan alanları ve müşterinin kendi söyledikleri içindeki bütün sayılar."""
    out: set[str] = set()
    for k in kaynaklar:
        if isinstance(k, dict):
            out |= izinli_degerler(*k.values())
        elif isinstance(k, list | tuple | set):
            out |= izinli_degerler(*k)
        elif isinstance(k, bool) or k is None:
            continue
        elif isinstance(k, int | float):
            out.add(_sade(str(k)))
        else:
            out |= sayilar(normallestir(str(k)))
    return out


def dogrula_cevap(cevap: str, izinli: set[str]) -> bool:
    return sayilar(normallestir(cevap)) <= izinli


def cumleler(metin: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<=[.!?])\s+", metin.strip()) if c.strip()]


def kisalt(metin: str, max_cumle: int = MAX_CUMLE, max_kelime: int = MAX_KELIME) -> str:
    secilen, kelime = [], 0
    for c in cumleler(metin)[:max_cumle]:
        n = len(c.split())
        if secilen and kelime + n > max_kelime:
            break
        secilen.append(c)
        kelime += n
    sonuc = " ".join(secilen)
    kelimeler = sonuc.split()
    if len(kelimeler) > max_kelime:
        sonuc = " ".join(kelimeler[:max_kelime]).rstrip(",;:") + "…"
    return sonuc


def kisa_mi(metin: str) -> bool:
    return len(cumleler(metin)) <= MAX_CUMLE and len(metin.split()) <= MAX_KELIME
