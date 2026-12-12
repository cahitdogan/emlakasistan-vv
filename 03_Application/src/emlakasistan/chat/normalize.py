"""Türkçe sözlü sayıları rakama çevirir (Technical_Decisions 4.2, R-19, EG-1).

Örnekler:
  "sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, sıfır bir" -> "05550000001"
  "on sekiz bin" -> "18000", "üç milyon iki yüz bin" -> "3200000", "20 bin" -> "20000"
  "üç artı bir" -> "3+1", "ikide" -> "14:00", "iki buçukta" -> "14:30", "sabah dokuzda" -> "09:00"
"""
import re

SAYI = {"sıfır": 0, "bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9,
        "on": 10, "yirmi": 20, "otuz": 30, "kırk": 40, "elli": 50, "altmış": 60, "yetmiş": 70, "seksen": 80,
        "doksan": 90, "yüz": 100, "bin": 1000, "milyon": 1_000_000}
# Saat bildiren -de/-da/-te/-ta ekleri ("ikide", "dörtte", "onda", "buçukta")
EKLER = ("de", "da", "te", "ta")
# Saat bildirmeyen hâl ekleri ("bine", "yüzü", "ikiye"); sayıya çevrilirken atılır
DIGER_EKLER = ("ye", "ya", "yi", "yı", "yu", "yü", "e", "a", "i", "ı", "u", "ü")
# Ek almış hâli başka anlama gelen kelimeler sayı sayılmaz ("yüzde" = yüzdelik, "ona"/"onu" = zamir,
# "bina" = yapı; BUG-03)
SAYI_DEGIL = {"ona", "onu", "biri", "bire", "bina", "yüzde", "yüzdesi"}
# Tek başına geçtiğinde çoğunlukla sayı olmayan eş sesli kelimeler: "evin altı", "dairenin yüzü".
# Başka bir sayıyla birlikte ("altı yüz bin") veya saat ekiyle ("altıda") geçerlerse sayı sayılır.
ES_SESLI = {"altı", "yüz"}
SABAH = {"sabah", "sabahleyin"}
AKSAM = {"akşam", "öğleden", "öğlen"}
# Rakamla yazılmış sayı tek token: binlik ayırıcı (3.200.000), ondalık (0,30) ve saat (14:30) bölünmez (BUG-01)
KELIME_RE = re.compile(r"\d+(?:[.,:]\d+)*|[^\W\d_]+|[+,.:;!?'’]|\S", re.UNICODE)


def tr_kucuk(s: str) -> str:
    return s.replace("İ", "i").replace("I", "ı").lower()


def _kok(kelime: str) -> tuple[str | None, bool]:
    """(sayı kökü, saat eki var mı). 'ikide' -> ('iki', True); 'bine' -> ('bin', False)."""
    k = tr_kucuk(kelime)
    if k in SAYI or k == "buçuk":
        return k, False
    if k in SAYI_DEGIL:
        return None, False
    for ekler, saat in ((EKLER, True), (DIGER_EKLER, False)):
        for ek in ekler:
            kok = k[: -len(ek)]
            if k.endswith(ek) and (kok in SAYI or kok == "buçuk"):
                return kok, saat
    return None, False


class _Parca:
    """Bir sözlü sayı dizisini birleşik sayılara böler: 'yüz on bir, on bir' -> [111, 11]."""

    def __init__(self):
        self.parcalar: list[int] = []
        self.toplam = 0
        self.mevcut = 0
        self.son: int | None = None

    def _bosalt(self):
        if self.son is not None:
            self.parcalar.append(self.toplam + self.mevcut)
        self.toplam, self.mevcut, self.son = 0, 0, None

    def ekle(self, v: int):
        if v == 0:
            self._bosalt()
            self.parcalar.append(0)
            return
        if self.son is not None:
            # Yeni bir sayı başlar mı? Telefon gruplarında sayılar art arda söylenir ("on bir, on bir").
            # "bir bir": art arda iki birler basamağı birleşemez.
            iki_birler = v < 10 and self.son < 10
            # "on bir, on bir" ya da "beş on": onlar basamağı, önünde onlar/birler varken yeni sayıdır.
            onlar_cakisir = 10 <= v < 100 and self.son < 100
            # "otuz iki, yüz on bir": "yüz" yalnızca tek basamaklı çarpanı büyütür ("beş yüz"), aksi hâlde yenidir.
            yuz_sonrasi = v == 100 and not self.mevcut < 10
            if iki_birler or onlar_cakisir or yuz_sonrasi:
                self._bosalt()
        if v < 100:
            self.mevcut += v
        elif v == 100:
            self.mevcut = (self.mevcut or 1) * 100
        else:
            self.toplam += (self.mevcut or 1) * v
            self.mevcut = 0
        self.son = v

    def bitir(self) -> list[int]:
        self._bosalt()
        return self.parcalar


