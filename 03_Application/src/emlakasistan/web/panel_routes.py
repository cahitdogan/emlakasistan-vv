"""Danışman ve yönetici paneli: JSON API (/api/panel/...) ve sayfalar (/panel/...) (FR-12, FR-13, FR-16, NFR-03)."""
import json
from datetime import date, time

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..clock import Clock
from ..models import Danisman, Gorusme, MusaitAralik, Randevu
from ..services import Bulunamadi, KuralIhlali, YetkiYok, aralik_service, auth, randevu_service
from .deps import danismana_erisim, get_clock, get_session, giris_gerekli, yonetici_gerekli

router = APIRouter()


def _templates():
    from .app import templates
    return templates


# ------------------------------------------------------------------ JSON gösterimleri

def randevu_json(r: Randevu) -> dict:
    return {"id": r.id, "ilan_no": r.ilan_no, "baslangic": r.baslangic.isoformat(timespec="minutes"),
            "durum": r.durum, "danisman_id": r.danisman_id, "danisman": r.danisman.ad,
            "musteri": r.musteri.ad, "telefon": r.musteri.telefon, "bulusma": r.ilan.bulusma}


def aralik_json(a: MusaitAralik) -> dict:
    return {"id": a.id, "danisman_id": a.danisman_id, "tarih": a.tarih.isoformat(),
            "baslangic": a.baslangic.strftime("%H:%M"), "bitis": a.bitis.strftime("%H:%M"), "ekleyen_id": a.ekleyen_id}


def devir_json(g: Gorusme, transkript: bool = False) -> dict:
    d = {"id": g.id, "durum": g.durum, "baslangic": g.baslangic.isoformat(timespec="minutes"),
         "neden": g.devir_nedeni, "ozet": json.loads(g.devir_ozeti or "{}"), "danisman_id": g.devir_danisman_id}
    if transkript:
        d["transkript"] = [{"konusan": t.konusan, "metin": t.metin, "zaman": t.zaman.isoformat(timespec="seconds")}
                           for t in g.turlar]
    return d


# ------------------------------------------------------------------ yardımcılar

def _randevu_erisimi(session: Session, kullanici: Danisman, randevu_id: int) -> Randevu:
    r = randevu_service.getir(session, randevu_id)
    danismana_erisim(kullanici, r.danisman_id)
    return r


def _devir_erisimi(session: Session, kullanici: Danisman, gorusme_id: str) -> Gorusme:
    g = session.get(Gorusme, gorusme_id)
    if g is None or g.devir_danisman_id is None:
        raise Bulunamadi("DEVIR_YOK", "Devir kaydı bulunamadı.")
    danismana_erisim(kullanici, g.devir_danisman_id)
    return g


def devirler(session: Session, danisman_id: int) -> list[Gorusme]:
    q = select(Gorusme).where(Gorusme.devir_danisman_id == danisman_id).order_by(Gorusme.baslangic.desc())
    return list(session.scalars(q))


def devri_kapat(session: Session, g: Gorusme) -> None:
    if g.durum != "Devredildi":
        raise KuralIhlali("DURUM", f"'{g.durum}' durumundaki görüşme kapatılamaz.")
    g.durum = "Kapandı"
    session.commit()


# ------------------------------------------------------------------ API: giriş

class GirisIstegi(BaseModel):
    kullanici_adi: str
    parola: str


@router.post("/api/panel/giris")
def api_giris(istek: GirisIstegi, request: Request, session: Session = Depends(get_session),
              clock: Clock = Depends(get_clock)):
    kullanici = auth.giris(session, istek.kullanici_adi, istek.parola)
    if kullanici is None:
        raise KuralIhlali("GIRIS", "Kullanıcı adı veya parola hatalı.")
    request.session["token"] = auth.oturum_ac(session, kullanici, clock.now())
    return {"id": kullanici.id, "ad": kullanici.ad, "rol": kullanici.rol}


@router.post("/api/panel/cikis")
def api_cikis(request: Request, session: Session = Depends(get_session)):
    auth.oturum_kapat(session, request.session.pop("token", None))
    return {"tamam": True}


# ------------------------------------------------------------------ API: randevular ve devirler (FR-12, FR-16)

