"""Ses sentezi. Yerel Piper (ayrı süreç) ve testler için sahte sürüm (Technical_Decisions 4.6).

TTS hata verirse cevap yalnızca yazılı gösterilir (NFR-07).
"""
import asyncio
import io
import logging
import re

# Piper yalnızca sabit argümanlarla ve shell olmadan çağrılır; metin stdin ile verilir.
import subprocess  # nosec B404
import sys
import tempfile
import threading
import time
from collections.abc import Iterator
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

log = logging.getLogger("emlakasistan.ses")
ONBELLEK_BOYU = 64
HAVUZ = ThreadPoolExecutor(max_workers=8, thread_name_prefix="tts")


class TTSHatasi(Exception):
    pass


class TextToSpeech(Protocol):
    def sentezle(self, metin: str) -> bytes: ...

    def akis(self, metin: str) -> Iterator[bytes]:
        """Sesi üretildikçe parça parça verir; ilk parça gelmeden hata varsa TTSHatasi fırlatır."""
        ...


BIRLER = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
ONLAR = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
SIRA = {"bir": "birinci", "iki": "ikinci", "üç": "üçüncü", "dört": "dördüncü", "beş": "beşinci", "altı": "altıncı",
        "yedi": "yedinci", "sekiz": "sekizinci", "dokuz": "dokuzuncu", "on": "onuncu", "yirmi": "yirminci",
        "otuz": "otuzuncu", "kırk": "kırkıncı", "elli": "ellinci"}


