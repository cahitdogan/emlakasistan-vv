"""Ortak test ortamı. Her test kendi SQLite dosyasını kurar; dış servislerin yerine sahteleri kullanılır.

Test fonksiyonlarının adı Test_Cases.xlsx'teki ID ile başlar (örn. test_TC_U_01_...).
"""
from datetime import date, time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from emlakasistan.adapters import Adapters, FakeLLM, FakeSTT, FakeTTS
from emlakasistan.clock import FixedClock
from emlakasistan.config import Settings
from emlakasistan.db import make_engine, make_session_factory
from emlakasistan.models import Danisman, MusaitAralik
from emlakasistan.seed import yukle
from emlakasistan.web.app import create_app
from tests.yardimci import KULLANICILAR, PAROLALAR, G, dt


@pytest.fixture
def clock() -> FixedClock:
    return FixedClock(dt(G, "09:00", -2))


@pytest.fixture
def db_url(tmp_path) -> str:
    return f"sqlite:///{tmp_path / 'test.db'}"


@pytest.fixture
def engine(db_url, clock):
    e = make_engine(db_url)
    yukle(e, simdi=clock.now(), parolalar=PAROLALAR)
    yield e
    e.dispose()


@pytest.fixture
def session(engine) -> Session:
    s = make_session_factory(engine)()
    yield s
    s.close()


@pytest.fixture
def danisman(session):
    def _getir(kod: str) -> Danisman:
        return session.query(Danisman).filter_by(kod=kod).one()
    return _getir


@pytest.fixture
def aralik_ekle(session, danisman, clock):
    """Doğrudan aralık kaydı (kural kontrolü olmadan; ön koşul kurmak için)."""
    def _ekle(kod: str, gun: date, bas: str, bit: str):
        d = danisman(kod)
        session.add(MusaitAralik(danisman_id=d.id, tarih=gun, baslangic=time.fromisoformat(bas),
                                 bitis=time.fromisoformat(bit), ekleyen_id=d.id, eklenme_zamani=clock.now()))
        session.commit()
    return _ekle


@pytest.fixture
def adapters() -> Adapters:
    return Adapters(llm=FakeLLM(), stt=FakeSTT(), tts=FakeTTS())


@pytest.fixture
def app(engine, db_url, clock, adapters):
    return create_app(Settings(database_url=db_url, secret_key="test-anahtari", services="fake",
                               office_name="Örnek Emlak Ofisi"), clock=clock, adapters=adapters)


@pytest.fixture
def client(app) -> TestClient:
    with TestClient(app) as c:
        yield c


@pytest.fixture
def giris(app):
    """Verilen kullanıcıyla giriş yapmış ayrı bir istemci döndürür."""
    istemciler = []

    def _giris(kullanici: str | None) -> TestClient:
        c = TestClient(app)
        if kullanici:
            r = c.post("/api/panel/giris", json={"kullanici_adi": kullanici, "parola": KULLANICILAR[kullanici]})
            assert r.status_code == 200, r.text
        istemciler.append(c)
        return c
    yield _giris
    for c in istemciler:
        c.close()