@router.get("/api/panel/randevular")
def api_randevular(kullanici: Danisman = Depends(giris_gerekli), session: Session = Depends(get_session),
                   clock: Clock = Depends(get_clock)):
    return [randevu_json(r) for r in randevu_service.panel_randevulari(session, clock, kullanici.id)]


@router.get("/api/panel/randevular/{randevu_id}")
def api_randevu(randevu_id: int, kullanici: Danisman = Depends(giris_gerekli), session: Session = Depends(get_session)):
    return randevu_json(_randevu_erisimi(session, kullanici, randevu_id))


@router.get("/api/panel/devirler")
def api_devirler(kullanici: Danisman = Depends(giris_gerekli), session: Session = Depends(get_session)):
    return [devir_json(g) for g in devirler(session, kullanici.id)]


@router.get("/api/panel/devirler/{gorusme_id}")
def api_devir(gorusme_id: str, kullanici: Danisman = Depends(giris_gerekli), session: Session = Depends(get_session)):
    return devir_json(_devir_erisimi(session, kullanici, gorusme_id), transkript=True)


@router.post("/api/panel/devirler/{gorusme_id}/kapat")
def api_devir_kapat(gorusme_id: str, kullanici: Danisman = Depends(giris_gerekli),
                    session: Session = Depends(get_session)):
    g = _devir_erisimi(session, kullanici, gorusme_id)
    devri_kapat(session, g)
    return devir_json(g)


@router.get("/api/panel/yonetici/randevular")
def api_tum_randevular(_y: Danisman = Depends(yonetici_gerekli), session: Session = Depends(get_session),
                       clock: Clock = Depends(get_clock)):
    return [randevu_json(r) for r in randevu_service.panel_randevulari(session, clock)]


@router.get("/api/panel/yonetici/danismanlar")
def api_danismanlar(_y: Danisman = Depends(yonetici_gerekli), session: Session = Depends(get_session)):
    return [{"id": d.id, "kod": d.kod, "ad": d.ad} for d in session.scalars(
        select(Danisman).where(Danisman.rol == "danisman").order_by(Danisman.kod))]


# ------------------------------------------------------------------ API: müsait aralıklar (FR-13, FR-16, BR-06)

class AralikIstegi(BaseModel):
    tarih: date
    baslangic: time
    bitis: time
    danisman_id: int | None = None


@router.get("/api/panel/araliklar")
def api_araliklar(danisman_id: int | None = None, kullanici: Danisman = Depends(giris_gerekli),
                  session: Session = Depends(get_session), clock: Clock = Depends(get_clock)):
    hedef = danisman_id or kullanici.id
    danismana_erisim(kullanici, hedef)
    return [aralik_json(a) for a in aralik_service.pencere_araliklari(session, hedef, clock)]


@router.post("/api/panel/araliklar", status_code=201)
def api_aralik_ekle(istek: AralikIstegi, kullanici: Danisman = Depends(giris_gerekli),
                    session: Session = Depends(get_session), clock: Clock = Depends(get_clock)):
    hedef = istek.danisman_id or kullanici.id
    danismana_erisim(kullanici, hedef)
    return aralik_json(aralik_service.ekle(session, clock, danisman_id=hedef, tarih=istek.tarih,
                                           baslangic=istek.baslangic, bitis=istek.bitis, ekleyen_id=kullanici.id))


@router.delete("/api/panel/araliklar/{aralik_id}")
def api_aralik_sil(aralik_id: int, kullanici: Danisman = Depends(giris_gerekli),
                   session: Session = Depends(get_session), clock: Clock = Depends(get_clock)):
    danismana_erisim(kullanici, aralik_service.getir(session, aralik_id).danisman_id)
    aralik_service.sil(session, clock, aralik_id)
    return {"tamam": True}


# ------------------------------------------------------------------ sayfalar

def _sayfa(request: Request, ad: str, **ctx) -> HTMLResponse:
    return _templates().TemplateResponse(request, f"panel/{ad}.html", ctx)


