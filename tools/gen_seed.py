#!/usr/bin/env python3
"""02_Test_Planning/Test_Data/seed_ortak.json dosyasını üretir (50 ilan, 2 danışman, 1 yönetici).

Kullanım:
    .venv/bin/python tools/gen_seed.py

1024, 1025, 1026, 1030 ve 2051 User Stories "Ortak test verisi" ile birebir aynıdır.
Ek ilanlar sabit tohumla (random.seed(42)) üretilir; çıktı her çalıştırmada aynıdır.
Kabul kriterlerinin ve test tasarımlarının dayandığı veri kısıtları dosyanın sonunda doğrulanır.
"""
import json
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "02_Test_Planning" / "Test_Data" / "seed_ortak.json"
D1, D2 = "D-1", "D-2"
M2 = {"1+1": 65, "2+1": 95, "3+1": 125, "4+1": 160, "5+1": 200}


def daire(no, semt, oda, islem, fiyat, dan, durum="aktif", kat=None, yas=None, esya="eşyasız", otopark=False,
          aidat=None, adres=None):
    return {"ilan_no": no, "tur": "daire", "islem": islem, "danisman": dan, "fiyat": fiyat, "metrekare": M2[oda],
            "semt": semt, "adres": adres or f"{semt} Mah. Örnek Sok. No:{no % 97 + 1}, Isparta",
            "bulusma_noktasi": None, "durum": durum, "aciklama": f"{semt} semtinde {oda} {islem} daire.",
            "oda": oda, "kat": kat if kat is not None else random.randint(1, 6),
            "bina_yasi": yas if yas is not None else random.randint(0, 30), "esya": esya, "otopark": otopark,
            "aidat": aidat if aidat is not None else random.choice([0, 300, 450, 600, 750, 900])}


def arsa(no, semt, islem, fiyat, m2, dan, ada, parsel, imar, durum="aktif", konum=None):
    return {"ilan_no": no, "tur": "arsa", "islem": islem, "danisman": dan, "fiyat": fiyat, "metrekare": m2,
            "semt": semt, "adres": None, "bulusma_noktasi": konum or f"{semt} yol ayrımındaki otobüs durağı",
            "durum": durum, "aciklama": f"{semt} bölgesinde {m2} m² {islem} arsa.", "ada": ada, "parsel": parsel,
            "imar": imar}


def build():
    random.seed(42)
    ilanlar = [
        # User Stories ortak test verisi
        daire(1024, "Merkez", "3+1", "kiralık", 18000, D1, kat=3, aidat=750, yas=12,
              adres="Merkez Mah. Mimar Sinan Cad. No:24 D:5, Isparta"),
        daire(1025, "Çünür", "3+1", "satılık", 3200000, D2, kat=2, aidat=500),
        daire(1026, "Çünür", "3+1", "satılık", 3450000, D2, kat=4, aidat=550),
        daire(1030, "Merkez", "3+1", "kiralık", 17500, D1, durum="satıldı", kat=1, aidat=600),
        arsa(2051, "Gazi Kemal", "satılık", 2750000, 500, D2, ada=145, parsel=7, imar=None,
             konum="Gazi Kemal Camii önü, Isparta"),
        # Pasif ilan (TC-U-26)
        daire(1031, "Modernevler", "2+1", "kiralık", 14000, D1, durum="pasif"),
        # Merkez'de başka 3+1 kiralık ilanlar (AC-04.2: en fazla 3 sonuç, en ucuzdan)
        daire(1090, "Merkez", "3+1", "kiralık", 19500, D2, kat=5, aidat=900),
        daire(1091, "Merkez", "3+1", "kiralık", 21000, D1, kat=2, aidat=650),
    ]
    semtler = ["Merkez", "Modernevler", "Bahçelievler", "Davraz", "Hızırbey", "Kutlubey", "Fatih", "Anadolu",
               "İstiklal", "Yayla", "Çünür", "Gazi Kemal"]
    no = 1040
    while len(ilanlar) < 45:
        semt = random.choice(semtler)
        oda = random.choice(["1+1", "2+1", "3+1", "4+1"])
        islem = random.choice(["kiralık", "satılık"])
        if semt == "Çünür" and oda == "3+1":
            continue
        if islem == "kiralık":
            fiyat = {"1+1": 9000, "2+1": 12000, "3+1": 15000, "4+1": 20000}[oda] + random.randint(0, 8) * 500
            if semt == "Merkez":
                fiyat = max(fiyat, 12000)
        else:
            fiyat = {"1+1": 1600000, "2+1": 2300000, "3+1": 3000000, "4+1": 3900000}[oda] + random.randint(0, 10) * 50000
        durum = random.choices(["aktif", "pasif", "satıldı"], [8, 1, 1])[0]
        ilanlar.append(daire(no, semt, oda, islem, fiyat, random.choice([D1, D2]), durum=durum,
                             esya=random.choice(["eşyalı", "eşyasız"]), otopark=random.random() < 0.5))
        no += 1
    no = 2052
    for semt, fiyat, m2, imar in [("Davraz", 1250000, 750, "Konut, emsal 0,30"), ("Yayla", 980000, 620, "Tarla"),
                                   ("Kutlubey", 1650000, 900, "Konut, emsal 0,40"),
                                   ("Gazi Kemal", 3100000, 540, "Ticari + konut"),
                                   ("Çünür", 2200000, 480, "Konut, emsal 1,20")]:
        ilanlar.append(arsa(no, semt, "satılık", fiyat, m2, random.choice([D1, D2]), ada=100 + no % 50,
                            parsel=no % 30 + 1, imar=imar))
        no += 1
    return ilanlar


