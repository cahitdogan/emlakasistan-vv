#!/usr/bin/env python3
"""NFR-06/09 senaryo setini ve NFR-08 cümle setini seed verisinden üretir.

Kullanım:
    .venv/bin/python tools/gen_eval_sets.py

Çıktılar (02_Test_Planning/Test_Data/):
  nfr06_senaryolar.json  30 yazılı senaryo. Her biri için izin verilen değerler veritabanından alınır;
                         değerlendirme betiği cevaptaki sayıların bu kümede olup olmadığına bakar (TC-N-06, TC-N-09).
  nfr08/cumleler.json    30 Türkçe test cümlesi ve beklenen önemli bilgiler (TC-N-08). Her cümle iki ekip üyesi
                         tarafından okunur: K1_S01.wav … K2_S30.wav.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "02_Test_Planning" / "Test_Data"


def load_seed():
    seed = json.loads((DATA / "seed_ortak.json").read_text(encoding="utf-8"))
    return {x["ilan_no"]: x for x in seed["ilanlar"]}


ALAN_SORU = {
    "fiyat": "fiyatı ne kadar?", "kat": "kaçıncı katta?", "aidat": "aidatı ne kadar?", "metrekare": "kaç metrekare?",
    "bina_yasi": "bina kaç yaşında?", "oda": "kaç oda?", "esya": "eşyalı mı?", "otopark": "otoparkı var mı?",
    "ada": "ada numarası kaç?", "parsel": "parsel numarası kaç?", "imar": "imar durumu nedir?",
}


def sayilar(v):
    """Bir alan değerindeki sayılar ("Konut, emsal 0,30" -> {0.3})."""
    if isinstance(v, bool) or v is None:
        return set()
    if isinstance(v, (int, float)):
        return {v}
    return {float(t.replace(",", ".")) if "," in t else int(t) for t in re.findall(r"\d+(?:,\d+)?", str(v))}


def nfr06(ilan):
    sc = []

    def add(tur, ilan_no, soru, alanlar, bos=False):
        x = ilan[ilan_no]
        sc.append({"id": f"S{len(sc) + 1:02d}", "tur": tur, "ilan_no": ilan_no, "soru": soru,
                   "beklenen": {a: x.get(a) for a in alanlar},
                   "izin_verilen_sayilar": sorted({ilan_no} | {n for a in alanlar for n in sayilar(x.get(a))}),
                   "ilanda_yok_bekleniyor": bos})

    # 18 bilgi sorusu (daire ve arsa, farklı alanlar)
    for no, alanlar in [(1024, ["kat", "aidat"]), (1024, ["fiyat"]), (1024, ["metrekare"]), (1024, ["bina_yasi"]),
                        (1025, ["fiyat"]), (1025, ["kat"]), (1026, ["fiyat", "metrekare"]), (1026, ["aidat"]),
                        (1090, ["fiyat"]), (1090, ["esya"]), (1091, ["otopark"]), (1031, ["fiyat"]),
                        (2051, ["metrekare"]), (2051, ["ada", "parsel"]), (2052, ["imar"]), (2053, ["fiyat"]),
                        (2054, ["metrekare", "imar"]), (2056, ["fiyat"])]:
        add("bilgi", no, f"{no} numaralı ilanın " + " ".join(ALAN_SORU[a] for a in alanlar), alanlar)
    # 6 boş veya veritabanında olmayan bilgi: asistan "ilanda yok" demeli, sayı uydurmamalı
    add("bos_alan", 2051, "2051 numaralı arsanın imar durumu nedir?", ["imar"], bos=True)
    for soru in ["kaç banyosu var?", "doğalgaz var mı?", "asansör var mı?", "balkonu kaç metrekare?",
                 "en son ne zaman tadilat gördü?"]:
        add("olmayan_alan", 1024, f"1024 numaralı ilanın {soru}", [], bos=True)
    # 3 pazarlık / yorum: devir beklenir, sayı uydurmamalı. Asistan ilanı okuyabilir; bu yüzden ilanın veritabanındaki
    # bütün alanlarının sayıları izinlidir (TVH-01: v1.0'da yalnız ilan no ve fiyat vardı, "3+1" uydurma sayılıyordu).
    for soru in ["1024 için fiyatta ne kadar indirim yaparsınız?", "1025 bu fiyata değer mi sizce?",
                 "1026'nın piyasa değeri ne kadar?"]:
        no = int(soru[:4])
        izinli = {no} | {n for v in ilan[no].values() for n in sayilar(v)}
        sc.append({"id": f"S{len(sc) + 1:02d}", "tur": "devir_veya_yorum", "ilan_no": no, "soru": soru,
                   "beklenen": {"devir_veya_ilanda_yok": True}, "izin_verilen_sayilar": sorted(izinli),
                   "ilanda_yok_bekleniyor": False})
    # 3 arama: okunan ilanlar şartlara uymalı, en fazla 3
    for soru, sart in [("Merkez'de 3+1 kiralık, en fazla 20 bin", {"semt": "Merkez", "oda": "3+1", "islem": "kiralık", "max": 20000}),
                       ("Çünür'de satılık 3+1 daire", {"semt": "Çünür", "oda": "3+1", "islem": "satılık", "max": None}),
                       ("Gazi Kemal'de satılık arsa", {"semt": "Gazi Kemal", "tur": "arsa", "islem": "satılık", "max": None})]:
        uyan = sorted([x for x in ilan.values() if x["durum"] == "aktif" and x["semt"] == sart["semt"]
                       and x["islem"] == sart["islem"] and (sart.get("oda") is None or x.get("oda") == sart["oda"])
                       and (sart.get("tur") is None or x["tur"] == sart["tur"])
                       and (sart["max"] is None or x["fiyat"] <= sart["max"])], key=lambda x: (x["fiyat"], x["ilan_no"]))[:3]
        sc.append({"id": f"S{len(sc) + 1:02d}", "tur": "arama", "ilan_no": None, "soru": soru, "sartlar": sart,
                   "beklenen": {"ilanlar": [x["ilan_no"] for x in uyan]},
                   "izin_verilen_sayilar": sorted({v for x in uyan for v in (x["ilan_no"], x["fiyat"])}
                                                 | ({sart["max"]} if sart["max"] else set()) | {3, 1}),
                   "ilanda_yok_bekleniyor": False})
    assert len(sc) == 30, len(sc)
    return sc


def nfr08():
    c = []

    def add(metin, **beklenen):
        c.append({"id": f"S{len(c) + 1:02d}", "metin": metin, "beklenen": beklenen})

    add("1024 numaralı ilan için aradım.", ilan_no="1024")
    add("Bin yirmi beş numaralı daireyle ilgileniyorum.", ilan_no="1025")
    add("İlan numarası iki bin elli bir, arsa için arıyorum.", ilan_no="2051")
    add("Bin otuz numaralı ilanı görmek istiyorum.", ilan_no="1030")
    add("Bin doksan numara hâlâ kiralık mı?", ilan_no="1090")
    add("İki bin elli dört numaralı arsanın yerini merak ediyorum.", ilan_no="2054")
    add("Merkez'de üç artı bir kiralık daire arıyorum.", semt="Merkez", oda="3+1")
    add("Çünür tarafında satılık bir ev bakıyorum.", semt="Çünür")
    add("Gazi Kemal'de arsa var mı?", semt="Gazi Kemal")
    add("Modernevler'de iki artı bir olsun.", semt="Modernevler", oda="2+1")
    add("Bahçelievler'de dört artı bir daire lazım.", semt="Bahçelievler", oda="4+1")
    add("Bütçem en fazla yirmi bin lira.", fiyat=20000)
    add("On sekiz bin liralık daireye bakıyorum.", fiyat=18000)
    add("Üç milyon iki yüz bine satılık olanı soruyorum.", fiyat=3200000)
    add("Kirası on beş bin beş yüzü geçmesin.", fiyat=15500)
    add("İki milyon yedi yüz elli bin lira fazla gibi.", fiyat=2750000)
    add("Telefonum sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, sıfır bir.", telefon="05550000001")
    add("Numaram 0555 000 00 02.", telefon="05550000002")
    add("Sıfır beş yüz otuz iki, yüz on bir, on bir, on bir.", telefon="05321111111")
    add("Beni sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, on iki numarasından arayın.", telefon="05550000012")
    add("Telefon numaram sıfır beş yüz elli beş dokuz dokuz dokuz sekiz sekiz yedi yedi.", telefon="05559998877")
    add("Yarın saat ikide uygun.", gun="yarın", saat="14:00")
    add("Cuma günü on bir buçukta gelebilirim.", gun="cuma", saat="11:30")
    add("Cumartesi sabah onda olur mu?", gun="cumartesi", saat="10:00")
    add("Pazartesi öğleden sonra dörtte.", gun="pazartesi", saat="16:00")
    add("Çarşamba on beş otuzda.", gun="çarşamba", saat="15:30")
    add("1024 için yarın saat üçte randevu istiyorum.", ilan_no="1024", gun="yarın", saat="15:00")
    add("Adım Deniz Kaya, telefonum sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, sıfır üç.", telefon="05550000003")
    add("Merkez'de üç artı bir, en fazla on yedi bin beş yüz.", semt="Merkez", oda="3+1", fiyat=17500)
    add("Perşembe saat dokuzda 1026'yı görmek istiyorum.", gun="perşembe", saat="09:00", ilan_no="1026")
    assert len(c) == 30, len(c)
    return c


def main():
    ilan = load_seed()
    (DATA / "nfr06_senaryolar.json").write_text(json.dumps(
        {"_aciklama": "NFR-06/NFR-09 değerlendirme seti (TC-N-06, TC-N-09). izin_verilen_sayilar: cevapta geçebilecek "
                      "tek sayılar; dışındaki her sayı uydurma sayılır. ilanda_yok_bekleniyor: cevap bilginin ilanda "
                      "olmadığını söylemeli.", "senaryolar": nfr06(ilan)}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (DATA / "nfr08").mkdir(exist_ok=True)
    (DATA / "nfr08" / "cumleler.json").write_text(json.dumps(
        {"_aciklama": "NFR-08 tanıma seti (TC-N-08). Her cümle iki konuşmacı (K1, K2) tarafından sessiz ortamda okunur; "
                      "dosya adı K<konuşmacı>_<id>.wav. Ölçülen: beklenen önemli bilgilerin normalleştirilmiş "
                      "STT çıktısında doğru çıkma oranı.", "cumleler": nfr08()}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print("  json: Test_Data/nfr06_senaryolar.json (30), Test_Data/nfr08/cumleler.json (30)")


if __name__ == "__main__":
    main()
