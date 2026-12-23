"""Dil modeli. OpenAI uyumlu sohbet API'si (Groq, OpenRouter) ve testler için betikli sahte model."""
import json
import logging
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass, field
from typing import Protocol

import httpx

from .yedek import YedekZinciri, kalan_yaz

log = logging.getLogger("emlakasistan.llm")


class LLMHatasi(Exception):
    pass


class KotaDoldu(LLMHatasi):
    """Servis 429 döndürdü: günlük istek veya dakikalık token sınırı."""


@dataclass
class AracCagrisi:
    id: str
    ad: str
    argumanlar: dict


@dataclass
class LLMCevabi:
    metin: str | None = None
    araclar: list[AracCagrisi] = field(default_factory=list)


class LanguageModel(Protocol):
    def tamamla(self, mesajlar: list[dict], araclar: list[dict]) -> LLMCevabi: ...


class OpenAICompatibleLLM:
    """`yedek_model`: ana modelin kotası dolduğunda (HTTP 429) aynı istek bu modele gönderilir."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout_s: float = 15, yedek_model: str = ""):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.api_key, self.model, self.timeout_s = api_key, model, timeout_s
        self.yedek_model = yedek_model

    def tamamla(self, mesajlar: list[dict], araclar: list[dict]) -> LLMCevabi:
        try:
            return self._tamamla(mesajlar, araclar, self.model)
        except KotaDoldu as e:
            if not self.yedek_model or self.yedek_model == self.model:
                raise
            log.warning("LLM %s kotası doldu, %s deneniyor: %s", self.model, self.yedek_model, e)
            return self._tamamla(mesajlar, araclar, self.yedek_model)

    def _govde(self, mesajlar: list[dict], araclar: list[dict], model: str) -> dict:
        return {"model": model, "messages": mesajlar, "tools": araclar, "tool_choice": "auto",
                "temperature": 0.2, "max_tokens": 300}

    def _tamamla(self, mesajlar: list[dict], araclar: list[dict], model: str) -> LLMCevabi:  # pragma: gercek-servis
        govde = self._govde(mesajlar, araclar, model)
        try:
            r = httpx.post(self.url, json=govde, timeout=self.timeout_s,
                           headers={"Authorization": f"Bearer {self.api_key}"})
            if r.status_code == 429:
                raise KotaDoldu(f"{model}: 429, retry-after={r.headers.get('retry-after')}")
            r.raise_for_status()
            kalan_yaz("cevap", r.headers)
            mesaj = r.json()["choices"][0]["message"]
        except (httpx.HTTPError, KeyError, ValueError) as e:
            raise LLMHatasi(str(e)) from e
        cagrilar = [AracCagrisi(c["id"], c["function"]["name"], json.loads(c["function"].get("arguments") or "{}"))
                    for c in mesaj.get("tool_calls") or []]
        return LLMCevabi(metin=mesaj.get("content"), araclar=cagrilar)


class GeminiLLM(OpenAICompatibleLLM):
    """Gemini'nin OpenAI uyumlu ucu. Gemini, geçmişteki araç çağrılarında kendi ürettiği imzayı ister; çağrı başka
    modelden gelmiş olabileceği için Google'ın bu durum için tanımladığı sabit değer gönderilir."""

    IMZA = {"google": {"thought_signature": "skip_thought_signature_validator"}}

    def _govde(self, mesajlar: list[dict], araclar: list[dict], model: str) -> dict:
        imzali = [{**m, "tool_calls": [{**c, "extra_content": self.IMZA} for c in m["tool_calls"]]}
                  if m.get("tool_calls") else m for m in mesajlar]
        # Düşünme token'ları da sınıra sayılır; 300 token cevabı yarıda kesebilir.
        return {**super()._govde(imzali, araclar, model), "max_tokens": 1000, "reasoning_effort": "minimal"}


class YedekliLLM(YedekZinciri):
    """Servisleri sırayla dener; hepsi hata verirse son hatayı iletir."""

    def tamamla(self, mesajlar: list[dict], araclar: list[dict]) -> LLMCevabi:
        return self._dene(lambda llm: llm.tamamla(mesajlar, araclar), LLMHatasi)


class ZamanAsimliLLM:
    """Alttaki model süre sınırını aşarsa LLMHatasi verir (NFR-07: 15 sn)."""

    def __init__(self, ic: LanguageModel, timeout_s: float):
        self.ic, self.timeout_s = ic, timeout_s
        self._havuz = ThreadPoolExecutor(max_workers=4)

    def tamamla(self, mesajlar: list[dict], araclar: list[dict]) -> LLMCevabi:
        gelecek = self._havuz.submit(self.ic.tamamla, mesajlar, araclar)
        try:
            return gelecek.result(timeout=self.timeout_s)
        except FutureTimeout:
            raise LLMHatasi("zaman aşımı") from None


Adim = LLMCevabi | Exception | Callable[[list[dict]], LLMCevabi]


class FakeLLM:
    """Betikli sahte model. Her çağrıda betikten sıradaki adımı döndürür; adım bir istisnaysa onu fırlatır.
    Betik biterse sabit bir cevap verir. Gelen mesajlar `cagrilar` listesinde saklanır."""

    def __init__(self, betik: list[Adim] | None = None, gecikme_s: float = 0.0):
        self.betik = list(betik or [])
        self.gecikme_s = gecikme_s
        self.cagrilar: list[list[dict]] = []

    def tamamla(self, mesajlar: list[dict], araclar: list[dict]) -> LLMCevabi:
        self.cagrilar.append(mesajlar)
        if self.gecikme_s:
            time.sleep(self.gecikme_s)
        if not self.betik:
            return LLMCevabi(metin="Size nasıl yardımcı olabilirim?")
        adim = self.betik.pop(0)
        if isinstance(adim, Exception):
            raise adim
        return adim(mesajlar) if callable(adim) else adim


def arac(arac_adi: str, /, **argumanlar) -> LLMCevabi:
    """Testlerde kısa yazım: tek araç çağrısı içeren model cevabı."""
    return LLMCevabi(araclar=[AracCagrisi(id=f"c_{arac_adi}", ad=arac_adi, argumanlar=argumanlar)])