def _yetki_yok_sayfasi(request: Request, kullanici: Danisman,
                       mesaj: str = "Bu kayda erişim yetkiniz yok.") -> HTMLResponse:
    """Panel sayfalarında (GET ve form POST) yetki hatası JSON yerine HTML hata sayfasıyla gösterilir."""
    return _templates().TemplateResponse(request, "panel/hata.html", {"kullanici": kullanici, "mesaj": mesaj},
                                         status_code=403)


@router.get("/panel/giris", response_class=HTMLResponse)
def sayfa_giris(request: Request):
    return _sayfa(request, "giris", hata=None)


@router.post("/panel/giris", response_class=HTMLResponse)
def sayfa_giris_post(request: Request, kullanici_adi: str = Form(...), parola: str = Form(...),
                     session: Session = Depends(get_session), clock: Clock = Depends(get_clock)):
    kullanici = auth.giris(session, kullanici_adi, parola)
    if kullanici is None:
        return _templates().TemplateResponse(request, "panel/giris.html",
                                             {"hata": "Kullanıcı adı veya parola hatalı."}, status_code=401)
    request.session["token"] = auth.oturum_ac(session, kullanici, clock.now())
    hedef = "/panel/yonetici/randevular" if kullanici.rol == "yonetici" else "/panel/randevular"
    return RedirectResponse(hedef, status_code=303)


@router.post("/panel/cikis")
def sayfa_cikis(request: Request, session: Session = Depends(get_session)):
    auth.oturum_kapat(session, request.session.pop("token", None))
    return RedirectResponse("/panel/giris", status_code=303)


@router.get("/panel", include_in_schema=False)
def sayfa_kok(kullanici: Danisman = Depends(giris_gerekli)):
    return RedirectResponse("/panel/yonetici/randevular" if kullanici.rol == "yonetici" else "/panel/randevular",
                            status_code=303)


@router.get("/panel/randevular", response_class=HTMLResponse)
def sayfa_randevular(request: Request, kullanici: Danisman = Depends(giris_gerekli),
                     session: Session = Depends(get_session), clock: Clock = Depends(get_clock)):
    return _sayfa(request, "randevular", kullanici=kullanici, baslik="Randevularım",
                  randevular=randevu_service.panel_randevulari(session, clock, kullanici.id), danisman_sutunu=False)


@router.get("/panel/randevular/{randevu_id}", response_class=HTMLResponse)
def sayfa_randevu(request: Request, randevu_id: int, kullanici: Danisman = Depends(giris_gerekli),
                  session: Session = Depends(get_session)):
    try:
        r = _randevu_erisimi(session, kullanici, randevu_id)
    except YetkiYok:
        return _yetki_yok_sayfasi(request, kullanici)
    return _sayfa(request, "randevu", kullanici=kullanici, r=r)


@router.get("/panel/devirler", response_class=HTMLResponse)
def sayfa_devirler(request: Request, kullanici: Danisman = Depends(giris_gerekli),
                   session: Session = Depends(get_session)):
    return _sayfa(request, "devirler", kullanici=kullanici,
                  devirler=[devir_json(g) for g in devirler(session, kullanici.id)])


@router.get("/panel/devirler/{gorusme_id}", response_class=HTMLResponse)
def sayfa_devir(request: Request, gorusme_id: str, kullanici: Danisman = Depends(giris_gerekli),
                session: Session = Depends(get_session)):
    try:
        g = _devir_erisimi(session, kullanici, gorusme_id)
    except YetkiYok:
        return _yetki_yok_sayfasi(request, kullanici)
    return _sayfa(request, "devir", kullanici=kullanici, d=devir_json(g, transkript=True))


@router.post("/panel/devirler/{gorusme_id}/kapat")
def sayfa_devir_kapat(request: Request, gorusme_id: str, kullanici: Danisman = Depends(giris_gerekli),
                      session: Session = Depends(get_session)):
    try:
        g = _devir_erisimi(session, kullanici, gorusme_id)
    except YetkiYok:
        return _yetki_yok_sayfasi(request, kullanici)
    devri_kapat(session, g)
    return RedirectResponse(f"/panel/devirler/{gorusme_id}", status_code=303)


