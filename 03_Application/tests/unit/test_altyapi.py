"""Altyapı testleri: saat ve ayarlar. Gereksinim testi değildir; enjekte edilebilir saatin çalıştığını gösterir."""
import os
from datetime import datetime

from emlakasistan.clock import FixedClock, SystemClock
from emlakasistan.config import Settings, load_dotenv


def test_sabit_saat_ilerletilir_ve_ayarlanir():
    c = FixedClock(datetime(2027, 1, 4, 9, 0))
    c.advance(minutes=90)
    assert c.now() == datetime(2027, 1, 4, 10, 30)
    c.set(datetime(2027, 1, 5))
    assert c.now() == datetime(2027, 1, 5)


def test_sistem_saati_saat_dilimsiz_ve_saniye_hassasiyetinde():
    simdi = SystemClock().now()
    assert simdi.tzinfo is None and simdi.microsecond == 0


def test_ayarlar_varsayilan_olarak_sahte_servis_kullanir(monkeypatch):
    monkeypatch.delenv("SERVISLER", raising=False)
    s = Settings()
    assert s.services == "fake" and s.stt_min_confidence == 0.55 and s.service_timeout_s == 15


def test_dotenv_ortamdaki_degeri_ezmez(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("# yorum\nOFIS_ADI=Dosyadaki Ofis\nSTT_MIN_CONFIDENCE='0.7'\n", encoding="utf-8")
    monkeypatch.setenv("OFIS_ADI", "Ortamdaki Ofis")
    monkeypatch.delenv("STT_MIN_CONFIDENCE", raising=False)
    load_dotenv(str(env))
    monkeypatch.setenv("STT_MIN_CONFIDENCE", os.environ["STT_MIN_CONFIDENCE"])  # test sonunda geri alınsın
    assert Settings().office_name == "Ortamdaki Ofis" and Settings().stt_min_confidence == 0.7
    load_dotenv(str(tmp_path / "yok.env"))
