"""Ortam değişkenlerinden okunan ayarlar. API anahtarları yalnızca ortamda tutulur (SRS 6.2)."""
import os
from dataclasses import dataclass, field


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


@dataclass(frozen=True)
class Settings:
    database_url: str = field(default_factory=lambda: _env("DATABASE_URL", "sqlite:///emlakasistan.db"))
    secret_key: str = field(default_factory=lambda: _env("SECRET_KEY", ""))
    office_name: str = field(default_factory=lambda: _env("OFIS_ADI", "Örnek Emlak Ofisi"))
    # "fake" seçilirse dış servis kullanılmaz (testler, CI, internetsiz demo).
    services: str = field(default_factory=lambda: _env("SERVISLER", "fake"))
    groq_api_key: str = field(default_factory=lambda: _env("GROQ_API_KEY"))
    llm_base_url: str = field(default_factory=lambda: _env("LLM_BASE_URL", "https://api.groq.com/openai/v1"))
    llm_model: str = field(default_factory=lambda: _env("LLM_MODEL", "openai/gpt-oss-120b"))
    llm_api_key: str = field(default_factory=lambda: _env("LLM_API_KEY") or _env("GROQ_API_KEY"))
    stt_base_url: str = field(default_factory=lambda: _env("STT_BASE_URL", "https://api.groq.com/openai/v1"))
    stt_model: str = field(default_factory=lambda: _env("STT_MODEL", "whisper-large-v3"))
    # Ana modelin kotası dolunca kullanılır; boş bırakılırsa yedek yoktur.
    stt_fallback_model: str = field(default_factory=lambda: _env("STT_YEDEK_MODEL", "whisper-large-v3-turbo"))
    llm_fallback_model: str = field(default_factory=lambda: _env("LLM_YEDEK_MODEL", "openai/gpt-oss-20b"))
    # Groq'a hiç ulaşılamazsa anlama ve cevap Gemini'ye geçer; anahtar boşsa bu yedek kapalıdır.
    gemini_api_key: str = field(default_factory=lambda: _env("GEMINI_API_KEY"))
    gemini_model: str = field(default_factory=lambda: _env("GEMINI_MODEL", "gemini-3.1-flash-lite"))
    stt_min_confidence: float = field(default_factory=lambda: float(_env("STT_MIN_CONFIDENCE", "0.55")))
    # Panelde seçim yapılmadığında kullanılan ses (adapters/tts.py SESLER). ava, brian, emma, emel, ahmet: metin
    # internete gider. f1, f3, m1: bilgisayarda üretilir.
    voice: str = field(default_factory=lambda: _env("SES", "ava"))
    piper_model: str = field(default_factory=lambda: _env("PIPER_MODEL", "piper/tr_TR-dfki-medium.onnx"))
    service_timeout_s: float = field(default_factory=lambda: float(_env("SERVIS_ZAMAN_ASIMI", "15")))
    secure_cookies: bool = field(default_factory=lambda: _env("GUVENLI_CEREZ", "0") == "1")


def load_dotenv(yol: str = ".env") -> None:
    """Basit .env okuyucu: ortamda zaten tanımlı olan değişkenlerin üzerine yazmaz."""
    if not os.path.exists(yol):
        return
    with open(yol, encoding="utf-8") as f:
        for satir in f:
            satir = satir.strip()
            if satir and not satir.startswith("#") and "=" in satir:
                ad, deger = satir.split("=", 1)
                os.environ.setdefault(ad.strip(), deger.strip().strip('"').strip("'"))
