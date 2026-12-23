"""Türkçe sözlü sayıları rakama çevirir (Technical_Decisions 4.2, R-19, EG-1).

Örnekler:
  "sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, sıfır bir" -> "05550000001"
  "on sekiz bin" -> "18000", "üç milyon iki yüz bin" -> "3200000", "20 bin" -> "20000"
  "üç artı bir" -> "3+1", "ikide" -> "14:00", "iki buçukta" -> "14:30", "sabah dokuzda" -> "09:00"
"""
import re
from difflib import SequenceMatcher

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


# Whisper'ın sessizlikte veya gürültüde uydurduğu video kapanış cümleleri: müşteri sözü değildir
UYDURMA = re.compile(r"(?:izlediğiniz için teşekkür\w*(?: ederi[mz])?|bir sonraki videoda görüşmek üzere"
                     r"|abone olmayı unutmayın|altyazı\s*:?\s*m\.?\s*k)[\s.!]*")


def stt_temizle(metin: str) -> str:
    """Whisper çıktısındaki bilinen hataları düzeltir: uydurma kapanış cümleleri ve semt adları."""
    k = tr_kucuk(metin)
    if len(k) == len(metin):  # konumlar yalnızca uzunluk değişmediyse aynıdır
        for m in reversed(list(UYDURMA.finditer(k))):
            metin = metin[:m.start()] + metin[m.end():]
    metin = re.sub(r"\b[TtŞşCcSs]ünür", "Çünür", metin)
    return re.sub(r"\b[Mm]odern evler(?=['’]?de)", "Modernevler", metin).strip()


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


# Whisper kısa sözlerde metni doğru yazsa da düşük güven verir. Yalnızca işlem başlatmayan sözler burada yer alır;
# "evet"/"hayır" bilerek yoktur, randevu onayı tam güven ister (FR-14).
KISA_SOZ = re.compile(r"(?:selam|merhaba|merhabalar|alo|iyi günler|iyi akşamlar|günaydın|kolay gelsin|nasılsınız?"
                      r"|teşekkürler|teşekkür ederim|sağ olun)")
KISA_SOZ_GUVENI = 0.3


def stt_guveni(metin: str, guven: float, esik: float) -> float:
    """Bilinen kısa bir söz düşük güvenle tanındıysa eşiğe yükseltir; diğer her şeyde Y-13 eşiği aynen geçerlidir."""
    sade = re.sub(r"[^\w\s]", "", tr_kucuk(metin)).strip()
    return max(guven, esik) if guven >= KISA_SOZ_GUVENI and KISA_SOZ.fullmatch(sade) else guven


def yanki_mi(duyulan: str, soylenen: str) -> bool:
    """Söz kesmede duyulan, asistanın hoparlörden gelen kendi cümlesi mi? En az üç kelimenin %75'i aynı sırada
    geçmelidir. İlan numarası içeren söz elenmez: müşteri okunan ilanlardan birini seçiyor olabilir."""
    def kelimeler(s: str) -> list[str]:
        return re.findall(r"\w+", tr_kucuk(s).translate(str.maketrans("âîû", "aiu")))
    d = kelimeler(duyulan)
    if d and d == kelimeler(soylenen):  # "Hemen bakıyorum." gibi kısa sözün tamamı
        return True
    if len(d) < 3 or re.search(r"\d{4}", duyulan):
        return False
    ortak = SequenceMatcher(None, d, kelimeler(soylenen), autojunk=False).get_matching_blocks()
    return sum(b.size for b in ortak) / len(d) >= 0.75


def _rakamli_saat(metin: str) -> str:
    """Whisper'ın rakamla yazdığı saatler: "4'te" -> 16:00, "11.30'da" -> 11:30, "4 buçukta" -> 16:30."""
    def cevir(m: re.Match, dakika: int) -> str:
        if int(m.group("s")) > 23:
            return m.group(0)
        return _saat(int(m.group("s")), dakika, [tr_kucuk(w) for w in re.findall(r"[^\W\d_]+", metin[:m.start()])])

    bas, ek = r"(?<![\d.,:+])(?P<s>\d{1,2})", r"['’]?\s?(?:de|da|te|ta)\b"
    metin = re.sub(bas + r"\s+buçuk(?:ta)?\b(?!\s+(?:milyon|bin))", lambda m: cevir(m, 30), metin)
    metin = re.sub(bas + r"[.:](?P<d>[0-5]\d)" + ek, lambda m: cevir(m, int(m.group("d"))), metin)
    metin = re.sub(bas + r"['’](?:de|da|te|ta)\b", lambda m: cevir(m, 0), metin)
    return re.sub(r"(?<=\b[Ss]aat )(?P<s>\d{1,2})\b(?![.:+'’]?\d|['’]|\s+(?:buçuk|bin|milyon))",
                  lambda m: cevir(m, 0), metin)


def _rakamli_tutar(metin: str) -> str:
    """ "3 milyon 200 bine" -> 3200000, "20 bin" -> 20000, "1,5 milyon" -> 1500000 """
    def sayi(s: str) -> float:
        return float(s.replace(",", "."))
    metin = re.sub(r"(?<![\d.,])(\d+)\s+buçuk\s+milyon[au]?\b", lambda m: f"{m.group(1)}500000", metin)
    metin = re.sub(r"(?<![\d.,])(\d+)\s+milyon\s+(\d{1,3})\s+bin[ei]?\b",
                   lambda m: str(int(m.group(1)) * 1_000_000 + int(m.group(2)) * 1000), metin)
    return re.sub(r"(?<![\d.,])(\d+(?:,\d+)?)\s+(bin|milyon)(?:[eiau])?\b(?<!bina)",
                  lambda m: str(round(sayi(m.group(1)) * SAYI[m.group(2)])), metin)


def normallestir(metin: str) -> str:
    metin = _rakamli_saat(_rakamli_tutar(metin))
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
    # Whisper "üç artı bir"i "3-1" yazabiliyor; telefon ve tarih parçalarına dokunulmaz
    oda = r"(?<![\d\-.,:])(?<![\d\-] )([1-6])\s*-\s*([12])\b"
    oda_degil = r"(?!\s*[\-.:]?\s*\d|\s+(?:gün|saat|hafta|ay|yıl|dakika|kişi))"
    metin = re.sub(oda + oda_degil, r"\1+\2", metin)
    # Rakamla söylenmiş telefon, grupları nasıl bölünmüş olursa olsun: "0555-000-00-02" -> "05550000002"
    telefon = r"\b0\s*5\d{2}(?:[\s\-]*\d){7}\b"
    metin = re.sub(telefon, lambda m: re.sub(r"\D", "", m.group(0)), metin)
    return metin
