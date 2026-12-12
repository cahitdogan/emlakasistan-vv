"""Belgelere {{AD}} yer tutucusuyla gömülen, katalog ve risk verisinden üretilen Markdown tabloları.

Böylece STP'deki risk tablosu ve test sayıları Risk_Analysis.xlsx ve Test_Cases.xlsx ile hep aynı kalır.
"""
from collections import Counter

from build_risk_analysis import REQS, RISKS
from test_catalog import BUSINESS_RULES, REQUIREMENTS, cases

LEVELS = ["Unit", "Integration", "System", "System (NFR)"]


def _level(score: int) -> str:
    return "Yüksek" if score >= 12 else "Orta" if score >= 6 else "Düşük"


def RISK_TABLE() -> str:
    rows = ["| ID | Risk | İlgili | O | E | Skor | Seviye | Önlem | Sorumlu |", "|---|---|---|---|---|---|---|---|---|"]
    for rid, risk, _cat, req, p, e, mit, owner, _ref in sorted(RISKS, key=lambda r: -r[4] * r[5]):
        rows.append(f"| {rid} | {risk} | {req} | {p} | {e} | {p * e} | {_level(p * e)} | {mit} | {owner} |")
    return "\n".join(rows)


def REQ_PRIORITY_TABLE() -> str:
    rows = ["| Öncelik | Gereksinimler (skor) |", "|---|---|"]
    groups = {"Yüksek": [], "Orta": [], "Düşük": []}
    for rid, _name, p, e, *_ in sorted(REQS, key=lambda r: -r[2] * r[3]):
        groups[_level(p * e)].append(f"{rid} ({p * e})")
    for level, items in groups.items():
        rows.append(f"| {level} | {', '.join(items) or '—'} |")
    return "\n".join(rows)


def TC_LEVEL_TABLE() -> str:
    cs = cases()
    by_level = Counter(c["level"] for c in cs)
    auto = Counter(c["level"] for c in cs if c["mode"] == "Otomatik")
    pos = Counter(c["level"] for c in cs if c["kind"] == "Pozitif")
    targets = {"Unit": "15 otomatik test", "Integration": "6 test", "System": "8 fonksiyonel test",
               "System (NFR)": "Performans, güvenlik, kullanılabilirlik"}
    rows = ["| Seviye | Yönerge asgari hedefi | Planlanan | Otomatik | Pozitif / Negatif |", "|---|---|---|---|---|"]
    for lv in LEVELS:
        rows.append(f"| {lv} | {targets[lv]} | {by_level[lv]} | {auto[lv]} | {pos[lv]} / {by_level[lv] - pos[lv]} |")
    rows.append(f"| **Toplam** | | **{len(cs)}** | **{sum(auto.values())}** | "
                f"**{sum(pos.values())} / {len(cs) - sum(pos.values())}** |")
    return "\n".join(rows)


def TC_TECHNIQUE_TABLE() -> str:
    cs = cases()
    tech = Counter(c["technique"] for c in cs)
    rows = ["| Teknik | Test sayısı |", "|---|---|"]
    for t, n in tech.most_common():
        rows.append(f"| {t} | {n} |")
    return "\n".join(rows)


def REQ_COUNT() -> str:
    return f"{len(REQUIREMENTS)} gereksinim ({sum(1 for r in REQUIREMENTS if r.startswith('FR'))} FR, " \
           f"{sum(1 for r in REQUIREMENTS if r.startswith('NFR'))} NFR) ve {len(BUSINESS_RULES)} iş kuralı"


def TC_TOTAL() -> str:
    return str(len(cases()))