def sayi_yazi(n: int) -> str:
    """1025 -> 'bin yirmi beş'. Çok dilli sesler rakamı başka dilde okuyabildiği için sayılar yazıyla verilir."""
    if n == 0:
        return "sıfır"
    parcalar = []
    for basamak, ad in ((10**9, "milyar"), (10**6, "milyon"), (1000, "bin"), (1, "")):
        grup, n = divmod(n, basamak)
        if not grup:
            continue
        yuz, kalan = divmod(grup, 100)
        if yuz:
            parcalar += [BIRLER[yuz]] * (yuz > 1) + ["yüz"]
        if not (grup == 1 and ad == "bin"):  # "bir bin" değil "bin"
            parcalar += [ONLAR[kalan // 10], BIRLER[kalan % 10]]
        parcalar.append(ad)
    return " ".join(p for p in parcalar if p)


def _rakam_grubu(s: str) -> str:
    if len(s) > 1 and s[0] == "0" or len(s) > 12:  # telefon, kod: rakam rakam
        return " ".join(sayi_yazi(int(c)) for c in s)
    return sayi_yazi(int(s))


def _saat_yazi(m: re.Match) -> str:
    dakika = int(m[2])
    return sayi_yazi(int(m[1])) + (f" {'sıfır ' if dakika < 10 else ''}{sayi_yazi(dakika)}" if dakika else "")


def _sirali(m: re.Match) -> str:
    *bas, son = sayi_yazi(int(m[1])).split()
    return " ".join([*bas, SIRA.get(son, son + "inci")])


def okunus(metin: str) -> str:
    """Ekrandaki yazımı seslendirilecek hâle çevirir; ekrandaki cevap değişmez.
    '3+1' -> 'üç artı bir', '3.200.000 TL' -> 'üç milyon iki yüz bin lira', '14:30' -> 'on dört otuz'."""
    metin = re.sub(r"(?<=\d)\.(?=\d{3}(?!\d))", "", metin)
    metin = re.sub(r"(\d)\s*\+\s*(\d)", r"\1 artı \2", metin)
    metin = re.sub(r"\bTL\b", "lira", metin)
    metin = re.sub(r"\bm²|\bm2\b", "metrekare", metin)
    metin = re.sub(r"\b(\d{1,2}):(\d{2})\b", _saat_yazi, metin)
    metin = re.sub(r"\b(\d{1,2})\.(?=\s+[a-zçğıöşü])", _sirali, metin)  # "3. katta"
    metin = re.sub(r"(\d+),(\d+)", lambda m: f"{_rakam_grubu(m[1])} virgül {_rakam_grubu(m[2])}", metin)
    return re.sub(r"\d+", lambda m: _rakam_grubu(m[0]), metin)


class EdgeTTS:
    """Microsoft'un nöral sesleri (edge-tts paketi). Ağ gerekir, anahtar gerekmez; çıktı MP3'tür."""
    yarisir = True  # süresi ağa bağlı: gecikirse YedekliTTS yerel sesi de başlatır

    def __init__(self, ses: str = "tr-TR-EmelNeural", timeout_s: float = 6, hiz: float = 1.0):
        self.ses, self.timeout_s = ses, timeout_s
        self.oran = f"{round((hiz - 1) * 100):+d}%"

    def akis(self, metin: str) -> Iterator[bytes]:  # pragma: gercek-servis
        # Servis parçalar arasında saniyelerce takılabiliyor; söz yarıda kalmasın diye ses bütün olarak verilir.
        yield self.sentezle(metin)

    def sentezle(self, metin: str) -> bytes:  # pragma: gercek-servis
        async def _topla() -> bytes:
            import edge_tts
            return b"".join([p["data"] async for p in edge_tts.Communicate(metin, self.ses, rate=self.oran).stream()
                             if p["type"] == "audio"])
        try:
            veri = asyncio.run(asyncio.wait_for(_topla(), self.timeout_s))
        except Exception as e:  # paket yok, ağ yok, zaman aşımı: hepsi yedek sese düşürür
            raise TTSHatasi(f"edge-tts: {type(e).__name__} {e}") from e
        if not veri:
            raise TTSHatasi("edge-tts boş ses döndürdü")
        return veri


class YedekliTTS:
    """Sağlayıcıları sırayla dener. Hata veren sağlayıcı `bekleme_s` boyunca atlanır, böylece ağ yokken her cevap
    zaman aşımı beklemez. Aynı cümle (karşılama, 'tekrar söyler misiniz') yeniden sentezlenmez."""

    def __init__(self, saglayicilar: list[TextToSpeech], bekleme_s: float = 15, yaris_s: float = 1.0):
        self.saglayicilar, self.bekleme_s, self.yaris_s = saglayicilar, bekleme_s, yaris_s
        self._atla: dict[int, float] = {}
        self._onbellek: dict[str, bytes] = {}

    def sentezle(self, metin: str) -> bytes:
        metin = okunus(metin)
        if metin in self._onbellek:
            return self._onbellek[metin]
        son_hata: Exception = TTSHatasi("Kullanılabilir ses sağlayıcısı yok")
        for i, s in enumerate(self.saglayicilar):
            if self._atla.get(i, 0) > time.monotonic():
                continue
            try:
                veri = s.sentezle(metin)
            except TTSHatasi as e:
                log.warning("TTS sağlayıcısı atlandı: %s", e)
                self._atla[i], son_hata = time.monotonic() + self.bekleme_s, e
                continue
            if i == 0:  # yedek ses önbelleğe alınmaz: ana ses dönünce cümle yine onunla okunur
                self._sakla(metin, veri)
            return veri
        raise son_hata

    def akis(self, metin: str) -> Iterator[bytes]:
        metin = okunus(metin)
        if metin in self._onbellek:
            yield self._onbellek[metin]
            return
        ana = self.saglayicilar[0] if self.saglayicilar else None
        if len(self.saglayicilar) > 1 and getattr(ana, "yarisir", False) and self._atla.get(0, 0) <= time.monotonic():
            yield from self._yaris(ana, metin)
        else:
            yield from self._sirayla(metin)

    def _yaris(self, ana: TextToSpeech, metin: str) -> Iterator[bytes]:
        """Ana ses `yaris_s` içinde hazır değilse yedek de başlar; hangisi önce hazırsa o okunur."""
        is_ = HAVUZ.submit(ana.sentezle, metin)
        is_.add_done_callback(lambda f: None if f.exception() else self._sakla(metin, f.result()))
        try:
            yield ButunSes(is_.result(timeout=self.yaris_s))
            return
        except FutureTimeout:
            pass
        except TTSHatasi as e:
            log.warning("TTS sağlayıcısı atlandı: %s", e)
            self._atla[0] = time.monotonic() + self.bekleme_s
        yedek = self._sirayla(metin, 1)
        ilk_is = HAVUZ.submit(next, yedek)
        wait([is_, ilk_is], return_when=FIRST_COMPLETED)
        if is_.done() and not is_.exception():  # ana ses yedekten önce yetişti
            yield ButunSes(is_.result())
            return
        try:
            ilk = ilk_is.result()
        except TTSHatasi:  # yedek yok: ana sesin bitmesi beklenir, o da olmazsa hata çağırana gider
            yield ButunSes(is_.result())
            return
        if is_.done() and not is_.exception():
            yield ButunSes(is_.result())
            return
        log.warning("TTS: ana ses %.1f sn'de yetişmedi, yedek ses okuyor", self.yaris_s)
        self._atla[0] = time.monotonic() + self.bekleme_s
        yield ilk
        yield from yedek

    def _sirayla(self, metin: str, ilk_sira: int = 0) -> Iterator[bytes]:
        son_hata: Exception = TTSHatasi("Kullanılabilir ses sağlayıcısı yok")
        for i, s in enumerate(self.saglayicilar[ilk_sira:], ilk_sira):
            if self._atla.get(i, 0) > time.monotonic():
                continue
            parcalar: list[bytes] = []
            try:
                for parca in s.akis(metin):
                    parcalar.append(parca)
                    yield parca
            except TTSHatasi as e:
                log.warning("TTS akışı kesildi: %s", e)
                self._atla[i], son_hata = time.monotonic() + self.bekleme_s, e
                if parcalar:  # çalmaya başlamış ses başka bir sesle sürdürülemez
                    return
                continue
            if parcalar:
                if i == 0:
                    self._sakla(metin, b"".join(parcalar))
                return
        raise son_hata

    def _sakla(self, metin: str, veri: bytes) -> None:
        if len(self._onbellek) >= ONBELLEK_BOYU:
            self._onbellek.pop(next(iter(self._onbellek)))
        self._onbellek[metin] = veri


class ButunSes(bytes):
    """Tek parçada gelen ses. Boyu belli olduğu için tarayıcı süresini bilir; kanıt işaretleri tam zamanında çizilir."""


def mp3(ornekler, hz: int = 44100) -> bytes:  # pragma: gercek-servis
    """Bir cümlenin MP3'ü ve ardından 0,2 sn sessizlik. Tarayıcı WAV akışını saniyelerce biriktirdiği için MP3 seçildi.
    İlk çerçeve yalnız o cümlenin süresini yazan etikettir; cümleler art arda eklendiğinden atılır."""
    import numpy as np
    import soundfile as sf
    tampon = io.BytesIO()
    sf.write(tampon, np.concatenate([ornekler, np.zeros(hz // 5, "float32")]), hz, format="MP3",
             bitrate_mode="CONSTANT", compression_level=0.6)
    veri = tampon.getvalue()
    if b"Xing" in veri[:200] or b"Info" in veri[:200]:
        veri = veri[veri.index(veri[:2], 100):]
    return veri


class SupertonicTTS:
    """Supertonic 3 (ONNX, işlemcide çalışır): internet gerekmez, metin bilgisayardan çıkmaz. Model bir kez yüklenir ve
    bütün sesler paylaşır. Cümle cümle üretilir, ilk cümle hazır olunca çalmaya başlar."""
    _model = None
    _kilit = threading.Lock()  # onnx oturumu aynı anda tek üretim yapar

    def __init__(self, ses: str = "F1", hiz: float = 1.0):
        self.ses, self.hiz = ses, hiz

    def _uret(self, cumle: str) -> bytes:  # pragma: gercek-servis
        try:
            with SupertonicTTS._kilit:
                if SupertonicTTS._model is None:
                    from supertonic import TTS
                    SupertonicTTS._model = TTS(auto_download=False)  # 400 MB; README'deki komutla önceden indirilir
                m = SupertonicTTS._model
                w, _ = m.synthesize(cumle, voice_style=m.get_voice_style(voice_name=self.ses), lang="tr",
                                    speed=1.05 * self.hiz)
            return mp3(w[0].clip(-1, 1))
        except Exception as e:  # paket veya model yok
            raise TTSHatasi(f"Supertonic: {type(e).__name__} {e}") from e

    def akis(self, metin: str) -> Iterator[bytes]:
        for c in re.split(r"(?<=[.?!;:])\s+", metin):
            if c.strip():
                yield self._uret(c)

    def sentezle(self, metin: str) -> bytes:
        return b"".join(self.akis(metin))


@dataclass(frozen=True)
class Ses:
    ad: str
    cinsiyet: str
    motor: str  # edge: internet ister | yerel: bilgisayarda üretilir
    kod: str


# Sıra, 23 Aralık 2026'daki kör dinlemenin (Gemini Neon, 2 tur, 12 aday) puan sırasıdır.
SESLER = {
    "ava": Ses("Ava", "kadın", "edge", "en-US-AvaMultilingualNeural"),
    "brian": Ses("Brian", "erkek", "edge", "en-US-BrianMultilingualNeural"),
    "emma": Ses("Emma", "kadın", "edge", "en-US-EmmaMultilingualNeural"),
    "emel": Ses("Emel", "kadın", "edge", "tr-TR-EmelNeural"),
    "ahmet": Ses("Ahmet", "erkek", "edge", "tr-TR-AhmetNeural"),
    "f1": Ses("Defne", "kadın", "yerel", "F1"),
    "f3": Ses("Selin", "kadın", "yerel", "F3"),
    "m1": Ses("Mert", "erkek", "yerel", "M1"),
}


class SesSecici:
    """Ses ayarları panelindeki ses ve hıza göre zincir kurar: seçilen ses → aynı cinsiyette yerel ses → Piper.
    Yerel ses seçildiyse metin hiçbir durumda internete gönderilmez."""

    def __init__(self, varsayilan: str = "ava", piper: TextToSpeech | None = None):
        self.varsayilan, self.piper = varsayilan if varsayilan in SESLER else "ava", piper
        self._zincirler: dict[tuple[str, float], YedekliTTS] = {}

    def zincir(self, ses: str | None = None, hiz: float = 1.0) -> YedekliTTS:
        ses = ses if ses in SESLER else self.varsayilan
        hiz = round(min(1.3, max(0.8, hiz)) * 20) / 20
        if (ses, hiz) not in self._zincirler:
            s = SESLER[ses]
            yerel = "M1" if s.cinsiyet == "erkek" else "F1"
            liste: list[TextToSpeech] = [EdgeTTS(s.kod, hiz=hiz), SupertonicTTS(yerel, hiz)] if s.motor == "edge" \
                else [SupertonicTTS(s.kod, hiz)]
            self._zincirler[ses, hiz] = YedekliTTS([*liste, *([self.piper] if self.piper else [])])
        return self._zincirler[ses, hiz]

    def akis(self, metin: str, ses: str | None = None, hiz: float = 1.0) -> Iterator[bytes]:
        return self.zincir(ses, hiz).akis(metin)

    def sentezle(self, metin: str, ses: str | None = None, hiz: float = 1.0) -> bytes:
        return self.zincir(ses, hiz).sentezle(metin)

    def isit(self, cumleler: list[str]) -> None:  # pragma: gercek-servis
        """Açılışta arka planda: sık cümleler önbelleğe alınır, yerel model belleğe yüklenir."""
        for is_ in (*(lambda c=c: self.sentezle(c) for c in cumleler), lambda: SupertonicTTS().sentezle("Merhaba.")):
            try:
                is_()
            except TTSHatasi as e:
                log.warning("Ses ısıtma: %s", e)


class PiperTTS:
    def __init__(self, model_yolu: str, timeout_s: float = 15):
        self.model_yolu, self.timeout_s = model_yolu, timeout_s

    def akis(self, metin: str) -> Iterator[bytes]:
        yield self.sentezle(metin)

    def sentezle(self, metin: str) -> bytes:  # pragma: gercek-servis
        if not Path(self.model_yolu).exists():
            raise TTSHatasi(f"Piper ses modeli bulunamadı: {self.model_yolu}")
        with tempfile.TemporaryDirectory() as d:
            cikti = Path(d) / "cevap.wav"
            try:
                subprocess.run([sys.executable, "-m", "piper", "-m", self.model_yolu, "-f", str(cikti)],  # noqa: S603 # nosec B603
                               input=metin.encode(), capture_output=True, timeout=self.timeout_s, check=True)
                return cikti.read_bytes()
            except (subprocess.SubprocessError, OSError) as e:
                raise TTSHatasi(str(e)) from e


class FakeTTS:
    def __init__(self, hata: bool = False):
        self.hata = hata
        self.metinler: list[str] = []

    def akis(self, metin: str, ses: str | None = None, hiz: float = 1.0) -> Iterator[bytes]:
        yield self.sentezle(metin)

    def sentezle(self, metin: str, ses: str | None = None, hiz: float = 1.0) -> bytes:
        self.metinler.append(metin)
        if self.hata:
            raise TTSHatasi("sahte TTS hatası")
        from . import sessiz_wav
        return sessiz_wav(0.1)
