#!/usr/bin/env python3
"""Test_Cases.xlsx ve Traceability_Matrix.xlsx dosyalarını test_catalog.py'den üretir.

Kullanım:
    .venv/bin/python tools/build_test_matrices.py

Yürütme sonuçları 02_Test_Planning/executions.csv dosyasından okunur (yoksa bütün testler Not Run).
CSV sütunları: test_id,surum,commit,tarih,yurutten,gercek_sonuc,durum,kanit,bug_id
Aynı testin farklı sürümlerdeki sonuçları ayrı satırlardır; RTM her test için en son satırı kullanır.
"""
import csv
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from build_risk_analysis import REQS
from test_catalog import BUSINESS_RULES, COLUMNS, REQ_TRACE, REQUIREMENTS, cases

ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "02_Test_Planning"
EXEC_CSV = PLAN / "executions.csv"

ALL_ACS = [f"AC-{us:02d}.{n}" for us, k in [(1, 3), (2, 2), (3, 7), (4, 4), (5, 4), (6, 2), (7, 2), (8, 4), (9, 3), (10, 3)]
           for n in range(1, k + 1)]
UAT_MANDATORY = {"AC-01.1", "AC-03.1", "AC-03.2", "AC-04.1", "AC-05.1", "AC-06.1"}
STATUSES = ["Pass", "Fail", "Blocked", "Not Run"]

HEADER_FILL = PatternFill("solid", fgColor="0B3D63")
HEADER_FONT = Font(bold=True, color="FFFFFF")
THIN = Side(style="thin", color="B8C4CE")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
STATUS_COLORS = {"Pass": "D4EDDA", "Fail": "F8D7DA", "Blocked": "FFF3CD", "Not Run": "E2E3E5"}


def risk_priority():
    out = {}
    for rid, _n, p, e, *_ in REQS:
        s = p * e
        out[rid] = "Yüksek" if s >= 12 else "Orta" if s >= 6 else "Düşük"
    return out


def test_priority(c, rp):
    order = {"Yüksek": 0, "Orta": 1, "Düşük": 2}
    return min((rp.get(r, "Düşük") for r in c["reqs"]), key=order.get)


def read_executions():
    if not EXEC_CSV.exists():
        return []
    with EXEC_CSV.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def style(ws, widths, status_col=None):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for cell in ws[1]:
        cell.fill, cell.font, cell.border = HEADER_FILL, HEADER_FONT, BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.border, cell.alignment = BORDER, WRAP
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions
    if status_col and ws.max_row > 1:
        rng = f"{status_col}2:{status_col}{ws.max_row}"
        for st, color in STATUS_COLORS.items():
            ws.conditional_formatting.add(rng, FormulaRule(formula=[f'{status_col}2="{st}"'],
                                                           fill=PatternFill("solid", fgColor=color)))


