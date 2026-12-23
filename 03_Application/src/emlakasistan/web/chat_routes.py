"""Müşteri görüşme ekranı ve asistan API'si. Ses uç noktası sesi metne çevirip metin uç noktasıyla aynı sohbet
servisini çağırır (SRS 2.4, 6.2). Hiçbir dış servis hatası 5xx ile bitmez (NFR-07)."""
import logging
import time
from itertools import chain

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..adapters import b64, wav_suresi
from ..adapters.stt import STTHatasi
from ..adapters.tts import SESLER, ButunSes, okunus
from ..adapters.yedek import KALAN
from ..chat.conversation import Asistan, TurSonucu
from ..chat.kanit import kanitlar
from ..chat.normalize import stt_guveni, stt_temizle, yanki_mi
from ..chat.templates_tr import DUSUNME_SESLERI
from ..chat.tools import kart
from ..clock import Clock
from ..domain.validation import SES_MAX_SN, GirdiHatasi, metin_dogrula, ses_dogrula
from ..models import Ilan
from .deps import get_clock, get_session

router = APIRouter()
log = logging.getLogger("emlakasistan.ses")
TEMALAR = {"vitrin": "Vitrin", "gol": "Göl Penceresi", "afis": "Balkon Afişi"}
SES_MAX_BAYT = 4 * 1024 * 1024  # 60 sn 16 kHz mono 16 bit ≈ 1,9 MB


def asistan(request: Request, session: Session = Depends(get_session), clock: Clock = Depends(get_clock)) -> Asistan:
    # ?akis=1: cevap metni hemen döner, ses /son-ses uç noktasından üretilirken çalınır (NFR-02)
    # ?zeka=gemini: ses ayarlarındaki seçim; Gemini kurulu değilse normal sıra geçerlidir
    adapters = request.app.state.adapters
    if request.query_params.get("zeka") == "gemini":
        adapters = adapters.gemini_once or adapters
    return Asistan(session, clock, adapters, request.app.state.settings,
                   sesli=request.query_params.get("akis") != "1")


def _json(gorusme_id: str, s: TurSonucu) -> dict:
    return {"gorusme_id": gorusme_id, "cevap": s.cevap, "durum": s.durum, "kartlar": s.kartlar,
            "kanit": kanitlar(s.cevap, s.kartlar), "okunus_boyu": len(okunus(s.cevap)),
            "taninan": s.taninan, "ses": b64(s.ses)}


class MetinIstegi(BaseModel):
    metin: str


@router.get("/", response_class=HTMLResponse)
def ana_sayfa(request: Request, tema: str = "", session: Session = Depends(get_session)):
    """İlan sayfası; kaydırınca sesli görüşme bölümü gelir. ?tema= tasarım karşılaştırması içindir."""
    from .app import templates
    ilanlar = session.scalars(select(Ilan).where(Ilan.durum == "aktif")).all()
    ilanlar = sorted(ilanlar, key=lambda i: (i.bina_yasi is None, i.bina_yasi or 0, i.ilan_no))  # yeni binalar önce
    return templates.TemplateResponse(request, "gorusme.html", {
        "ofis": request.app.state.settings.office_name, "kartlar": [kart(i) for i in ilanlar], "temalar": TEMALAR,
        "tema": tema if tema in TEMALAR else "vitrin", "tema_secimi": tema in TEMALAR})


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
def ses_turu(gorusme_id: str, ses: UploadFile = File(...), kesme: bool = Form(False), a: Asistan = Depends(asistan)):
    # Eş zamanlı (sync) uç nokta: STT/LLM çağrıları olay döngüsünü bloklamaz, iş parçacığı havuzunda çalışır.
    g = a.getir(gorusme_id)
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
        return _json(gorusme_id, a.teknik_sorun_turu(gorusme_id))
    stt_ms = (time.perf_counter() - baslangic) * 1000
    metin = stt_temizle(tanima.metin)
    if kesme and (not metin or any(yanki_mi(metin, m) for m in (_son_cevap(g), *DUSUNME_SESLERI))):
        return {"yok_say": True}  # gürültü veya asistanın hoparlörden duyulan kendi sesi: ekran okumayı sürdürür
    s = a.tur(gorusme_id, metin, guven=stt_guveni(metin, tanima.guven, a.settings.stt_min_confidence))
    s.taninan = metin
    s.sureler["stt"] = round(stt_ms, 1)
    # NFR-02 / TC-N-02: susma sonu (istek gelişi) ile sesli cevabın hazır olması arasındaki bileşen süreleri
    log.info("SURE gorusme=%s guven=%.2f stt_ms=%.0f llm_ms=%.0f tts_ms=%.0f toplam_ms=%.0f",
             gorusme_id, tanima.guven, s.sureler["stt"],
             s.sureler.get("llm", 0), s.sureler.get("tts", 0), (time.perf_counter() - baslangic) * 1000)
    return _json(gorusme_id, s)


