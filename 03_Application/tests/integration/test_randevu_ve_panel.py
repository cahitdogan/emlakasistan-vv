"""Randevu servisi ve panel entegrasyon testleri: API + SQLite (TC-I-02…06, TC-I-12, TC-I-18, TC-I-21)."""
import threading

import pytest
from sqlalchemy.orm import Session

from emlakasistan.models import Musteri, Randevu, RandevuDilimi
from emlakasistan.services import KuralIhlali, randevu_service
from tests.yardimci import G, dt


def test_TC_I_02_es_zamanli_on_istekten_yalnizca_biri(engine, clock, uat_araliklari):
    clock.set(dt(G, "10:00", -1))
    sonuclar, kilit = [], threading.Lock()
    baslama = threading.Barrier(10)

    def istek(i):
        with Session(engine) as s:
            baslama.wait()
            try:
                randevu_service.olustur(s, clock, ilan_no=1024, baslangic=dt(G, "14:00"), ad="Deniz Kaya",
                                        telefon=f"05550000{i:03d}")
                sonuc = "ok"
            except KuralIhlali as e:
                sonuc = e.kod
            with kilit:
                sonuclar.append(sonuc)

    is_parcaciklari = [threading.Thread(target=istek, args=(i,)) for i in range(10)]
    for t in is_parcaciklari:
        t.start()
    for t in is_parcaciklari:
        t.join()
    assert sorted(sonuclar) == ["BR-01"] * 9 + ["ok"]
    with Session(engine) as s:
        assert s.query(Randevu).count() == 1


def test_TC_I_03_tasimada_yeni_saat_doluysa_eski_degismez(randevu_al, session, clock, uat_araliklari):
    clock.set(dt(G, "09:00", -1))
    eski = randevu_al("14:00")
    randevu_al("11:00", 1, tel="05550000099")
    with pytest.raises(KuralIhlali) as e:
        randevu_service.tasi(session, clock, eski.id, "05550000001", dt(G, "11:00", 1))
    assert e.value.kod == "BR-01"
    session.expire_all()
    assert session.get(Randevu, eski.id).durum == "Aktif"
    assert session.query(RandevuDilimi).filter_by(randevu_id=eski.id).count() == 2
    assert session.query(Randevu).count() == 2


def test_TC_I_04_kendi_saatiyle_cakisan_tasima_basarili(randevu_al, session, clock, uat_araliklari):
    clock.set(dt(G, "10:00", -1))
    eski = randevu_al("14:00")
    yeni = randevu_service.tasi(session, clock, eski.id, "05550000001", dt(G, "14:30"))
    session.expire_all()
    assert session.get(Randevu, eski.id).durum == "Taşındı"
    assert yeni.durum == "Aktif" and yeni.baslangic == dt(G, "14:30") and yeni.onceki_randevu_id == eski.id
    dilimler = [d.dilim_baslangic.strftime("%H:%M") for d in session.query(RandevuDilimi).order_by("dilim_baslangic")]
    assert dilimler == ["14:30", "15:00"]


def test_TC_I_05_tasima_ortasinda_hata_geri_alinir(randevu_al, session, clock, uat_araliklari, monkeypatch):
    clock.set(dt(G, "09:00", -1))
    eski = randevu_al("14:00")

    def bozuk(*_a, **_k):
        raise RuntimeError("test: veritabanı hatası")
    monkeypatch.setattr(randevu_service, "_dilim_ekle", bozuk)
    with pytest.raises(RuntimeError):
        randevu_service.tasi(session, clock, eski.id, "05550000001", dt(G, "11:00", 1))
    session.expire_all()
    assert session.get(Randevu, eski.id).durum == "Aktif"
    assert session.query(Randevu).count() == 1
    assert session.query(RandevuDilimi).filter_by(randevu_id=eski.id).count() == 2


def test_TC_I_06_iptal_edilen_saat_yeniden_alinabilir(randevu_al, session, clock, uat_araliklari):
    clock.set(dt(G, "09:00"))
    r = randevu_al("12:00")
    randevu_service.iptal(session, clock, r.id, "05550000001")
    assert session.get(Randevu, r.id).durum == "İptal"
    ikinci = randevu_al("12:00", tel="05550000002")
    assert ikinci.durum == "Aktif"