def build_test_cases(cs, executions, rp):
    wb = Workbook()
    ws = wb.active
    ws.title = "Test Cases"
    ws.append(COLUMNS[:6] + ["Öncelik (risk)"] + COLUMNS[6:])
    for c in cs:
        ws.append([c["id"], ", ".join(c["reqs"]), ", ".join(c["acs"]) or "—", c["purpose"], c["level"], c["technique"],
                   test_priority(c, rp), c["kind"], c["pre"], c["data"], c["steps"], c["expected"], c["design"], c["mode"]])
    style(ws, [10, 16, 14, 38, 12, 14, 10, 9, 36, 30, 30, 42, 11, 10])

    ex = wb.create_sheet("Yürütme Kaydı")
    ex.append(["Test ID", "Sürüm", "Commit", "Tarih", "Yürüten", "Gerçek sonuç", "Durum", "Kanıt", "Bug ID"])
    for e in executions:
        ex.append([e["test_id"], e["surum"], e["commit"], e["tarih"], e["yurutten"], e["gercek_sonuc"],
                   e["durum"], e["kanit"], e["bug_id"]])
    yurutulen = {e["test_id"] for e in executions}
    for c in cs:  # hiç yürütülmemiş testler ayrıca Not Run olarak görünür
        if c["id"] not in yurutulen:
            ex.append([c["id"], "v1.0", "", "", "", "", "Not Run", "", ""])
    style(ex, [10, 8, 12, 12, 14, 50, 10, 40, 10], status_col="G")
    dv = DataValidation(type="list", formula1='"' + ",".join(STATUSES) + '"', allow_blank=False)
    ex.add_data_validation(dv)
    dv.add(f"G2:G{max(ex.max_row, 2) + 500}")

    sm = wb.create_sheet("Özet")
    sm.append(["Seviye", "Test sayısı", "Pass", "Fail", "Blocked", "Not Run", "Pass oranı % (Pass / (Pass+Fail))"])
    levels = ["Unit", "Integration", "System", "System (NFR)"]
    for i, lv in enumerate(levels + ["Toplam"], start=2):
        if lv == "Toplam":
            sm.append(["Toplam"] + [f"=SUM({col}2:{col}{i - 1})" for col in "BCDEF"] +
                      [f'=IF((C{i}+D{i})=0,"N/A",ROUND(C{i}/(C{i}+D{i})*100,1))'])
            break
        prefix = {"Unit": "TC-U", "Integration": "TC-I", "System": "TC-S", "System (NFR)": "TC-N"}[lv]
        row = [lv, f"=COUNTIF('Test Cases'!A:A,\"{prefix}-*\")"]
        for st in ["Pass", "Fail", "Blocked", "Not Run"]:
            row.append(f"=COUNTIFS('Yürütme Kaydı'!A:A,\"{prefix}-*\",'Yürütme Kaydı'!G:G,\"{st}\")")
        row.append(f'=IF((C{i}+D{i})=0,"N/A",ROUND(C{i}/(C{i}+D{i})*100,1))')
        sm.append(row)
    sm.append([])
    sm.append(["Not: Durum sayıları Yürütme Kaydı'ndaki bütün satırları (bütün sürümler) sayar; "
               "sürüm bazlı sonuçlar için Yürütme Kaydı'nda Sürüm sütununa filtre uygulayın."])
    style(sm, [16, 12, 8, 8, 9, 9, 22])
    wb.save(PLAN / "Test_Cases.xlsx")


def latest_by_test(executions):
    last = {}
    for e in executions:
        last[e["test_id"]] = e
    return last


