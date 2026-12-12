"""Ses sentezi. Yerel Piper (ayrı süreç) ve testler için sahte sürüm (Technical_Decisions 4.6).

TTS hata verirse cevap yalnızca yazılı gösterilir (NFR-07).
"""
# Piper yalnızca sabit argümanlarla ve shell olmadan çağrılır; metin stdin ile verilir.
import subprocess  # nosec B404
import sys
import tempfile
from pathlib import Path
from typing import Protocol


class TTSHatasi(Exception):
    pass


class TextToSpeech(Protocol):
    def sentezle(self, metin: str) -> bytes: ...


class PiperTTS:
    def __init__(self, model_yolu: str, timeout_s: float = 15):
        self.model_yolu, self.timeout_s = model_yolu, timeout_s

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

    def sentezle(self, metin: str) -> bytes:
        self.metinler.append(metin)
        if self.hata:
            raise TTSHatasi("sahte TTS hatası")
        from . import sessiz_wav
        return sessiz_wav(0.1)
