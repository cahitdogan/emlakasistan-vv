# EmlakAsistan — Doğrulama ve Geçerleme Projesi

Yazılım Doğrulama ve Geçerleme (2026–2027 Güz) final projesi. Geliştirici ve QA ekibi: **Cahit DOĞAN**, **Cemil Can Öz**.

EmlakAsistan, emlak ofisinin web sitesinde müşteriyle Türkçe sesli konuşan, ilgilendiği ilanı tanıyan ve danışmanın panelden işaretlediği müsait saatlere gösterim randevusu veren bir yapay zekâ asistanıdır. Gereksinimler işveren ekibinden (Ahmet Sudeys Soylu, Hakan İslam Özdoğan) gelmiştir.

## Dizin yapısı

| Dizin | İçerik | Durum |
|---|---|---|
| `01_Requirements/` | İşveren belgeleri: Project Vision v1.1, SRS v2, User Stories, Use Case Specs, Requirements Review | Teslim alındı |
| `02_Test_Planning/` | Gereksinim yorumları ve teknik kararlar, risk analizi, STP, test tasarımları, Test_Cases, RTM, Test_Data | Tamamlandı (v1.0, kod öncesi) |
| `03_Application/` | Kaynak kod ve testler | v1.0 (`b9de491`); v1.1 aday `493f6e1` (PR #9) |
| `04_Static_Verification/` | Code Review ve Static Analysis raporları, statik analiz ham çıktıları (`kanit/`) | Taslak |
| `05_Dynamic_Testing/` | Unit, Integration, System test raporları, Coverage_Report, `v1.0/` ve `v1.1/` ham çıktılar | Taslak; sesli sistem testleri yapay sesle yürütüldü (v1.1'de 6'sı kota yüzünden Blocked), TC-N-05 ve TC-N-08 yürütülmedi |
| `06_Validation/` | UAT raporu | UAT yapılmadı |
| `07_Defect_Management/` | Bug_Report, Change Request (CR-01), Regression Test raporu | Taslak |
| `08_Final_Assessment/` | Quality Metrics, V&V Summary, Individual Contributions, AI Usage Declaration | Taslak (UAT öncesi; katkı ve AI beyanında üyelerin kendi bölümleri bekleniyor) |
| `tools/` | Belge üretim betikleri | |

## 02_Test_Planning

| Dosya | İçerik |
|---|---|
| `Software_Test_Plan.pdf` | Amaçlar, kapsam, test seviyeleri, strateji, araçlar, ortam, veri, takvim, roller, riskler, giriş/çıkış/durdurma kriterleri, hata yönetimi |
| `Test_Design.pdf` | EP, BVA, karar tablosu ve durum geçişi tasarımları; kapsam ölçümü; error guessing |
| `Technical_Decisions.pdf` | SRS v2'nin açık bıraktığı noktalar için 18 yorum (Y-01…Y-18), mimari, riskli kısımların düşük maliyetli çözümleri, SRS'ten bilinçli sapmalar |
| `Risk_Analysis.xlsx` | 19 risk (olasılık × etki, önlem, sorumlu) ve gereksinimlerin risk tabanlı test önceliği |
| `Test_Cases.xlsx` | 148 test case (100 unit, 27 integration, 12 system, 9 NFR; v1.1'de eklenen 9 dahil), yürütme kaydı (v1.0 ve v1.1 ayrı satırlar) ve özet |
| `Traceability_Matrix.xlsx` | Gereksinim → AC → test, test → gereksinim, kabul kriteri → test (çift yönlü) |
| `Test_Data/` | 50 ilanlık ortak veri, NFR-06/09 ve NFR-08 setleri, kullanılabilirlik formu |

## Belgeleri yeniden üretme

Gereksinimler: Python 3.11+, Google Chrome, isteğe bağlı Graphviz (`dot`).

```bash
python3 -m venv .venv
.venv/bin/pip install markdown openpyxl
.venv/bin/python tools/build_docs.py              # NN_*/src/*.md -> NN_*/*.pdf (Linux/Windows: CHROME=<chrome yolu>)
.venv/bin/python tools/build_risk_analysis.py     # 02_Test_Planning/Risk_Analysis.xlsx
.venv/bin/python tools/build_test_matrices.py     # Test_Cases.xlsx ve Traceability_Matrix.xlsx (kaynak: tools/test_catalog.py)
.venv/bin/python tools/gen_seed.py                # Test_Data/seed_ortak.json
.venv/bin/python tools/gen_eval_sets.py           # Test_Data/nfr06 ve nfr08 setleri
.venv/bin/python tools/build_bug_report.py        # 07_Defect_Management/Bug_Report.xlsx
```

PDF ve XLSX dosyaları elle düzenlenmez; kaynakları `NN_*/src/*.md` ve `tools/` içindedir.