def test_TC_I_12_erisim_matrisi(randevu_al, session, clock, giris, uat_araliklari, danisman):
    clock.set(dt(G, "09:00", -1))
    r2 = randevu_al("14:00", ilan=1025, tel="05550000002")  # D-2'nin randevusu
    d1_id, d2_id = danisman("D-1").id, danisman("D-2").id
    istemci = {k: giris(k if k != "anonim" else None) for k in ("anonim", "d1", "d2", "yonetici")}
    uclar = [
        ("get", "/api/panel/randevular", {"anonim": 401, "d1": 200, "d2": 200, "yonetici": 200}),
        ("get", f"/api/panel/randevular/{r2.id}", {"anonim": 401, "d1": 403, "d2": 200, "yonetici": 200}),
        ("get", "/api/panel/devirler", {"anonim": 401, "d1": 200, "d2": 200, "yonetici": 200}),
        ("get", f"/api/panel/araliklar?danisman_id={d2_id}", {"anonim": 401, "d1": 403, "d2": 200, "yonetici": 200}),
        ("get", "/api/panel/yonetici/randevular", {"anonim": 401, "d1": 403, "d2": 403, "yonetici": 200}),
        ("get", "/api/panel/yonetici/danismanlar", {"anonim": 401, "d1": 403, "d2": 403, "yonetici": 200}),
    ]
    for yontem, url, beklenen in uclar:
        gercek = {k: getattr(c, yontem)(url).status_code for k, c in istemci.items()}
        assert gercek == beklenen, url
    ekle = {"tarih": G.fromordinal(G.toordinal() + 1).isoformat(), "baslangic": "19:00", "bitis": "20:00"}
    assert istemci["anonim"].post("/api/panel/araliklar", json=ekle | {"danisman_id": d1_id}).status_code == 401
    assert istemci["d2"].post("/api/panel/araliklar", json=ekle | {"danisman_id": d1_id}).status_code == 403
    assert istemci["yonetici"].post("/api/panel/araliklar", json=ekle | {"danisman_id": d1_id}).status_code == 201
    aralik_id = istemci["d1"].get("/api/panel/araliklar").json()[-1]["id"]
    assert istemci["d2"].delete(f"/api/panel/araliklar/{aralik_id}").status_code == 403


def test_TC_I_18_satilan_ilan_aramadan_cikar_randevusu_kalir(randevu_al, session, clock, uat_araliklari):
    from emlakasistan.models import Ilan
    from emlakasistan.services import ilan_service
    clock.set(dt(G, "09:00", -1))
    r = randevu_al("14:00")
    session.get(Ilan, 1024).durum = "satıldı"
    session.commit()
    sonuc = ilan_service.ara(session, {"semt": "Merkez", "oda": "3+1", "islem": "kiralık"})
    assert 1024 not in [i.ilan_no for i in sonuc.ilanlar]
    assert session.get(Randevu, r.id).durum == "Aktif"
    with pytest.raises(KuralIhlali) as e:
        randevu_al("16:00", tel="05550000002")
    assert e.value.kod == "BR-05"