def _son_cevap(g) -> str:
    return next((t.metin for t in reversed(g.turlar) if t.konusan == "asistan"), "")


@router.get("/api/gorusme/{gorusme_id}/son-ses")
def son_ses(gorusme_id: str, ses: str = "", hiz: float = 1.0, a: Asistan = Depends(asistan)):
    """Asistanın son cevabını üretildikçe akıtır. Yalnızca kayıtlı cevap okunur; dışarıdan metin kabul edilmez."""
    return _ses_akisi(a.adapters.tts, _son_cevap(a.getir(gorusme_id)), ses, hiz)


def _ses_akisi(tts, metin: str, ses: str, hiz: float):
    baslangic = time.perf_counter()
    parcalar = tts.akis(metin, ses=ses, hiz=hiz)
    try:
        ilk = next(parcalar)
    except Exception as e:  # NFR-07: ekran tarayıcı sesine veya yalnız yazıya düşer
        log.warning("TTS hatası: %s", e)
        return JSONResponse({"kod": "SES_YOK", "mesaj": "Ses üretilemedi."}, status_code=503)
    log.info("SES ses=%s ilk_parca_ms=%.0f", ses or "varsayılan", (time.perf_counter() - baslangic) * 1000)
    basliklar = {"Cache-Control": "no-store"}
    tur = "audio/wav" if ilk[:4] == b"RIFF" else "audio/mpeg"
    if isinstance(ilk, ButunSes):
        return Response(bytes(ilk), media_type=tur, headers=basliklar)
    return StreamingResponse(chain([ilk], parcalar), media_type=tur, headers=basliklar)


SES_ORNEGI = "Merhaba! Çünür'deki daire 3+1, 125 metrekare ve fiyatı 3.200.000 TL. Görmek ister misiniz?"


@router.get("/api/sesler")
def sesler(request: Request):
    """Ses ayarları panelindeki seçenekler."""
    return {"varsayilan": request.app.state.settings.voice, "kalan": KALAN,
            "dusunme_sesi": len(DUSUNME_SESLERI),
            "gemini": request.app.state.adapters.gemini_once is not None,
            "sesler": [{"id": k, "ad": s.ad, "cinsiyet": s.cinsiyet, "yerel": s.motor == "yerel"}
                       for k, s in SESLER.items()]}


@router.get("/api/dusunme-sesi/{sira}")
def dusunme_sesi(request: Request, sira: int, ses: str = "", hiz: float = 1.0):
    """Ekran bunları görüşme başlarken indirir; bekleme anında sunucuya gidilmez."""
    if not 0 <= sira < len(DUSUNME_SESLERI):
        return JSONResponse({"kod": "SES_YOK", "mesaj": "Böyle bir ses yok."}, status_code=404)
    try:
        veri = request.app.state.adapters.tts.sentezle(DUSUNME_SESLERI[sira], ses, hiz)
    except Exception as e:  # NFR-07: bu ses olmadan da görüşme sürer
        log.warning("Düşünme sesi: %s", e)
        return JSONResponse({"kod": "SES_YOK", "mesaj": "Ses üretilemedi."}, status_code=503)
    return Response(veri, media_type="audio/wav" if veri[:4] == b"RIFF" else "audio/mpeg",
                    headers={"Cache-Control": "no-store"})


@router.get("/api/ses-ornek")
def ses_ornek(request: Request, ses: str = "", hiz: float = 1.0):
    return _ses_akisi(request.app.state.adapters.tts, SES_ORNEGI, ses, hiz)


@router.post("/api/gorusme/{gorusme_id}/kapat")
def gorusme_kapat(gorusme_id: str, a: Asistan = Depends(asistan)):
    g = a.kapat(gorusme_id)
    return {"gorusme_id": g.id, "durum": g.durum}


@router.get("/api/gorusme/{gorusme_id}")
def gorusme_getir(gorusme_id: str, a: Asistan = Depends(asistan)):
    g = a.getir(gorusme_id)
    return {"gorusme_id": g.id, "durum": g.durum,
            "transkript": [{"konusan": t.konusan, "metin": t.metin} for t in g.turlar]}
