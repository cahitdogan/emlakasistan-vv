#!/usr/bin/env python3
"""coverage.py XML raporundan deyim ve dal kapsamını ayrı ayrı hesaplar; hedefin altındaysa 1 ile çıkar.

Kullanım: python tools/kapsam_kontrol.py raporlar/coverage.xml [--deyim 80] [--dal 70]
coverage.py'de "lines" Python deyimlerine karşılık gelir; bu sınırlılık raporlarda belirtilir (Test_Design 6).
"""
import argparse
import sys
# Yalnızca kendi ürettiğimiz kapsam raporu okunur.
import xml.etree.ElementTree as ET  # nosec B405


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("xml")
    p.add_argument("--deyim", type=float, default=80.0)
    p.add_argument("--dal", type=float, default=70.0)
    a = p.parse_args()
    kok = ET.parse(a.xml).getroot()  # noqa: S314 # nosec B314
    deyim_top, deyim_cal = int(kok.get("lines-valid")), int(kok.get("lines-covered"))
    dal_top, dal_cal = int(kok.get("branches-valid")), int(kok.get("branches-covered"))
    deyim = 100 * deyim_cal / deyim_top if deyim_top else 0.0
    dal = 100 * dal_cal / dal_top if dal_top else 0.0
    print(f"Deyim kapsamı: %{deyim:.1f} ({deyim_cal}/{deyim_top}), hedef %{a.deyim:.0f}")
    print(f"Dal kapsamı:   %{dal:.1f} ({dal_cal}/{dal_top}), hedef %{a.dal:.0f}")
    if deyim < a.deyim or dal < a.dal:
        print("KAPSAM HEDEFİ KARŞILANMADI")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