def check(ilanlar):
    def q(**kw):
        return [x for x in ilanlar if all(x.get(k) == v for k, v in kw.items())]
    assert len(ilanlar) == 50 and len({x["ilan_no"] for x in ilanlar}) == 50
    # AC-01.2: Çünür'de aktif 3+1 daire yalnızca 1025 ve 1026
    assert sorted(x["ilan_no"] for x in q(tur="daire", semt="Çünür", oda="3+1", durum="aktif")) == [1025, 1026]
    # AC-04.3 / TC-U-55: ≤ 10.000 TL kiralık 3+1 yok; Merkez'de ≤ 10.000 TL kiralık daire yok
    assert not [x for x in q(tur="daire", islem="kiralık", oda="3+1") if x["fiyat"] <= 10000]
    assert not [x for x in q(tur="daire", islem="kiralık", semt="Merkez") if x["fiyat"] <= 10000]
    # TC-U-57: kiralık arsa yok
    assert not q(tur="arsa", islem="kiralık")
    # AC-04.2: Merkez 3+1 kiralık ≤ 20.000 aktif ilanlar arasında 1030 yok
    assert 1030 not in [x["ilan_no"] for x in q(semt="Merkez", oda="3+1", islem="kiralık", durum="aktif")]


def main():
    ilanlar = sorted(build(), key=lambda x: x["ilan_no"])
    check(ilanlar)
    seed = {
        "_aciklama": "EmlakAsistan ortak test verisi. 1024, 1025, 1026, 1030 ve 2051 User Stories 'Ortak test verisi' "
                     "ile aynıdır. Adresler ve kişiler uydurmadır. Parolalar burada yoktur: seed betiği "
                     ".env içindeki SEED_*_PAROLA değişkenlerini kullanır.",
        "ofis": {"ad": "Örnek Emlak Ofisi"},
        "danismanlar": [
            {"kod": "D-1", "ad": "Selin Aydın", "kullanici_adi": "d1", "rol": "danisman", "varsayilan": True,
             "parola_env": "SEED_D1_PAROLA"},
            {"kod": "D-2", "ad": "Murat Kılıç", "kullanici_adi": "d2", "rol": "danisman", "varsayilan": False,
             "parola_env": "SEED_D2_PAROLA"},
            {"kod": "Y-1", "ad": "Ofis Yöneticisi", "kullanici_adi": "yonetici", "rol": "yonetici",
             "varsayilan": False, "parola_env": "SEED_YONETICI_PAROLA"},
        ],
        "ilanlar": ilanlar,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(seed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"  json: {OUT.relative_to(ROOT)} ({len(ilanlar)} ilan; "
          f"{dict(Counter(x['durum'] for x in ilanlar))}; {dict(Counter(x['tur'] for x in ilanlar))})")


if __name__ == "__main__":
    main()
