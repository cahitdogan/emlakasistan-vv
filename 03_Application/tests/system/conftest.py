"""Sistem testleri: çalışan sunucu (uvicorn) + gerçek tarayıcı (Playwright Chromium).

Çalıştırma: pytest tests/system   (varsayılan `pytest` bu klasörü çalıştırmaz; tarayıcı kurulumu gerekir)
Her test kendi veritabanıyla başlar; veri `seed --uat` ile çalıştırıldığı ana göre üretilir. Dış servis yok.
"""
import socket
import threading
import time

import pytest
import uvicorn
from sqlalchemy.orm import Session

from emlakasistan.config import Settings
from emlakasistan.db import make_engine
from emlakasistan.seed import yukle
from emlakasistan.web.app import create_app
from tests.yardimci import KULLANICILAR, PAROLALAR


def _bos_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def sistem_db(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'sistem.db'}")
    yukle(engine, uat=True, parolalar=PAROLALAR)
    yield engine
    engine.dispose()


@pytest.fixture
def sistem_session(sistem_db):
    with Session(sistem_db) as s:
        yield s


@pytest.fixture
def sunucu(sistem_db) -> str:
    app = create_app(Settings(database_url=str(sistem_db.url), secret_key="sistem-testi", services="fake"))
    port = _bos_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    t.join(timeout=5)


@pytest.fixture
def panel_girisi(sunucu):
    def _giris(page, kullanici: str):
        page.goto(f"{sunucu}/panel/giris")
        page.get_by_label("Kullanıcı adı").fill(kullanici)
        page.get_by_label("Parola").fill(KULLANICILAR[kullanici])
        page.get_by_role("button", name="Giriş yap").click()
        page.wait_for_load_state()
    return _giris
