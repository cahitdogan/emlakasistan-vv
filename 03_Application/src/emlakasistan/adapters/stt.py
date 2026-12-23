"""Konuşma tanıma. Groq Whisper (verbose_json ile güven değeri) ve testler için sahte sürüm (FR-15, Y-13)."""
import base64
import logging
import math
from dataclasses import dataclass
from typing import Protocol

import httpx

from .yedek import YedekZinciri, kalan_yaz

# Whisper'ın yazımı yönlendirmesi için alan sözlüğü (Technical_Decisions 4.2)
# Örnek müşteri cümleleri biçimindedir: Whisper sayı, saat ve telefon yazımını kelime listesinden değil örnekten alır.
ALAN_SOZLUGU = ("1025 numaralı ilan için aradım. Çünür'de satılık 3+1 daire var mı? Pazartesi 14:30'da görebilir "
                "miyim? Telefonum 0555 000 00 02. Merkez, Gazi Kemal, Modernevler, Bahçelievler, Davraz, Hızırbey, "
                "Kutlubey, Isparta.")
log = logging.getLogger("emlakasistan.ses")
BOS_SES_ESIGI = 0.6  # no_speech_prob bunun üstündeyse segment boş sayılır


class STTHatasi(Exception):
    pass


@dataclass
class STTSonucu:
    metin: str
    guven: float


class SpeechToText(Protocol):
    def tani(self, wav: bytes) -> STTSonucu: ...


def guven_hesapla(segmentler: list[dict]) -> tuple[str, float]:
    """Süre ağırlıklı exp(avg_logprob) ortalaması; no_speech_prob > 0,6 segmentler atılır (Y-13)."""
    toplam_sure, agirlikli, metinler = 0.0, 0.0, []
    for s in segmentler:
        if s.get("no_speech_prob", 0) > BOS_SES_ESIGI:
            continue
        sure = max(float(s.get("end", 0)) - float(s.get("start", 0)), 0.01)
        toplam_sure += sure
        agirlikli += sure * math.exp(float(s.get("avg_logprob", -10)))
        metinler.append(s.get("text", "").strip())
    if not toplam_sure:
        return "", 0.0
    return " ".join(m for m in metinler if m), agirlikli / toplam_sure


class GroqWhisperSTT:
    """`yedek_model`: ana modelin kotası dolar veya servis hata verirse aynı kayıt bu modele gönderilir."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout_s: float = 15, yedek_model: str = ""):
        self.url = base_url.rstrip("/") + "/audio/transcriptions"
        self.api_key, self.model, self.timeout_s = api_key, model, timeout_s
        self.yedek_model = yedek_model

    def tani(self, wav: bytes) -> STTSonucu:
        try:
            return self._tani(wav, self.model)
        except STTHatasi as e:
            if not self.yedek_model or self.yedek_model == self.model:
                raise
            log.warning("STT %s hata verdi, %s deneniyor: %s", self.model, self.yedek_model, e)
            return self._tani(wav, self.yedek_model)

    def _tani(self, wav: bytes, model: str) -> STTSonucu:  # pragma: gercek-servis
        try:
            r = httpx.post(self.url, timeout=self.timeout_s, headers={"Authorization": f"Bearer {self.api_key}"},
                           files={"file": ("tur.wav", wav, "audio/wav")},
                           data={"model": model, "language": "tr", "response_format": "verbose_json",
                                 "prompt": ALAN_SOZLUGU, "temperature": "0"})
            r.raise_for_status()
            kalan_yaz("anlama", r.headers)
            metin, guven = guven_hesapla(r.json().get("segments") or [])
        except (httpx.HTTPError, ValueError) as e:
            raise STTHatasi(str(e)) from e
        return STTSonucu(metin=metin, guven=guven)


class GeminiSTT:
    """Groq'a ulaşılamadığında kullanılır. Gemini güven değeri vermez; metin geldiyse sabit GUVEN kullanılır."""

    GUVEN = 0.7
    YONERGE = ("Bu telefon kaydındaki Türkçe konuşmayı aynen yazıya dök. Soruya cevap verme, yorum ekleme. "
               "Anlaşılır konuşma yoksa yalnızca YOK yaz. Yazım örneği (kayıtta geçmiyorsa yazma): ")

    def __init__(self, base_url: str, api_key: str, model: str, timeout_s: float = 15):
        self.url = f"{base_url.rstrip('/')}/models/{model}:generateContent"
        self.api_key, self.timeout_s = api_key, timeout_s

    def tani(self, wav: bytes) -> STTSonucu:
        govde = {"contents": [{"parts": [
                    {"text": self.YONERGE + ALAN_SOZLUGU},
                    {"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(wav).decode()}}]}],
                 "generationConfig": {"temperature": 0, "maxOutputTokens": 1000,
                                      "thinkingConfig": {"thinkingLevel": "minimal"}}}
        try:
            r = httpx.post(self.url, json=govde, timeout=self.timeout_s, headers={"x-goog-api-key": self.api_key})
            r.raise_for_status()
            parcalar = r.json()["candidates"][0]["content"].get("parts") or []
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
            raise STTHatasi(str(e)) from e
        metin = " ".join(p.get("text", "").strip() for p in parcalar if not p.get("thought")).strip()
        if not metin or metin.strip(".").upper() == "YOK":
            return STTSonucu("", 0.0)
        return STTSonucu(metin, self.GUVEN)


class YedekliSTT(YedekZinciri):
    """Servisleri sırayla dener; hepsi hata verirse son hatayı iletir."""

    def tani(self, wav: bytes) -> STTSonucu:
        return self._dene(lambda stt: stt.tani(wav), STTHatasi)


class FakeSTT:
    """Her çağrıda sıradaki sonucu döndürür; sonuç bir istisnaysa fırlatır. Liste boşsa boş metin döner."""

    def __init__(self, sonuclar: list[STTSonucu | Exception] | None = None):
        self.sonuclar = list(sonuclar or [])

    def tani(self, wav: bytes) -> STTSonucu:
        if not self.sonuclar:
            return STTSonucu("", 0.0)
        s = self.sonuclar.pop(0)
        if isinstance(s, Exception):
            raise s
        return s
