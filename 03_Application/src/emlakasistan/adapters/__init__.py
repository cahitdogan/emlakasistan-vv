"""Dış servis arayüzleri (LLM, STT, TTS). Her birinin gerçek ve sahte sürümü vardır (SRS 2.4, 6.2)."""
import base64
import io
import wave
from dataclasses import dataclass

from ..config import Settings
from .llm import FakeLLM, LanguageModel, OpenAICompatibleLLM, ZamanAsimliLLM
from .stt import FakeSTT, GroqWhisperSTT, SpeechToText
from .tts import FakeTTS, PiperTTS, SesSecici, TextToSpeech


class ServisHatasi(Exception):
    """Dış servis hata verdi veya zamanında cevap vermedi (NFR-07)."""


@dataclass
class Adapters:
    llm: LanguageModel
    stt: SpeechToText
    tts: TextToSpeech


def build_adapters(settings: Settings) -> Adapters:
    if settings.services == "fake":
        return Adapters(llm=FakeLLM(), stt=FakeSTT(), tts=FakeTTS())
    llm = OpenAICompatibleLLM(settings.llm_base_url, settings.llm_api_key, settings.llm_model,  # pragma: gercek-servis
                              timeout_s=settings.service_timeout_s, yedek_model=settings.llm_fallback_model)
    piper = PiperTTS(settings.piper_model)  # pragma: gercek-servis
    return Adapters(llm=ZamanAsimliLLM(llm, settings.service_timeout_s),  # pragma: gercek-servis
                    stt=GroqWhisperSTT(settings.stt_base_url, settings.groq_api_key, settings.stt_model,
                                       timeout_s=settings.service_timeout_s, yedek_model=settings.stt_fallback_model),
                    tts=SesSecici(settings.voice, piper))


def wav_suresi(veri: bytes) -> float:
    """WAV dosyasının süresi (sn). Bozuk veya WAV olmayan veri ValueError verir."""
    try:
        with wave.open(io.BytesIO(veri), "rb") as w:
            return w.getnframes() / float(w.getframerate())
    except (wave.Error, EOFError, ZeroDivisionError) as e:
        raise ValueError("WAV okunamadı") from e


def sessiz_wav(sure_sn: float = 0.2, hz: int = 16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(hz)
        w.writeframes(b"\x00\x00" * int(sure_sn * hz))
    return buf.getvalue()


def b64(veri: bytes | None) -> str | None:
    return base64.b64encode(veri).decode() if veri else None


__all__ = ["Adapters", "FakeLLM", "FakeSTT", "FakeTTS", "ServisHatasi", "b64", "build_adapters", "sessiz_wav",
           "wav_suresi"]
