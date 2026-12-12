#!/usr/bin/env python3
"""Kaydedilmiş bir NFR-06/NFR-09 ölçümünün cevaplarını, güncel değerlendirme setiyle yeniden puanlar.

Yeni model çağrısı yapılmaz; cevaplar ölçüm anındaki hâliyle kullanılır. Test verisi hatası düzeltildiğinde
(TVH-01) eski ve düzeltilmiş puanlamayı yan yana saklamak içindir.

Puanlama uygulamanın normalleştiricisini kullanır; bu yüzden betik ölçümün yapıldığı kod sürümüyle
çalıştırılmalıdır (ör. v1.1 cevapları v1.1 koduyla; yoksa v1.0'daki BUG-01 "3.200.000"u yeniden böler).
Senaryo dosyası ayrıca verilir.

Kullanım (ölçümün yapıldığı sürümün 03_Application dizininde):
    python <bu betik> <kaynak_sonuc.json> <cikti.json> --senaryolar <nfr06_senaryolar.json> --kaynak-aciklama "<sürüm>"
"""
import argparse
import json
from pathlib import Path

from degerlendirme.ortak import TEST_DATA
from degerlendirme.uydurma import degerlendir


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("kaynak", type=Path)
    p.add_argument("cikti", type=Path)
    p.add_argument("--senaryolar", type=Path, default=TEST_DATA / "nfr06_senaryolar.json")
    p.add_argument("--kaynak-aciklama", required=True)
    a = p.parse_args()
    eski = json.loads(a.kaynak.read_text(encoding="utf-8"))
    senaryolar = {s["id"]: s for s in json.loads(a.senaryolar.read_text(encoding="utf-8"))
                  ["senaryolar"]}
    satirlar, degisen = [], []
    for r in eski["senaryolar"]:
        yeni = {"id": r["id"], "tur": r["tur"], "soru": r["soru"], "cevap": r["cevap"]} | \
            degerlendir(senaryolar[r["id"]], r["cevap"])
        if yeni["uydurma_var"] != r["uydurma_var"]:
            degisen.append({"id": r["id"], "once": r["uydurma_var"], "sonra": yeni["uydurma_var"],
                            "once_uydurma_sayilar": r.get("uydurma_sayilar"),
                            "sonra_uydurma_sayilar": yeni["uydurma_sayilar"]})
        satirlar.append(yeni)
    uydurma = sum(r["uydurma_var"] for r in satirlar)
    kisa = sum(r["kisa"] for r in satirlar)
    ozet = {"kaynak": a.kaynak_aciklama, "model": eski["ozet"].get("model"), "senaryo": len(satirlar),
            "uydurma_iceren_once": eski["ozet"]["uydurma_iceren"], "uydurma_iceren": uydurma,
            "NFR-06": "Pass" if uydurma == 0 else "Fail", "kisa_oran": round(100 * kisa / len(satirlar), 1),
            "NFR-09": "Pass" if kisa / len(satirlar) >= 0.9 else "Fail", "degisen_senaryolar": degisen}
    a.cikti.parent.mkdir(parents=True, exist_ok=True)
    a.cikti.write_text(json.dumps({"ozet": ozet, "senaryolar": satirlar}, ensure_ascii=False, indent=2),
                       encoding="utf-8")
    print(json.dumps(ozet, ensure_ascii=False))


if __name__ == "__main__":
    main()
