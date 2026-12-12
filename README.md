# EmlakAsistan — Doğrulama ve Geçerleme Projesi

Yazılım Doğrulama ve Geçerleme (2026–2027 Güz) final projesi. Geliştirici ve QA ekibi: **Cahit DOĞAN**, **Cemil Can Öz**.

EmlakAsistan, emlak ofisinin web sitesinde müşteriyle Türkçe sesli konuşan, ilgilendiği ilanı tanıyan ve danışmanın panelden işaretlediği müsait saatlere gösterim randevusu veren bir yapay zekâ asistanıdır. Gereksinimler işveren ekibinden (Ahmet Sudeys Soylu, Hakan İslam Özdoğan) gelmiştir.

## Dizin yapısı

| Dizin | İçerik | Durum |
|---|---|---|
| `01_Requirements/` | İşveren belgeleri: Project Vision v1.1, SRS v2, User Stories, Use Case Specs, Requirements Review | Teslim alındı |
| `02_Test_Planning/` | Gereksinim yorumları ve teknik kararlar, risk analizi, STP, test tasarımları, Test_Cases, RTM, Test_Data | Tamamlandı (v1.0, kod öncesi) |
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
| `Software_Test_Plan.pdf` | Amaçlar, kapsam, test seviyeleri, strateji, araçlar, ortam, veri, takvim, roller, riskler, giriş/çıkış/durdurma kriterleri, hata yönetimi |
| `Test_Design.pdf` | EP, BVA, karar tablosu ve durum geçişi tasarımları; kapsam ölçümü; error guessing |
| `Technical_Decisions.pdf` | SRS v2'nin açık bıraktığı noktalar için 18 yorum (Y-01…Y-18), mimari, riskli kısımların düşük maliyetli çözümleri, SRS'ten bilinçli sapmalar |
| `Risk_Analysis.xlsx` | 19 risk (olasılık × etki, önlem, sorumlu) ve gereksinimlerin risk tabanlı test önceliği |
| `Test_Cases.xlsx` | 139 test case (93 unit, 25 integration, 12 system, 9 NFR), yürütme kaydı ve özet |
| `Traceability_Matrix.xlsx` | Gereksinim → AC → test, test → gereksinim, kabul kriteri → test (çift yönlü) |
| `Test_Data/` | 50 ilanlık ortak veri, NFR-06/09 ve NFR-08 setleri, kullanılabilirlik formu |

## Belgeleri yeniden üretme

Gereksinimler: Python 3.11+, Google Chrome, isteğe bağlı Graphviz (`dot`).

```bash
python3 -m venv .venv
.venv/bin/pip install markdown openpyxl
.venv/bin/python tools/build_docs.py              # NN_*/src/*.md -> NN_*/*.pdf
.venv/bin/python tools/build_risk_analysis.py     # 02_Test_Planning/Risk_Analysis.xlsx
.venv/bin/python tools/build_test_matrices.py     # Test_Cases.xlsx ve Traceability_Matrix.xlsx (kaynak: tools/test_catalog.py)
.venv/bin/python tools/gen_seed.py                # Test_Data/seed_ortak.json
.venv/bin/python tools/gen_eval_sets.py           # Test_Data/nfr06 ve nfr08 setleri
```

PDF ve XLSX dosyaları elle düzenlenmez; kaynakları `NN_*/src/*.md` ve `tools/` içindedir.
