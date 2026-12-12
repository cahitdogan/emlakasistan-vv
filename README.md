# EmlakAsistan — Doğrulama ve Geçerleme Projesi

Yazılım Doğrulama ve Geçerleme (2026–2027 Güz) final projesi. Geliştirici ve QA ekibi: **Cahit DOĞAN**, **Cemil Can Öz**.

EmlakAsistan, emlak ofisinin web sitesinde müşteriyle Türkçe sesli konuşan, ilgilendiği ilanı tanıyan ve danışmanın panelden işaretlediği müsait saatlere gösterim randevusu veren bir yapay zekâ asistanıdır. Gereksinimler işveren ekibinden (Ahmet Sudeys Soylu, Hakan İslam Özdoğan) gelmiştir.

## Dizin yapısı

| Dizin | İçerik | Durum |
|---|---|---|
| `01_Requirements/` | İşveren belgeleri: Project Vision v1.1, SRS v2, User Stories, Use Case Specs, Requirements Review | Teslim alındı |
| `02_Test_Planning/` | Gereksinim yorumları ve teknik kararlar, risk analizi, STP, test tasarımları, Test_Cases, RTM, Test_Data | Devam ediyor |
| `03_Application/` | Kaynak kod ve testler | Başlamadı |
| `04_Static_Verification/` | Code Review ve Static Analysis raporları | Başlamadı |
| `05_Dynamic_Testing/` | Unit, Integration, System test raporları, Coverage_Report | Başlamadı |
| `06_Validation/` | UAT raporu | Başlamadı |
| `07_Defect_Management/` | Bug_Report, Change Request, Regression Test raporu | Başlamadı |
| `08_Final_Assessment/` | Quality Metrics, V&V Summary, Individual Contributions, AI Usage Declaration | Başlamadı |
| `tools/` | Belge üretim betikleri | |

## 02_Test_Planning

| Dosya | İçerik |
|---|---|
| `Technical_Decisions.pdf` | SRS v2'nin açık bıraktığı noktalar için 18 yorum (Y-01…Y-18), mimari, riskli kısımların düşük maliyetli çözümleri, SRS'ten bilinçli sapmalar |
| `Risk_Analysis.xlsx` | 19 risk (olasılık × etki, önlem, sorumlu) ve gereksinimlerin risk tabanlı test önceliği |

## Belgeleri yeniden üretme

Gereksinimler: Python 3.11+, Google Chrome, isteğe bağlı Graphviz (`dot`).

```bash
python3 -m venv .venv
.venv/bin/pip install markdown openpyxl
.venv/bin/python tools/build_docs.py              # NN_*/src/*.md -> NN_*/*.pdf
.venv/bin/python tools/build_risk_analysis.py     # 02_Test_Planning/Risk_Analysis.xlsx
```

PDF ve XLSX dosyaları elle düzenlenmez; kaynakları `NN_*/src/*.md` ve `tools/` içindedir.
