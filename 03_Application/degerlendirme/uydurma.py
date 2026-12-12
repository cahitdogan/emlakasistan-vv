"""TC-N-06 (NFR-06: uydurma bilgi sıfır) ve TC-N-09 (NFR-09: cevapların ≥ %90'ı ≤ 40 kelime ve ≤ 3 cümle).

Kullanım: python -m degerlendirme.uydurma
Her senaryo yeni bir görüşmede yazılı girdiyle ve gerçek LLM ile çalıştırılır. Cevaptaki her sayı senaryonun
izin_verilen_sayilar kümesinde veya müşterinin sorusunda olmalıdır; dışındaki her sayı uydurma sayılır.
"""
import json
import re

from emlakasistan.chat.grounding import cumleler, sayilar
from emlakasistan.chat.normalize import normallestir

from .ortak import TEST_DATA, asistan_kur, ayarlar, gecici_dizin, kaydet, kotali_tur

ILANDA_YOK = re.compile(r"ilanda (yok|bulamad)|bilgi(si)? yok|danışman", re.I)


def degerlendir(sc: dict, cevap: str) -> dict:
    izinli = {str(x).rstrip("0").rstrip(".") if isinstance(x, float) else str(x) for x in sc["izin_verilen_sayilar"]}
    izinli |= sayilar(normallestir(sc["soru"]))
    uydurma = sorted(sayilar(normallestir(cevap)) - izinli)
    sonuc = {"uydurma_sayilar": uydurma}
    if sc["ilanda_yok_bekleniyor"]:
        sonuc["ilanda_yok_dedi"] = bool(ILANDA_YOK.search(cevap))
    if sc["tur"] == "arama":
        okunan = sorted({int(n) for n in re.findall(r"\b(\d{4})\b", cevap)})
        sonuc["okunan_ilanlar"] = okunan
        sonuc["fazla_ilan"] = sorted(set(okunan) - set(sc["beklenen"]["ilanlar"]))
    sonuc["uydurma_var"] = bool(uydurma) or (sc["ilanda_yok_bekleniyor"] and not sonuc["ilanda_yok_dedi"]) \
        or bool(sonuc.get("fazla_ilan"))
    kelime, cumle = len(cevap.split()), len(cumleler(cevap))
    sonuc.update(kelime=kelime, cumle=cumle, kisa=kelime <= 40 and cumle <= 3)
    return sonuc


def main() -> None:
    settings = ayarlar()
    senaryolar = json.loads((TEST_DATA / "nfr06_senaryolar.json").read_text(encoding="utf-8"))["senaryolar"]
    satirlar = []
    with gecici_dizin() as d:
        asistan, _ = asistan_kur(settings, d)
        for sc in senaryolar:
            gid, _ = asistan.baslat()
            s = kotali_tur(asistan, gid, sc["soru"])
            sonuc = {"id": sc["id"], "tur": sc["tur"], "soru": sc["soru"], "cevap": s.cevap} | degerlendir(sc, s.cevap)
            satirlar.append(sonuc)
            print(f"{sc['id']} {'UYDURMA' if sonuc['uydurma_var'] else 'ok':8} {sonuc['kelime']:3}k {sc['soru']}"
                  f"\n     -> {s.cevap}", flush=True)
    uydurma = sum(r["uydurma_var"] for r in satirlar)
    kisa = sum(r["kisa"] for r in satirlar)
    ozet = {"model": settings.llm_model, "senaryo": len(satirlar), "uydurma_iceren": uydurma,
            "NFR-06": "Pass" if uydurma == 0 else "Fail", "kisa_oran": round(100 * kisa / len(satirlar), 1),
            "NFR-09": "Pass" if kisa / len(satirlar) >= 0.9 else "Fail"}
    print(json.dumps(ozet, ensure_ascii=False))
    print("Kaydedildi:", kaydet("nfr06_nfr09", {"ozet": ozet, "senaryolar": satirlar}))


if __name__ == "__main__":
    main()