def _saat(deger: int, dakika: int, onceki: list[str]) -> str:
    sabah = any(w in SABAH for w in onceki[-2:])
    aksam = any(w in AKSAM for w in onceki[-3:])
    saat = deger
    if not sabah and (aksam or 1 <= saat <= 7) and saat < 12:
        saat += 12
    return f"{saat:02d}:{dakika:02d}"


def _saat_metni(parcalar: list[int], bucuk: bool, onceki: list[str]) -> str | None:
    """'ikide' -> 14:00, 'iki buçukta' -> 14:30, 'on beş otuzda' -> 15:30; saat değilse None."""
    if bucuk:
        return _saat(parcalar[0], 30, onceki)
    saat_dakika = len(parcalar) == 2 and parcalar[1] in (0, 15, 30, 45)
    if (saat_dakika or len(parcalar) == 1) and parcalar[0] <= 23:
        return _saat(parcalar[0], parcalar[1] if saat_dakika else 0, onceki)
    return None


def _sayi_metni(parcalar: list[int]) -> str:
    """Telefon (05 ile başlayan 11 hane), oda sayısı (3+1) veya düz sayı(lar)."""
    rakamlar = "".join(str(x) for x in parcalar)
    if len(parcalar) >= 2 and len(rakamlar) == 11 and rakamlar.startswith("05"):
        return rakamlar
    if len(parcalar) == 2 and 1 <= parcalar[0] <= 6 and parcalar[1] in (1, 2):
        return f"{parcalar[0]}+{parcalar[1]}"
    return " ".join(str(x) for x in parcalar)


def _dizi_cevir(tokenler: list[tuple[str, int | None, bool, str]], onceki: list[str]) -> str:
    """Ardışık sayı tokenlerini tek bir metne çevirir."""
    saat_eki = any(t[2] for t in tokenler) or bool(onceki and onceki[-1] == "saat")
    if len(tokenler) == 1 and not saat_eki and tokenler[0][0] in ES_SESLI | {"bir"}:
        return tokenler[0][3]  # "bir ev" (tanımlık), "evin altı", "dairenin yüzü": kelime olduğu gibi kalır
    p = _Parca()
    for t in tokenler:
        if t[1] is not None:
            p.ekle(t[1])
    parcalar = p.bitir()
    if saat_eki and parcalar:
        bucuk = any(t[0] == "buçuk" for t in tokenler)
        if (saat := _saat_metni(parcalar, bucuk, onceki)) is not None:
            return saat
    return _sayi_metni(parcalar)


def normallestir(metin: str) -> str:
    # Rakamla söylenip "bin"/"milyon" ile biten tutarlar: "20 bin" -> 20000, "1,5 milyon" -> 1500000
    metin = re.sub(r"(?<![\d.,])(\d+(?:,\d+)?)\s+(bin|milyon)\b",
                   lambda m: str(round(float(m.group(1).replace(",", ".")) * SAYI[m.group(2)])), metin)
    tokenler = KELIME_RE.findall(metin)
    cikti: list[str] = []
    onceki: list[str] = []
    i = 0
    while i < len(tokenler):
        kok, ek = _kok(tokenler[i])
        if kok is None:
            cikti.append(tokenler[i])
            if tokenler[i].strip(",.;:!?'’"):
                onceki.append(tr_kucuk(tokenler[i]))
            i += 1
            continue
        dizi = []
        while i < len(tokenler):
            kok, ek = _kok(tokenler[i])
            if kok is not None:
                dizi.append((kok, None if kok == "buçuk" else SAYI[kok], ek, tokenler[i]))
                i += 1
                if ek:
                    break
            elif tokenler[i] == "," and i + 1 < len(tokenler) and _kok(tokenler[i + 1])[0]:
                i += 1  # virgülle ayrılan telefon grupları aynı dizide kalır
            else:
                break
        cikti.append(_dizi_cevir(dizi, onceki))
        onceki.append(cikti[-1])
    metin = _birlestir(cikti)
    return _rakamli_kaliplar(metin)


def _birlestir(parcalar: list[str]) -> str:
    out = ""
    for p in parcalar:
        if out and p not in ",.;:!?'’" and not out.endswith(("'", "’")):
            out += " "
        out += p
    return out


def _rakamli_kaliplar(metin: str) -> str:
    # "artı" ve "+" ile oda sayısı: "3 artı 1", "3 + 1" -> "3+1"
    metin = re.sub(r"\b(\d)\s*(?:artı|\+)\s*(\d|bir|iki)\b",
                   lambda m: f"{m.group(1)}+{ {'bir': '1', 'iki': '2'}.get(m.group(2), m.group(2))}", metin)
    # Rakamla söylenmiş telefon: "0555 000 00 02" -> "05550000002"
    telefon = r"\b0\s*5\d{2}[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}\b"
    metin = re.sub(telefon, lambda m: re.sub(r"\D", "", m.group(0)), metin)
    return metin
