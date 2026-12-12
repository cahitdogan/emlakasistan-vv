"""Test verisini veritabanına yükler (STP 8, Technical_Decisions 4.5).

Kullanım:
    python -m emlakasistan.seed                 # ortak veri: 50 ilan, D-1, D-2, yönetici
    python -m emlakasistan.seed --uat           # + çalıştırıldığı ana göre müsait aralıklar ve UAT randevuları
    python -m emlakasistan.seed --uat --ac-03-3 # + 3 aktif randevulu numara (AC-03.3)
    python -m emlakasistan.seed --perf          # + NFR-01 için 200 randevu

Parolalar depoda yoktur: SEED_D1_PAROLA, SEED_D2_PAROLA, SEED_YONETICI_PAROLA ortam değişkenlerinden okunur.
UAT randevuları (ör. 1 saat sonrasına) kural kontrolünden geçmeden doğrudan yazılır; API'den alınamazlar (BR-02 c).
"""
import argparse
import json
import os
import random
import sys
from datetime import datetime, time, timedelta
from pathlib import Path

from sqlalchemy import Engine, delete
from sqlalchemy.orm import Session

from .clock import SystemClock
from .config import Settings, load_dotenv
from .db import Base, create_schema, make_engine
from .domain.rules import AKTIF, dilimler
from .models import Danisman, Ilan, MusaitAralik, Musteri, Randevu, RandevuDilimi
from .services.auth import parola_ozeti

VARSAYILAN_VERI = Path(__file__).resolve().parents[3] / "02_Test_Planning" / "Test_Data" / "seed_ortak.json"


def temizle(engine: Engine) -> None:
    with Session(engine) as s:
        for tablo in reversed(Base.metadata.sorted_tables):
            s.execute(delete(tablo))
        s.commit()


def ortak_veri(session: Session, veri: dict, parolalar: dict[str, str]) -> dict[str, Danisman]:
    danismanlar = {}
    for d in veri["danismanlar"]:
        parola = parolalar.get(d["parola_env"]) or os.environ.get(d["parola_env"])
        if not parola:
            sys.exit(f"{d['parola_env']} ortam değişkeni tanımlı değil (.env.example dosyasına bakın).")
        kayit = Danisman(kod=d["kod"], ad=d["ad"], kullanici_adi=d["kullanici_adi"], rol=d["rol"],
                         varsayilan=d["varsayilan"], parola_ozeti=parola_ozeti(parola))
        session.add(kayit)
        danismanlar[d["kod"]] = kayit
    session.flush()
    alanlar = {c.name for c in Ilan.__table__.columns} - {"danisman_id"}
    for i in veri["ilanlar"]:
        session.add(Ilan(danisman_id=danismanlar[i["danisman"]].id, **{k: v for k, v in i.items() if k in alanlar}))
    session.flush()
    return danismanlar


def _yarim_saate_yuvarla(t: datetime) -> datetime:
    t = t.replace(second=0, microsecond=0)
    return t + timedelta(minutes=(30 - t.minute % 30) % 30)


def randevu_yaz(session: Session, *, ilan: Ilan, baslangic: datetime, ad: str, telefon: str,
                simdi: datetime) -> Randevu:
    musteri = session.query(Musteri).filter_by(telefon=telefon).one_or_none() or Musteri(ad=ad, telefon=telefon,
                                                                                         kvkk_zamani=simdi)
    r = Randevu(ilan_no=ilan.ilan_no, danisman_id=ilan.danisman_id, musteri=musteri, baslangic=baslangic, durum=AKTIF,
                olusturulma=simdi)
    session.add(r)
    session.flush()
    for d in dilimler(baslangic):
        session.add(RandevuDilimi(danisman_id=r.danisman_id, dilim_baslangic=d, randevu_id=r.id))
    return r


