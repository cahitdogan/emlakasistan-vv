#!/usr/bin/env python3
"""pytest JUnit XML çıktılarını 02_Test_Planning/executions.csv yürütme kaydına ekler (STP 5.7).

Kullanım:
    python tools/sonuclari_aktar.py --surum v1.0 --yurutten "Cahit DOĞAN (pytest, otomatik)" \
        05_Dynamic_Testing/v1.0/junit_unit_integration.xml 05_Dynamic_Testing/v1.0/junit_system.xml

Test fonksiyonunun adı TC ID'siyle başlar (test_TC_U_01_..., test_TC_I_02b_...). Aynı TC'ye ait birden çok
fonksiyon varsa hepsi geçtiğinde Pass, biri kalırsa Fail yazılır. TC ID'si olmayan altyapı testleri kayda girmez.
Aynı sürüm için daha önce yazılmış satırlar korunur; yeni çalıştırma ayrı satır olarak eklenir (tarih/commit farklı).
"""
import argparse
import csv
import re
import subprocess  # nosec B404  (yalnızca git rev-parse)
import xml.etree.ElementTree as ET  # nosec B405  (yalnızca kendi ürettiğimiz JUnit XML okunur)
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "02_Test_Planning" / "executions.csv"
ALANLAR = ["test_id", "surum", "commit", "tarih", "yurutten", "gercek_sonuc", "durum", "kanit", "bug_id"]
TC_RE = re.compile(r"test_TC_([UISN])_(\d+[a-z]?)")


def commit_sha() -> str:
    return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,  # noqa: S603,S607
                          text=True, check=True).stdout.strip()  # nosec B603 B607


def sonuclari_oku(xml_yolu: Path) -> dict[str, list[tuple[str, str]]]:
    """TC ID -> [(fonksiyon adı, hata mesajı veya '')]."""
    sonuc: dict[str, list[tuple[str, str]]] = {}
    for case in ET.parse(xml_yolu).getroot().iter("testcase"):  # noqa: S314  # nosec B314
        m = TC_RE.match(case.get("name", ""))
        if not m:
            continue
        hata = case.find("failure")
        if hata is None:
            hata = case.find("error")
        atlandi = case.find("skipped") is not None
        mesaj = "" if hata is None else (hata.get("message") or "hata")[:300]
        if atlandi:
            mesaj = "ATLANDI"
        sonuc.setdefault(f"TC-{m.group(1)}-{m.group(2)}", []).append((case.get("name"), mesaj))
    return sonuc


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("xml", nargs="+", type=Path)
    p.add_argument("--surum", required=True)
    p.add_argument("--yurutten", required=True)
    p.add_argument("--commit", help="testlerin koştuğu commit (varsayılan: bu çalışma kopyasının HEAD'i)")
    a = p.parse_args()
    sha, tarih = a.commit or commit_sha(), datetime.now().strftime("%Y-%m-%d %H:%M")
    satirlar = list(csv.DictReader(CSV.open(encoding="utf-8"))) if CSV.exists() else []
    yeni = []
    for xml_yolu in a.xml:
        kanit = xml_yolu.resolve().relative_to(ROOT).as_posix()
        for tc, sonuclar in sorted(sonuclari_oku(xml_yolu).items()):
            kalan = [f"{ad}: {m}" for ad, m in sonuclar if m and m != "ATLANDI"]
            if kalan:
                durum, gercek = "Fail", "; ".join(kalan)
            elif all(m == "ATLANDI" for _, m in sonuclar):
                durum, gercek = "Not Run", "Atlandı"
            else:
                durum, gercek = "Pass", "Beklenen sonuç gerçekleşti (" + ", ".join(ad for ad, _ in sonuclar) + ")"
            yeni.append({"test_id": tc, "surum": a.surum, "commit": sha, "tarih": tarih, "yurutten": a.yurutten,
                         "gercek_sonuc": gercek, "durum": durum, "kanit": kanit, "bug_id": ""})
    with CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ALANLAR)
        w.writeheader()
        w.writerows(satirlar + yeni)
    from collections import Counter
    print(f"{len(yeni)} satır eklendi ({dict(Counter(r['durum'] for r in yeni))}); commit {sha}")


if __name__ == "__main__":
    main()
