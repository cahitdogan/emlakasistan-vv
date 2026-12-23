"""Dış servis arayüzleri (LLM, STT, TTS). Her birinin gerçek ve sahte sürümü vardır (SRS 2.4, 6.2)."""
import base64
import io
import wave
from dataclasses import dataclass

from ..config import Settings
from .llm import FakeLLM, GeminiLLM, LanguageModel, OpenAICompatibleLLM, YedekliLLM, ZamanAsimliLLM
from .stt import FakeSTT, GeminiSTT, GroqWhisperSTT, SpeechToText, YedekliSTT
from .tts import FakeTTS, PiperTTS, SesSecici, TextToSpeech

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta"
# Gemini yedeği varken Groq'a ayrılan süre (sn): yedek de NFR-07'deki 15 saniyeye sığsın.
# Gemini genelde 1-2 sn'de döner, ara ara takılır; uzun beklemek yerine kısa sürede kesilip bir kez daha denenir.
GROQ_LLM_SURESI, GROQ_STT_SURESI, GEMINI_SURESI = 6, 3, 4


class ServisHatasi(Exception):
    """Dış servis hata verdi veya zamanında cevap vermedi (NFR-07)."""


@dataclass
class Adapters:
    llm: LanguageModel
    stt: SpeechToText
    tts: TextToSpeech
    gemini_once: "Adapters | None" = None  # aynı servisler, Gemini başta; yalnız Gemini anahtarı varsa


def build_adapters(settings: Settings) -> Adapters:
    if settings.services == "fake":
        return Adapters(llm=FakeLLM(), stt=FakeSTT(), tts=FakeTTS())
    gemini, sure = bool(settings.gemini_api_key), settings.service_timeout_s
    llm: LanguageModel = OpenAICompatibleLLM(
        settings.llm_base_url, settings.llm_api_key, settings.llm_model,
        timeout_s=min(sure, GROQ_LLM_SURESI) if gemini else sure, yedek_model=settings.llm_fallback_model)
    stt: SpeechToText = GroqWhisperSTT(
        settings.stt_base_url, settings.groq_api_key, settings.stt_model,
        timeout_s=min(sure, GROQ_STT_SURESI) if gemini else sure, yedek_model=settings.stt_fallback_model)
    tts = SesSecici(settings.voice, PiperTTS(settings.piper_model))
    gemini_once = None
    if gemini:
        g_sure = min(sure, GEMINI_SURESI)
        g_llm = GeminiLLM(GEMINI_URL + "/openai", settings.gemini_api_key, settings.gemini_model, timeout_s=g_sure)
        g_stt = GeminiSTT(GEMINI_URL, settings.gemini_api_key, settings.gemini_model, timeout_s=g_sure)
        gemini_once = Adapters(llm=ZamanAsimliLLM(YedekliLLM([g_llm, g_llm, llm]), sure),
                               stt=YedekliSTT([g_stt, g_stt, stt]), tts=tts)
        llm, stt = YedekliLLM([llm, g_llm, g_llm]), YedekliSTT([stt, g_stt, g_stt])
    return Adapters(llm=ZamanAsimliLLM(llm, sure), stt=stt, tts=tts, gemini_once=gemini_once)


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
