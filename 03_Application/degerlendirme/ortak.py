"""Değerlendirme betikleri için ortak kurulum: geçici veritabanı, UAT verisi ve gerçek servis adaptörleri."""
import json
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

from emlakasistan.adapters import build_adapters
from emlakasistan.chat import templates_tr as T
from emlakasistan.chat.conversation import Asistan, TurSonucu
from emlakasistan.clock import SystemClock
from emlakasistan.config import Settings, load_dotenv
from emlakasistan.db import make_engine, make_session_factory
from emlakasistan.seed import yukle

KOK = Path(__file__).resolve().parents[2]
TEST_DATA = KOK / "02_Test_Planning" / "Test_Data"
RAPORLAR = Path(__file__).resolve().parents[1] / "raporlar"


def ayarlar() -> Settings:
    load_dotenv()
    s = Settings()
    if s.services != "gercek" or not s.groq_api_key:
        sys.exit("Bu betik gerçek servis ister: .env içinde SERVISLER=gercek ve GROQ_API_KEY tanımlayın.")
    return s


def asistan_kur(settings: Settings, veri_dizini: str) -> tuple[Asistan, object]:
    engine = make_engine(f"sqlite:///{Path(veri_dizini) / 'degerlendirme.db'}")
    yukle(engine, uat=True, parolalar={"SEED_D1_PAROLA": "x", "SEED_D2_PAROLA": "x", "SEED_YONETICI_PAROLA": "x"})
    session = make_session_factory(engine)()
    return Asistan(session, SystemClock(), build_adapters(settings), settings), session


def kotali_tur(asistan: Asistan, gid: str, metin: str, deneme: int = 4) -> TurSonucu:
    """Ücretsiz kota (dakikalık token sınırı) dolduğunda bekleyip aynı turu yeni görüşmede yeniden dener."""
    for i in range(deneme):
        s = asistan.tur(gid, metin)
        if s.cevap != T.TEKNIK_SORUN:
            return s
        bekle = 20 * (i + 1)
        print(f"   servis hatası/kota, {bekle} sn bekleniyor…", flush=True)
        time.sleep(bekle)
        gid, _ = asistan.baslat()
    return s


def kaydet(ad: str, veri: dict) -> Path:
    RAPORLAR.mkdir(exist_ok=True)
    yol = RAPORLAR / f"{ad}_{datetime.now():%Y%m%d_%H%M}.json"
    yol.write_text(json.dumps(veri, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return yol


def gecici_dizin() -> tempfile.TemporaryDirectory:
    return tempfile.TemporaryDirectory()
