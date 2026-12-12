"""Müşteri görüşme ekranı ve asistan API'si. Ses uç noktası sesi metne çevirip metin uç noktasıyla aynı sohbet
servisini çağırır (SRS 2.4, 6.2). Hiçbir dış servis hatası 5xx ile bitmez (NFR-07)."""
import logging
import time

from fastapi import APIRouter, Depends, File, Request, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..adapters import b64, wav_suresi
from ..adapters.stt import STTHatasi
from ..chat import templates_tr as T
from ..chat.conversation import Asistan, TurSonucu
from ..clock import Clock
from ..domain.validation import SES_MAX_SN, GirdiHatasi, metin_dogrula, ses_dogrula
from .deps import get_clock, get_session

router = APIRouter()
log = logging.getLogger("emlakasistan.ses")
SES_MAX_BAYT = 4 * 1024 * 1024  # 60 sn 16 kHz mono 16 bit ≈ 1,9 MB


def asistan(request: Request, session: Session = Depends(get_session), clock: Clock = Depends(get_clock)) -> Asistan:
    return Asistan(session, clock, request.app.state.adapters, request.app.state.settings)


def _json(gorusme_id: str, s: TurSonucu) -> dict:
    return {"gorusme_id": gorusme_id, "cevap": s.cevap, "durum": s.durum, "kartlar": s.kartlar,
            "taninan": s.taninan, "ses": b64(s.ses)}


class MetinIstegi(BaseModel):
    metin: str


@router.get("/", response_class=HTMLResponse)
def gorusme_sayfasi(request: Request):
    from .app import templates
    return templates.TemplateResponse(request, "gorusme.html", {"ofis": request.app.state.settings.office_name})


@router.get("/kvkk", response_class=HTMLResponse)
def kvkk_sayfasi(request: Request):
    from .app import templates
    return templates.TemplateResponse(request, "kvkk.html", {"ofis": request.app.state.settings.office_name})


@router.post("/api/gorusme")
def gorusme_baslat(a: Asistan = Depends(asistan)):
    gorusme_id, s = a.baslat()
    return _json(gorusme_id, s)


@router.post("/api/gorusme/{gorusme_id}/metin")
def metin_turu(gorusme_id: str, istek: MetinIstegi, a: Asistan = Depends(asistan)):
    metin = metin_dogrula(istek.metin)
    return _json(gorusme_id, a.tur(gorusme_id, metin))


@router.post("/api/gorusme/{gorusme_id}/ses")
def ses_turu(gorusme_id: str, ses: UploadFile = File(...), a: Asistan = Depends(asistan)):
    # Eş zamanlı (sync) uç nokta: STT/LLM çağrıları olay döngüsünü bloklamaz, iş parçacığı havuzunda çalışır.
    a.getir(gorusme_id)
    veri = ses.file.read(SES_MAX_BAYT + 1)
    try:
        if len(veri) > SES_MAX_BAYT:
            raise GirdiHatasi("ses", f"Ses kaydı en fazla {SES_MAX_SN:.0f} saniye olabilir.")
        try:
            ses_dogrula(wav_suresi(veri))
        except ValueError as e:
            if isinstance(e, GirdiHatasi):
                raise
            raise GirdiHatasi("ses", "Ses dosyası okunamadı; WAV biçiminde olmalı.") from e
    except GirdiHatasi:
        a.basarisiz_tur(gorusme_id)  # Y-15: ekran bunu "tekrar söyler misiniz" olarak gösterir
        raise
    baslangic = time.perf_counter()
    try:
        tanima = a.adapters.stt.tani(veri)
    except STTHatasi as e:  # NFR-07
        log.warning("STT hatası: %s", e)
        return _json(gorusme_id, TurSonucu(cevap=T.TEKNIK_SORUN, durum=a.getir(gorusme_id).durum))
    stt_ms = (time.perf_counter() - baslangic) * 1000
    s = a.tur(gorusme_id, tanima.metin, guven=tanima.guven)
    s.taninan = tanima.metin
    s.sureler["stt"] = round(stt_ms, 1)
    # NFR-02 / TC-N-02: susma sonu (istek gelişi) ile sesli cevabın hazır olması arasındaki bileşen süreleri
    log.info("SURE gorusme=%s stt_ms=%.0f llm_ms=%.0f tts_ms=%.0f toplam_ms=%.0f", gorusme_id, s.sureler["stt"],
             s.sureler.get("llm", 0), s.sureler.get("tts", 0), (time.perf_counter() - baslangic) * 1000)
    return _json(gorusme_id, s)


@router.post("/api/gorusme/{gorusme_id}/kapat")
def gorusme_kapat(gorusme_id: str, a: Asistan = Depends(asistan)):
    g = a.kapat(gorusme_id)
    return {"gorusme_id": g.id, "durum": g.durum}


@router.get("/api/gorusme/{gorusme_id}")
def gorusme_getir(gorusme_id: str, a: Asistan = Depends(asistan)):
    g = a.getir(gorusme_id)
    return {"gorusme_id": g.id, "durum": g.durum,
            "transkript": [{"konusan": t.konusan, "metin": t.metin} for t in g.turlar]}