def build_rtm(cs, executions, rp):
    by_req = defaultdict(list)
    for c in cs:
        for r in c["reqs"]:
            by_req[r].append(c)
    last = latest_by_test(executions)
    history = defaultdict(list)
    for e in executions:
        history[e["test_id"]].append(e)

    def status_of(tests):
        sts = [last[t["id"]]["durum"] if t["id"] in last else "Not Run" for t in tests]
        for s in ["Fail", "Blocked", "Not Run"]:
            if s in sts:
                return s
        return "Pass"

    wb = Workbook()
    ws = wb.active
    ws.title = "RTM (Gereksinim → Test)"
    ws.append(["Req ID", "Tür", "Tanım", "SRS önceliği", "Risk önceliği", "User Story", "Kabul kriteri", "Use Case",
               "Test ID", "Test seviyeleri", "Sonuç", "Bug ID", "Retest", "Sürüm", "Kanıt"])
    rows = [(r, "FR" if r.startswith("FR") else "NFR", REQUIREMENTS[r][0], REQUIREMENTS[r][1]) for r in REQUIREMENTS]
    rows += [(r, "BR", BUSINESS_RULES[r], "Must") for r in BUSINESS_RULES]
    for rid, kind, desc, prio in rows:
        us, acs, uc = REQ_TRACE[rid]
        tests = by_req[rid]
        bugs = sorted({last[t["id"]]["bug_id"] for t in tests if t["id"] in last and last[t["id"]]["bug_id"]})
        retest = "—"
        if bugs:
            retest = status_of([t for t in tests if t["id"] in last and last[t["id"]]["bug_id"]])
        versions = sorted({last[t["id"]]["surum"] for t in tests if t["id"] in last}) or ["—"]
        evid = sorted({last[t["id"]]["kanit"] for t in tests if t["id"] in last and last[t["id"]]["kanit"]})
        ws.append([rid, kind, desc, prio, rp.get(rid, "—"), us, ", ".join(acs) or "N/A", uc,
                   ", ".join(t["id"] for t in tests), ", ".join(sorted({t["level"] for t in tests})),
                   status_of(tests), ", ".join(bugs) or "—", retest, ", ".join(versions), "; ".join(evid) or "—"])
    style(ws, [9, 6, 36, 8, 9, 12, 22, 11, 40, 22, 9, 10, 9, 8, 30], status_col="K")

    bw = wb.create_sheet("Test → Gereksinim")
    bw.append(["Test ID", "Amaç", "Seviye", "Gereksinim ID", "Kabul kriteri", "Son durum", "Son sürüm"])
    for c in cs:
        e = last.get(c["id"])
        bw.append([c["id"], c["purpose"], c["level"], ", ".join(c["reqs"]), ", ".join(c["acs"]) or "—",
                   e["durum"] if e else "Not Run", e["surum"] if e else "—"])
    style(bw, [10, 50, 12, 22, 16, 10, 9], status_col="F")

    aw = wb.create_sheet("Kabul Kriteri → Test")
    aw.append(["Kabul kriteri", "UAT zorunlu", "Gereksinimler", "Test ID", "Sonuç"])
    for ac in ALL_ACS:
        tests = [c for c in cs if ac in c["acs"]]
        reqs = sorted({r for r, (_, acs, _) in REQ_TRACE.items() if ac in acs})
        aw.append([ac, "Evet" if ac in UAT_MANDATORY else "Hayır", ", ".join(reqs) or "—",
                   ", ".join(t["id"] for t in tests) or "YOK", status_of(tests) if tests else "—"])
    style(aw, [12, 10, 24, 40, 9], status_col="E")

    info = wb.create_sheet("Açıklama")
    for line in [
        ("Kaynak", "tools/test_catalog.py (test case'ler ve izler), 02_Test_Planning/executions.csv (yürütme sonuçları)"),
        ("Sonuç kuralı", "Gereksinimin sonucu, bağlı testlerin en son yürütmelerinden en kötüsüdür: "
                         "Fail > Blocked > Not Run > Pass."),
        ("Retest", "Bug ID'si olan testlerin, hata düzeltmesinden sonraki en son sonucu."),
        ("N/A", "User Story ile ilişkisi olmayan NFR'lerde (NFR-01, NFR-02, NFR-05) kabul kriteri alanı N/A'dır."),
        ("Kapsam", "Test edilmiş olmak ile başarılı olmak ayrı kavramlardır: Requirements Coverage en az bir "
                   "tamamlanmış (Pass veya Fail) testi olan gereksinim oranıdır; Pass oranı ayrıca hesaplanır."),
    ]:
        info.append(line)
    info.column_dimensions["A"].width = 16
    info.column_dimensions["B"].width = 110
    for row in info.iter_rows():
        row[0].font = Font(bold=True)
        for cell in row:
            cell.alignment = WRAP
    wb.save(PLAN / "Traceability_Matrix.xlsx")


def check(cs):
    covered = {r for c in cs for r in c["reqs"]}
    missing = [r for r in list(REQUIREMENTS) + list(BUSINESS_RULES) if r not in covered]
    ac_missing = [ac for ac in ALL_ACS if not any(ac in c["acs"] for c in cs)]
    unknown_ac = sorted({ac for c in cs for ac in c["acs"]} - set(ALL_ACS))
    assert not missing, f"testi olmayan gereksinim: {missing}"
    assert not unknown_ac, f"bilinmeyen AC: {unknown_ac}"
    return ac_missing


def main():
    cs = cases()
    rp = risk_priority()
    ac_missing = check(cs)
    executions = read_executions()
    build_test_cases(cs, executions, rp)
    build_rtm(cs, executions, rp)
    print(f"  xlsx: 02_Test_Planning/Test_Cases.xlsx ({len(cs)} test)")
    print("  xlsx: 02_Test_Planning/Traceability_Matrix.xlsx")
    if ac_missing:
        print(f"  UYARI: testi olmayan kabul kriteri: {ac_missing}")


if __name__ == "__main__":
    main()
