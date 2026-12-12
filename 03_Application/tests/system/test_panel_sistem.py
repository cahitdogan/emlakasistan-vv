"""Panel sistem testleri (TC-S-07…TC-S-10) ve güvenlik testleri (TC-N-03, TC-N-04). Yalnızca yerel ortamda."""
from datetime import date, datetime, time, timedelta

import httpx
from playwright.sync_api import expect
from sqlalchemy import select

from emlakasistan.models import Danisman, Gorusme, Ilan, Randevu
from emlakasistan.seed import randevu_yaz
from tests.yardimci import KULLANICILAR


def _sonraki_pazar() -> date:
    bugun = date.today()
    return bugun + timedelta(days=(6 - bugun.weekday()) % 7 or 7)


def test_TC_S_07_danisman_yalnizca_kendi_randevularini_gorur(page, sunucu, panel_girisi, sistem_session):
    panel_girisi(page, "d1")
    satirlar = page.locator("#randevu-tablosu tbody tr")
    expect(satirlar).to_have_count(2)
    tarihler = [r.get_attribute("data-randevu") for r in satirlar.all()]
    d1 = sistem_session.scalar(select(Danisman).where(Danisman.kod == "D-1"))
    beklenen = [str(r.id) for r in sistem_session.scalars(
        select(Randevu).where(Randevu.danisman_id == d1.id).order_by(Randevu.baslangic))]
    assert tarihler == beklenen
    d2_randevu = sistem_session.scalar(select(Randevu).join(Danisman).where(Danisman.kod == "D-2"))
    yanit = page.goto(f"{sunucu}/panel/randevular/{d2_randevu.id}")
    assert yanit.status == 403
    expect(page.get_by_role("alert")).to_contain_text("erişim yetkiniz yok")
    expect(page.locator("body")).not_to_contain_text(d2_randevu.musteri.telefon)


def test_TC_S_08_musaitlik_ekleme_hatali_aralik_ve_randevulu_aralik(page, sunucu, panel_girisi, sistem_session):
    pazar = _sonraki_pazar()
    panel_girisi(page, "d2")
    page.goto(f"{sunucu}/panel/musaitlik")
    page.get_by_label("Gün").select_option(pazar.isoformat())
    page.get_by_label("Başlangıç").select_option("13:00")
    page.get_by_label("Bitiş").select_option("16:00")
    page.get_by_role("button", name="Ekle").click()
    expect(page.locator(f'.gun[data-tarih="{pazar.isoformat()}"]')).to_contain_text("13:00-16:00")
    # AC-08.4: hatalı aralık
    page.get_by_label("Gün").select_option(pazar.isoformat())
    page.get_by_label("Başlangıç").select_option("16:00")
    page.get_by_label("Bitiş").select_option("13:00")
    page.get_by_role("button", name="Ekle").click()
    expect(page.get_by_role("alert")).to_contain_text("Bitiş saati başlangıçtan sonra olmalı")
    # AC-08.3: aralıkta 14:00 randevusu varken silme
    ilan = sistem_session.get(Ilan, 1025)
    randevu_yaz(sistem_session, ilan=ilan, baslangic=datetime.combine(pazar, time(14)), ad="Ali Veli",
                telefon="05550000077", simdi=datetime.now())
    sistem_session.commit()
    page.goto(f"{sunucu}/panel/musaitlik")
    page.locator(f'.gun[data-tarih="{pazar.isoformat()}"]').get_by_role("button", name="13:00 aralığını sil").click()
    expect(page.get_by_role("alert")).to_contain_text("14:00")
    expect(page.locator(f'.gun[data-tarih="{pazar.isoformat()}"]')).to_contain_text("13:00-16:00")


def test_TC_S_09_yonetici_butun_randevular_ve_danisman_adina_aralik(page, browser, sunucu, panel_girisi,
                                                                     sistem_session):
    pazar = _sonraki_pazar()
    panel_girisi(page, "yonetici")
    satirlar = page.locator("#randevu-tablosu tbody tr")
    expect(satirlar).to_have_count(3)
    expect(page.locator("#randevu-tablosu")).to_contain_text("Selin Aydın")
    expect(page.locator("#randevu-tablosu")).to_contain_text("Murat Kılıç")
    page.get_by_role("link", name="Selin Aydın (D-1)").click()
    page.get_by_label("Gün").select_option(pazar.isoformat())
    page.get_by_label("Başlangıç").select_option("10:00")
    page.get_by_label("Bitiş").select_option("12:00")
    page.get_by_role("button", name="Ekle").click()
    expect(page.locator(f'.gun[data-tarih="{pazar.isoformat()}"]')).to_contain_text("10:00-12:00")
    d1 = browser.new_context().new_page()
    panel_girisi(d1, "d1")
    d1.goto(f"{sunucu}/panel/musaitlik")
    expect(d1.locator(f'.gun[data-tarih="{pazar.isoformat()}"]')).to_contain_text("10:00-12:00")
    assert d1.goto(f"{sunucu}/panel/yonetici/randevular").status == 403
    expect(d1.get_by_role("alert")).to_contain_text("erişim yetkiniz yok")


def test_TC_S_10_mikrofon_izni_yoksa_gorusme_baslamaz(playwright, sunucu, sistem_session):
    # Başsız tarayıcı izin sorusunu hiç cevaplamaz; kullanıcının "Engelle" demesi bu bayrakla taklit edilir.
    tarayici = playwright.chromium.launch(args=["--deny-permission-prompts"])
    page = tarayici.new_context().new_page()
    page.goto(sunucu)
    page.get_by_role("button", name="Ara").click()
    expect(page.locator("#izin-mesaji")).to_be_visible()
    expect(page.locator("#izin-mesaji")).to_contain_text("mikrofon iznini")
    expect(page.get_by_role("button", name="Kapat")).to_be_disabled()
    assert sistem_session.query(Gorusme).count() == 0
    tarayici.close()


def test_TC_N_03_oturum_ve_parola_guvenligi(sunucu, sistem_session):
    with httpx.Client(base_url=sunucu) as c:
        r = c.post("/api/panel/giris", json={"kullanici_adi": "d1", "parola": KULLANICILAR["d1"]})
        cerez = r.headers["set-cookie"].lower()
        assert "httponly" in cerez and "samesite=strict" in cerez
        eski = dict(c.cookies)
        assert c.get("/api/panel/randevular").status_code == 200
        c.post("/api/panel/cikis")
    with httpx.Client(base_url=sunucu, cookies=eski) as tekrar:
        assert tekrar.get("/api/panel/randevular").status_code == 401
    for d in sistem_session.scalars(select(Danisman)):
        assert d.parola_ozeti.startswith("$argon2id$") and KULLANICILAR[d.kullanici_adi] not in d.parola_ozeti


def test_TC_N_04_transkript_ve_panelde_html_enjeksiyonu_calismaz(page, sunucu, panel_girisi):
    saldiri = '<img src=x onerror="alert(1)"><script>alert(2)</script> fiyatta indirim olur mu'
    with httpx.Client(base_url=sunucu) as c:
        gid = c.post("/api/gorusme").json()["gorusme_id"]
        assert c.post(f"/api/gorusme/{gid}/metin", json={"metin": saldiri}).status_code == 200
    diyaloglar = []
    page.on("dialog", lambda d: (diyaloglar.append(d.message), d.dismiss()))
    panel_girisi(page, "d1")
    page.goto(f"{sunucu}/panel/devirler/{gid}")
    expect(page.locator("body")).to_contain_text('<img src=x onerror="alert(1)">')
    assert diyaloglar == [] and page.locator("img[src='x']").count() == 0