def test_TC_I_21_panel_sayfalari(randevu_al, app, session, clock, uat_araliklari, danisman):
    """Panel HTML akışları (FR-12, FR-13, FR-16, BR-06, NFR-03): giriş, liste, müsaitlik, hata mesajları, devir."""
    from fastapi.testclient import TestClient

    from emlakasistan.models import Gorusme
    clock.set(dt(G, "09:00", -1))
    r = randevu_al("14:00")
    session.add(Gorusme(id="g-test", baslangic=clock.now(), son_tur_zamani=clock.now(), durum="Devredildi",
                        konusulan_ilanlar="1024", durum_verisi="{}", devir_danisman_id=danisman("D-1").id,
                        devir_nedeni="pazarlık", devir_ozeti='{"ilanlar": [1024], "not": "iletişim bilgisi yok"}'))
    session.commit()
    with TestClient(app) as c:
        assert c.get("/panel/randevular", follow_redirects=False).headers["location"] == "/panel/giris"
        assert c.post("/panel/giris", data={"kullanici_adi": "d1", "parola": "yanlis"}).status_code == 401
        assert c.post("/panel/giris", data={"kullanici_adi": "d1", "parola": "d1-test-parola"}).status_code == 200
        liste = c.get("/panel/randevular").text
        assert "Deniz Kaya" in liste and f"/panel/randevular/{r.id}" in liste
        assert c.get(f"/panel/randevular/{r.id}").status_code == 200
        sayfa = c.get("/panel/musaitlik")
        assert sayfa.status_code == 200 and "Müsaitliğim" in sayfa.text
        hatali = c.post("/panel/musaitlik", data={"danisman_id": danisman("D-1").id, "tarih": G.isoformat(),
                                                  "baslangic": "16:00", "bitis": "13:00"})
        assert hatali.status_code == 409 and "Bitiş saati başlangıçtan sonra olmalı" in hatali.text
        aralik = c.get("/api/panel/araliklar").json()
        randevulu = next(a for a in aralik if a["tarih"] == G.isoformat())
        sil = c.post(f"/panel/musaitlik/{randevulu['id']}/sil")
        assert sil.status_code == 409 and "14:00" in sil.text
        assert "pazarlık" in c.get("/panel/devirler").text
        assert c.post("/panel/devirler/g-test/kapat").status_code == 200
        assert c.get("/panel/yonetici/randevular").status_code == 403
        assert c.get(f"/panel/musaitlik?danisman_id={danisman('D-2').id}").status_code == 403
        c.post("/panel/cikis")
        assert c.get("/api/panel/randevular").status_code == 401
    with TestClient(app) as y:
        y.post("/panel/giris", data={"kullanici_adi": "yonetici", "parola": "yonetici-test-parola"})
        tum = y.get("/panel/yonetici/randevular")
        assert tum.status_code == 200 and "Selin Aydın" in tum.text
        assert y.get(f"/panel/musaitlik?danisman_id={danisman('D-2').id}").status_code == 200
    session.expire_all()
    assert session.get(Gorusme, "g-test").durum == "Kapandı"


def test_ilan_api_numara_ve_sartla_sorgu(client):
    """NFR-01'in ölçtüğü uç noktalar (TC-N-01 ön koşulu): numarayla getirme ve şartlı arama; geçersizde 4xx."""
    assert client.get("/api/ilanlar/1024").json()["fiyat"] == 18000
    assert client.get("/api/ilanlar/9999").status_code == 404
    assert client.get("/api/ilanlar/10a4").status_code == 422
    sonuc = client.get("/api/ilanlar", params={"semt": "Merkez", "oda": "3+1", "islem": "kiralık",
                                               "max_fiyat": 20000}).json()
    assert [i["ilan_no"] for i in sonuc["ilanlar"]] == [1024, 1090]
    assert client.get("/api/ilanlar", params={"max_fiyat": -1}).status_code == 422
    # Review bulgusu (NFR-04): tanımsız tür/işlem değeri boş sonuç değil 422 döner
    assert client.get("/api/ilanlar", params={"tur": "ev"}).status_code == 422
    assert client.get("/api/ilanlar", params={"islem": "devren"}).status_code == 422
    assert client.get("/api/ilanlar", params={"tur": "arsa", "islem": "satılık"}).status_code == 200


def test_TC_I_02b_ayni_yeni_musteri_iki_farkli_bos_saate(engine, clock, uat_araliklari):
    """Review bulgusu: telefon tekilliği çakışması BR-01 ("saat doldu") olarak bildirilmemeli; ikisi de alınır."""
    clock.set(dt(G, "09:00", -1))
    sonuclar, kilit = [], threading.Lock()
    baslama = threading.Barrier(2)

    def istek(saat):
        with Session(engine) as s:
            baslama.wait()
            try:
                randevu_service.olustur(s, clock, ilan_no=1024, baslangic=dt(G, saat), ad="Deniz Kaya",
                                        telefon="05550001234")
                sonuc = "ok"
            except KuralIhlali as e:
                sonuc = e.kod
            with kilit:
                sonuclar.append((saat, sonuc))

    for _ in range(5):  # yarış her koşuda oluşmayabilir; birkaç tur denenir
        sonuclar.clear()
        with Session(engine) as s:
            s.query(RandevuDilimi).delete()
            s.query(Randevu).delete()
            s.query(Musteri).filter_by(telefon="05550001234").delete()
            s.commit()
        is_parcaciklari = [threading.Thread(target=istek, args=(saat,)) for saat in ("10:00", "14:00")]
        for t in is_parcaciklari:
            t.start()
        for t in is_parcaciklari:
            t.join()
        assert sorted(sonuclar) == [("10:00", "ok"), ("14:00", "ok")]
        with Session(engine) as s:
            assert s.query(Musteri).filter_by(telefon="05550001234").count() == 1


