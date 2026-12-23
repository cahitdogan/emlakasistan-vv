"""Uygulama fabrikası. Saat, veritabanı ve dış servisler parametreyle verilebilir; testler sahtelerini geçirir."""
import logging
import secrets
import threading
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from ..clock import Clock, SystemClock
from ..config import Settings
from ..db import create_schema, make_engine, make_session_factory
from ..domain.validation import GirdiHatasi
from ..services import Bulunamadi, KuralIhlali, YetkiYok
from .deps import GirisGerekli

log = logging.getLogger("emlakasistan")
WEB = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=WEB / "templates")


def _api_mi(request: Request) -> bool:
    return request.url.path.startswith("/api/")


def _hata_yanitlari(app: FastAPI) -> None:
    """SRS 6.4: kullanıcıya anlaşılır mesaj ve kural kodu; ayrıntı yalnızca sunucu günlüğüne."""

    @app.exception_handler(GirdiHatasi)
    async def _girdi(_r: Request, e: GirdiHatasi):
        return JSONResponse({"kod": "GIRDI", "alan": e.alan, "mesaj": e.mesaj}, status_code=422)

    @app.exception_handler(RequestValidationError)
    async def _dogrulama(_r: Request, e: RequestValidationError):
        alanlar = [".".join(str(p) for p in err.get("loc", [])[1:]) for err in e.errors()]
        return JSONResponse({"kod": "GIRDI", "alan": ", ".join(alanlar),
                             "mesaj": "Gönderilen bilgilerden bazıları eksik veya geçersiz: " + ", ".join(alanlar)},
                            status_code=422)

    @app.exception_handler(KuralIhlali)
    async def _kural(_r: Request, e: KuralIhlali):
        return JSONResponse({"kod": e.kod, "mesaj": e.mesaj}, status_code=409)

    @app.exception_handler(Bulunamadi)
    async def _yok(_r: Request, e: Bulunamadi):
        return JSONResponse({"kod": e.kod, "mesaj": e.mesaj}, status_code=404)

    @app.exception_handler(YetkiYok)
    async def _yetki(_r: Request, _e: YetkiYok):
        return JSONResponse({"kod": "YETKI", "mesaj": "Bu kayda erişim yetkiniz yok."}, status_code=403)

    @app.exception_handler(GirisGerekli)
    async def _giris(request: Request, _e: GirisGerekli):
        if _api_mi(request):
            return JSONResponse({"kod": "GIRIS", "mesaj": "Önce giriş yapmalısınız."}, status_code=401)
        return RedirectResponse("/panel/giris", status_code=303)

    @app.exception_handler(Exception)
    async def _beklenmeyen(request: Request, e: Exception):
        log.exception("Beklenmeyen hata: %s %s", request.method, request.url.path, exc_info=e)
        return JSONResponse({"kod": "SUNUCU", "mesaj": "Beklenmeyen bir hata oluştu. Lütfen tekrar deneyin."},
                            status_code=500)


def create_app(settings: Settings | None = None, *, clock: Clock | None = None, adapters=None) -> FastAPI:
    settings = settings or Settings()
    engine = make_engine(settings.database_url)
    create_schema(engine)

    app = FastAPI(title="EmlakAsistan", docs_url=None, redoc_url=None)
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = make_session_factory(engine)
    app.state.clock = clock or SystemClock()
    if adapters is None:
        from ..adapters import build_adapters
        adapters = build_adapters(settings)
        if settings.services != "fake":  # pragma: gercek-servis
            from ..chat import templates_tr as T
            threading.Thread(target=adapters.tts.isit, daemon=True, args=([
                T.karsilama(settings.office_name), T.ANLASILAMADI, T.TEKNIK_SORUN, *T.DUSUNME_SESLERI],)).start()
    app.state.adapters = adapters

    app.add_middleware(SessionMiddleware, secret_key=settings.secret_key or secrets.token_hex(32),
                       session_cookie="ea_oturum", same_site="strict", https_only=settings.secure_cookies)
    app.mount("/static", StaticFiles(directory=WEB / "static"), name="static")
    _hata_yanitlari(app)

    from . import chat_routes, ilan_routes, panel_routes
    app.include_router(panel_routes.router)
    app.include_router(ilan_routes.router)
    app.include_router(chat_routes.router)
    return app
