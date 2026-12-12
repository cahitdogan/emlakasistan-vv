"""FastAPI bağımlılıkları: veritabanı oturumu, saat ve panel yetkilendirmesi (NFR-03)."""
from collections.abc import Iterator

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from ..clock import Clock
from ..models import Danisman
from ..services import YetkiYok
from ..services.auth import oturum_kullanicisi


class GirisGerekli(Exception):
    """Giriş yapılmamış: API'de 401, sayfalarda giriş sayfasına yönlendirme."""


def get_session(request: Request) -> Iterator[Session]:
    session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()


def get_clock(request: Request) -> Clock:
    return request.app.state.clock


def aktif_kullanici(request: Request, session: Session = Depends(get_session),
                    clock: Clock = Depends(get_clock)) -> Danisman | None:
    return oturum_kullanicisi(session, request.session.get("token"), clock.now())


def giris_gerekli(kullanici: Danisman | None = Depends(aktif_kullanici)) -> Danisman:
    if kullanici is None:
        raise GirisGerekli
    return kullanici


def yonetici_gerekli(kullanici: Danisman = Depends(giris_gerekli)) -> Danisman:
    if kullanici.rol != "yonetici":
        raise YetkiYok
    return kullanici


def danismana_erisim(kullanici: Danisman, danisman_id: int) -> None:
    """Danışman yalnızca kendi kaydına, yönetici herkesinkine erişir."""
    if kullanici.rol != "yonetici" and kullanici.id != danisman_id:
        raise YetkiYok