def uat_verisi(session: Session, danismanlar: dict[str, Danisman], simdi: datetime, ac_03_3: bool) -> None:
    """User Stories ortak verisi: D-1 ve D-2 için önümüzdeki 14 günün Pzt-Cmt 09:00-18:00 aralıkları."""
    for kod in ("D-1", "D-2"):
        for gun in range(15):
            tarih = simdi.date() + timedelta(days=gun)
            if tarih.weekday() == 6 or (gun == 0 and simdi.time() >= time(18, 0)):
                continue
            session.add(MusaitAralik(danisman_id=danismanlar[kod].id, tarih=tarih, baslangic=time(9, 0),
                                     bitis=time(18, 0), ekleyen_id=danismanlar[kod].id, eklenme_zamani=simdi))
    ilan = {no: session.get(Ilan, no) for no in (1024, 1025)}
    # AC-05.1: 3 saat sonrasına, AC-05.2: 1 saat sonrasına (D-1); AC-05.4: başka numaraya kayıtlı (D-2).
    randevu_yaz(session, ilan=ilan[1024], baslangic=_yarim_saate_yuvarla(simdi + timedelta(hours=3)),
                ad="Ayşe Demir", telefon="05550000011", simdi=simdi)
    randevu_yaz(session, ilan=ilan[1024], baslangic=_yarim_saate_yuvarla(simdi + timedelta(minutes=60)),
                ad="Can Yıldız", telefon="05550000012", simdi=simdi)
    randevu_yaz(session, ilan=ilan[1025], baslangic=_yarim_saate_yuvarla(simdi + timedelta(days=2)),
                ad="Ali Veli", telefon="05321111111", simdi=simdi)
    if ac_03_3:
        for gun in (3, 4, 5):
            randevu_yaz(session, ilan=ilan[1025], baslangic=_yarim_saate_yuvarla(simdi + timedelta(days=gun)),
                        ad="Elif Şahin", telefon="05550000013", simdi=simdi)


def perf_verisi(session: Session, simdi: datetime, adet: int = 200) -> None:
    """NFR-01: 200 randevu. Rastgele ama tekrarlanabilir (sabit tohum); dilimler çakışmaz."""
    # Güvenlik amaçlı değil: tekrarlanabilir test verisi için sabit tohum.
    rnd = random.Random(1)  # noqa: S311 # nosec B311
    ilanlar = session.query(Ilan).filter_by(durum="aktif").all()
    dolu: set[tuple[int, datetime]] = set()
    while adet:
        ilan = rnd.choice(ilanlar)
        gun = simdi.date() + timedelta(days=rnd.randint(1, 14))
        t = datetime.combine(gun, time(rnd.randint(9, 16), rnd.choice([0, 30])))
        if any((ilan.danisman_id, d) in dolu for d in dilimler(t)):
            continue
        dolu.update((ilan.danisman_id, d) for d in dilimler(t))
        randevu_yaz(session, ilan=ilan, baslangic=t, ad="Perf Müşteri", telefon=f"0559{adet:07d}", simdi=simdi)
        adet -= 1


def yukle(engine: Engine, *, veri_yolu: Path = VARSAYILAN_VERI, uat: bool = False, perf: bool = False,
          ac_03_3: bool = False, simdi: datetime | None = None, parolalar: dict[str, str] | None = None) -> None:
    create_schema(engine)
    temizle(engine)
    simdi = simdi or SystemClock().now()
    with Session(engine) as s:
        danismanlar = ortak_veri(s, json.loads(veri_yolu.read_text(encoding="utf-8")), parolalar or {})
        if uat:
            uat_verisi(s, danismanlar, simdi, ac_03_3)
        if perf:
            perf_verisi(s, simdi)
        s.commit()


def main() -> None:
    load_dotenv()
    p = argparse.ArgumentParser(description="EmlakAsistan test verisini yükler (mevcut veriyi siler).")
    p.add_argument("--uat", action="store_true")
    p.add_argument("--perf", action="store_true")
    p.add_argument("--ac-03-3", action="store_true", dest="ac_03_3")
    p.add_argument("--veri", type=Path, default=VARSAYILAN_VERI)
    a = p.parse_args()
    settings = Settings()
    yukle(make_engine(settings.database_url), veri_yolu=a.veri, uat=a.uat, perf=a.perf, ac_03_3=a.ac_03_3)
    print(f"Veri yüklendi: {settings.database_url} (uat={a.uat}, perf={a.perf})")


if __name__ == "__main__":
    main()