def _musaitlik_sayfasi(request, kullanici, session, clock, danisman_id, hata=None, durum=200):
    hedef = session.get(Danisman, danisman_id)
    if hedef is None:
        raise Bulunamadi("DANISMAN_YOK", "Danışman bulunamadı.")
    bugun = clock.now().date()
    araliklar = aralik_service.pencere_araliklari(session, danisman_id, clock)
    gunler = [(bugun.fromordinal(bugun.toordinal() + i),
               [a for a in araliklar if a.tarih.toordinal() == bugun.toordinal() + i]) for i in range(15)]
    saatler = [f"{h:02d}:{m:02d}" for h in range(8, 22) for m in (0, 30) if (h, m) <= (21, 0)]
    return _templates().TemplateResponse(request, "panel/musaitlik.html", {
        "kullanici": kullanici, "hedef": hedef, "gunler": gunler, "hata": hata,
        "baslangiclar": [s for s in saatler if s <= "20:00"], "bitisler": [s for s in saatler if s >= "09:00"],
    }, status_code=durum)


@router.get("/panel/musaitlik", response_class=HTMLResponse)
def sayfa_musaitlik(request: Request, danisman_id: int | None = None, kullanici: Danisman = Depends(giris_gerekli),
                    session: Session = Depends(get_session), clock: Clock = Depends(get_clock)):
    hedef = danisman_id or kullanici.id
    try:
        danismana_erisim(kullanici, hedef)
    except YetkiYok:
        return _yetki_yok_sayfasi(request, kullanici, "Bu sayfaya erişim yetkiniz yok.")
    return _musaitlik_sayfasi(request, kullanici, session, clock, hedef)


@router.post("/panel/musaitlik", response_class=HTMLResponse)
def sayfa_musaitlik_ekle(request: Request, danisman_id: int = Form(...), tarih: date = Form(...),
                         baslangic: time = Form(...), bitis: time = Form(...),
                         kullanici: Danisman = Depends(giris_gerekli), session: Session = Depends(get_session),
                         clock: Clock = Depends(get_clock)):
    try:
        danismana_erisim(kullanici, danisman_id)
    except YetkiYok:
        return _yetki_yok_sayfasi(request, kullanici, "Bu sayfaya erişim yetkiniz yok.")
    try:
        aralik_service.ekle(session, clock, danisman_id=danisman_id, tarih=tarih, baslangic=baslangic, bitis=bitis,
                            ekleyen_id=kullanici.id)
    except KuralIhlali as e:
        return _musaitlik_sayfasi(request, kullanici, session, clock, danisman_id, hata=e.mesaj, durum=409)
    return RedirectResponse(f"/panel/musaitlik?danisman_id={danisman_id}", status_code=303)


@router.post("/panel/musaitlik/{aralik_id}/sil", response_class=HTMLResponse)
def sayfa_musaitlik_sil(request: Request, aralik_id: int, kullanici: Danisman = Depends(giris_gerekli),
                        session: Session = Depends(get_session), clock: Clock = Depends(get_clock)):
    danisman_id = aralik_service.getir(session, aralik_id).danisman_id
    try:
        danismana_erisim(kullanici, danisman_id)
    except YetkiYok:
        return _yetki_yok_sayfasi(request, kullanici, "Bu sayfaya erişim yetkiniz yok.")
    try:
        aralik_service.sil(session, clock, aralik_id)
    except KuralIhlali as e:
        return _musaitlik_sayfasi(request, kullanici, session, clock, danisman_id, hata=e.mesaj, durum=409)
    return RedirectResponse(f"/panel/musaitlik?danisman_id={danisman_id}", status_code=303)


@router.get("/panel/yonetici/randevular", response_class=HTMLResponse)
def sayfa_tum_randevular(request: Request, kullanici: Danisman = Depends(giris_gerekli),
                         session: Session = Depends(get_session), clock: Clock = Depends(get_clock)):
    if kullanici.rol != "yonetici":
        return _yetki_yok_sayfasi(request, kullanici, "Bu sayfaya erişim yetkiniz yok.")
    danismanlar = list(session.scalars(select(Danisman).where(Danisman.rol == "danisman").order_by(Danisman.kod)))
    return _sayfa(request, "randevular", kullanici=kullanici, baslik="Bütün randevular",
                  randevular=randevu_service.panel_randevulari(session, clock), danisman_sutunu=True,
                  danismanlar=danismanlar)
