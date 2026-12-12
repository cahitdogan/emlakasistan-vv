# Quality Metrics Report

<div class="subtitle">EmlakAsistan — v1.0 ve v1.1 kalite metrikleri</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | EA-QMR |
| Sürüm | 1.0 |
| Tarih | 12.12.2026 |
| Hazırlayan | Cemil Can Öz, Cahit DOĞAN |
| Sürümler | v1.0 (`b9de491`), v1.1 aday (`493f6e1`) |
| Veri kaynakları | `02_Test_Planning/executions.csv` (her testin o sürümdeki son satırı), `tools/test_catalog.py`, `05_Dynamic_Testing/Coverage_Report/`, `04_Static_Verification/kanit/` (Radon), GitHub Issues / `Bug_Report.xlsx` |

</div>

[TOC]

## 1. Tanımlar

| Metrik | Tanım |
|---|---|
| Pass oranı | Pass / (Pass + Fail); yürütülmeyen (Not Run) ve Blocked testler paydaya girmez |
| Yürütme oranı | (Pass + Fail) / katalogdaki test sayısı |
| Gereksinim kapsamı (tasarım) | En az bir test case'i olan FR/NFR / toplam FR/NFR (25) |
| Gereksinim kapsamı (yürütme) | En az bir testi yürütülmüş (Pass veya Fail) FR/NFR / 25 |
| Hata yoğunluğu | O sürümün testlerinde bulunan hata sayısı / KSLOC (Radon `raw`, `src` altındaki kaynak satırı / 1000) |
| Kapanma oranı | Düzeltilip retest'i geçen hata / toplam hata |
| Deyim / dal kapsamı | coverage.py, birim + entegrasyon testleri birlikte, `--cov-branch` |

## 2. Test yürütme

| | v1.0 | v1.1 |
|---|---|---|
| Katalogdaki test | 139 | 148 |
| Pass | 128 | 136 |
| Fail | 1 (TC-N-06) | 1 (TC-N-06) |
| Blocked | 0 | 0 |
| Not Run | 10 | 11 |
| **Pass oranı** | **%99,2** (128/129) | **%99,3** (136/137) |
| Yürütme oranı | %92,8 (129/139) | %92,6 (137/148) |

Seviyelere göre:

| Seviye | v1.0 P / F / B / NR | v1.1 P / F / B / NR |
|---|---|---|
| Unit | 93 / 0 / 0 / 0 | 100 / 0 / 0 / 0 |
| Integration | 25 / 0 / 0 / 0 | 27 / 0 / 0 / 0 |
| System | 4 / 0 / 0 / 8 | 4 / 0 / 0 / 8 |
| System (NFR) | 6 / 1 / 0 / 2 | 5 / 1 / 0 / 3 |

Not Run: TC-S-01…06, TC-S-11, TC-S-12 (sesli, elle), TC-N-05 (kullanılabilirlik), TC-N-08 (tanıma doğruluğu); v1.1'de ayrıca TC-N-01 (yük testi; CR-01 etkilemediği için regresyona seçilmedi).

## 3. Gereksinim kapsamı

| | v1.0 | v1.1 |
|---|---|---|
| Tasarım kapsamı (FR+NFR) | %100 (25/25) | %100 (25/25) |
| Yürütme kapsamı (FR+NFR) | %92 (23/25) | %88 (22/25) |
| İş kuralları (BR-01…06), yürütme | %100 (6/6) | %100 (6/6) |
| Fail içeren gereksinim | NFR-06 | NFR-06 |
| Hiçbir testi yürütülmemiş | FR-02, NFR-05 | FR-02, NFR-05, NFR-01 (v1.0'da Pass) |

UAT'nin zorunlu 6 kabul kriterinin (AC-01.1, 03.1, 03.2, 04.1, 05.1, 06.1) her birinin en az bir otomatik testi her iki sürümde Pass; sesli sistem testleri ve UAT henüz yapılmadı.

## 4. Kod kapsamı

| | v1.0 | v1.1 | Eşik |
|---|---|---|---|
| Deyim | %91,8 (1728/1882) | %92,2 (1756/1904) | ≥ %80 |
| Dal | %82,1 (345/420) | %83,2 (356/428) | ≥ %70 |

## 5. Hatalar

| | v1.0 | v1.1 |
|---|---|---|
| KSLOC (Radon) | 2,273 | 2,298 |
| Bu sürümün testlerinde bulunan hata | 5 (BUG-01…05) | 1 (BUG-06) |
| **Hata yoğunluğu (hata / KSLOC)** | **2,20** | **0,44** |
| Severity (C / H / M / L) | 0 / 2 / 2 / 1 | 0 / 0 / 1 / 0 |
| Düzeltilip retest'i geçen | 5 / 5 | 0 / 1 |
| **Kapanma oranı (toplam)** | | **%83,3** (5/6) |
| Açık | | 1 (BUG-06, Medium/P3) |

- BUG-06'nın kaynağı v1.0 kodunda da vardı; v1.1 testinde bulunduğu için v1.1 satırında sayıldı. v1.0 koduna ait toplam bulunan hata 6 alınırsa v1.0 hata yoğunluğu 2,64 hata/KSLOC olur.
- Altı hatanın altısı da sohbet katmanında (`chat/`, `web/chat_routes.py`); 2'si (BUG-02, BUG-06) modelin araç çağırmaması gibi yalnızca gerçek LLM'de görülen davranıştan doğuyor.
- "Kapanma": düzeltme v1.1 dalında ve retest geçti (Issue etiketi "durum: resolved"); Issue'lar PR #9 `main`'e birleşince kapanır.
- Birleştirmeden önce kod incelemesinde 16 bulgu (5'i onay şartı), CI statik analizinde 7 Ruff bulgusu ve 1 yüksek karmaşıklık yakalandı; bunlar sürüme girmediği için hata yoğunluğuna dahil değildir (Code_Review_Report, Static_Analysis_Report).

## 6. Statik metrikler

| | v1.0 | v1.1 |
|---|---|---|
| LOC / SLOC | 3.103 / 2.273 | 3.141 / 2.298 |
| Ortalama cyclomatic complexity | A (2,82) | A (2,85) |
| C notlu fonksiyon / D ve üstü | 9 / 0 | 10 / 0 |
| Maintainability index A olan dosya | 35/35 | 35/35 |
| Ruff / Bandit (orta+) bulgu | 0 / 0 | 0 / 0 |

## 7. NFR ölçümleri

| NFR | Ölçüt | v1.0 | v1.1 |
|---|---|---|---|
| NFR-01 | p95 ≤ 2 sn | 134,57 ms | (yürütülmedi) |
| NFR-02 | medyan ≤ 6 sn | 2,48 sn | 2,46 sn |
| NFR-06 | 0 / 30 uydurma | 17 / 30 | 1 / 30 |
| NFR-09 | ≥ %90 kısa | %100 | %100 |

## 8. Yorum

v1.1, hata düzeltmeleri ve CR-01'le birlikte Pass oranını, kod kapsamını ve NFR-06 sonucunu iyileştirdi; regresyonda geçen hiçbir test kalmadı. En zayıf iki ölçü yürütme kapsamı (insan gerektiren 10–11 test) ve NFR-06'dır. Hata yoğunluğunun sohbet katmanında toplanması, bu modüldeki değişikliklerde gerçek servisli ölçümlerin (NFR-02, NFR-06) regresyona her zaman dahil edilmesini gerektiriyor.