def test_TC_I_02c_musteri_yarisi_tekrar_denenir(randevu_al, session, clock, uat_araliklari, monkeypatch):
    """Yarış kesin üretilir: ilk denemede müşteri yok görünür, eklerken telefon tekilliğine takılır."""
    clock.set(dt(G, "09:00", -1))
    randevu_al("10:00", tel="05550001234")  # müşteri artık kayıtlı
    gercek_scalar = Session.scalar
    ilk = {"atla": True}

    def bir_kez_yok(self, stmt, *a, **k):
        if ilk["atla"] and "musteri" in str(stmt):
            ilk["atla"] = False
            return None
        return gercek_scalar(self, stmt, *a, **k)
    monkeypatch.setattr(Session, "scalar", bir_kez_yok)
    r = randevu_service.olustur(session, clock, ilan_no=1024, baslangic=dt(G, "14:00"), ad="Deniz Kaya",
                                telefon="05550001234")
    assert r.durum == "Aktif"
    assert session.query(Musteri).filter_by(telefon="05550001234").count() == 1


def test_TC_I_12b_oturum_8_saat_sonra_gecersiz(giris, session, clock):
    """Review bulgusu (NFR-03): çıkış yapılmasa da oturum 8 saatten sonra geçersiz olur ve silinir."""
    from datetime import timedelta

    from emlakasistan.models import Oturum
    clock.set(dt(G, "09:00", -1))
    c = giris("d1")
    clock.advance(hours=8)
    assert c.get("/api/panel/randevular").status_code == 200  # tam 8 saat: hâlâ geçerli
    clock.set(clock.now() + timedelta(minutes=1))
    assert c.get("/api/panel/randevular").status_code == 401
    assert session.query(Oturum).count() == 0


def test_TC_I_21b_panel_formlarinda_yetki_hatasi_html(app, session, clock, uat_araliklari, danisman):
    """Review bulgusu: başka danışman adına form gönderilince çıplak JSON değil, HTML hata sayfası (403) gelir."""
    from fastapi.testclient import TestClient

    from emlakasistan.models import Gorusme, MusaitAralik
    clock.set(dt(G, "09:00", -1))
    d2 = danisman("D-2").id
    session.add(Gorusme(id="g-d2", baslangic=clock.now(), son_tur_zamani=clock.now(), durum="Devredildi",
                        konusulan_ilanlar="1025", durum_verisi="{}", devir_danisman_id=d2,
                        devir_nedeni="pazarlık", devir_ozeti="{}"))
    session.commit()
    d2_aralik = session.query(MusaitAralik).filter_by(danisman_id=d2).first()
    with TestClient(app) as c:
        c.post("/panel/giris", data={"kullanici_adi": "d1", "parola": "d1-test-parola"})
        istekler = [
            c.post("/panel/musaitlik", data={"danisman_id": d2, "tarih": G.isoformat(),
                                             "baslangic": "19:00", "bitis": "20:00"}),
            c.post(f"/panel/musaitlik/{d2_aralik.id}/sil"),
            c.post("/panel/devirler/g-d2/kapat"),
        ]
        for r in istekler:
            assert r.status_code == 403, r.request.url
            assert r.headers["content-type"].startswith("text/html")
            assert "yetkiniz yok" in r.text
    session.expire_all()
    assert session.get(Gorusme, "g-d2").durum == "Devredildi"
    assert session.get(MusaitAralik, d2_aralik.id) is not None


def test_TC_I_23_uc_uca_araliklarda_sinir_randevusu_ve_silme(client, giris, session, clock, aralik_ekle):
    """CR-01: servis 11:30 randevusunu kaydeder; randevunun uzandığı ikinci aralık panelden silinemez."""
    from emlakasistan.models import MusaitAralik
    clock.set(dt(G, "09:00", -1))
    aralik_ekle("D-1", G, "10:00", "12:00")
    aralik_ekle("D-1", G, "12:00", "14:00")
    r = randevu_service.olustur(session, clock, ilan_no=1024, baslangic=dt(G, "11:30"), ad="Deniz Kaya",
                                telefon="05550000001")
    assert r.id and session.query(RandevuDilimi).count() == 2
    ikinci = session.query(MusaitAralik).filter_by(tarih=G).order_by(MusaitAralik.baslangic).all()[1]
    yanit = giris("d1").delete(f"/api/panel/araliklar/{ikinci.id}")
    assert yanit.status_code == 409 and session.query(MusaitAralik).filter_by(tarih=G).count() == 2
