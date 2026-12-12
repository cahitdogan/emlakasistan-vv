# Quality Metrics Report

<div class="subtitle">EmlakAsistan — v1.0 ve v1.1 kalite metrikleri</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | EA-QMR |
| Sürüm | 1.0 |
| Tarih | 12.12.2026 |
| Hazırlayan | Cemil Can Öz, Cahit DOĞAN |
| Sürümler | v1.0 (`b9de491`), v1.1 aday (1. `493f6e1`; son `8769d6c`: BUG-06…09 ve PR #9 incelemesi düzeltmeleri) |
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
| Katalogdaki test | 139 | 154 |
| Pass | 132 | 143 |
| Fail | 5 (TC-S-03, 04, 05, 12; TC-N-06) | 2 (TC-S-02, TC-N-06) |
| Blocked | 0 | 6 (TC-S-03…06, 11, 12: Groq günlük kotası) |
| Not Run | 2 (TC-N-05, TC-N-08) | 3 (TC-N-01, 05, 08) |
| **Pass oranı** | **%96,4** (132/137) | **%98,6** (143/145) |
| Yürütme oranı | %98,6 (137/139) | %94,2 (145/154) |

Bir testin aynı sürümde birden çok koşusu varsa son koşu sayılır (TC-S-03 v1.0: önce Pass, sonra Fail → Fail).

Seviyelere göre:

| Seviye | v1.0 P / F / B / NR | v1.1 P / F / B / NR |
|---|---|---|
| Unit | 93 / 0 / 0 / 0 | 106 / 0 / 0 / 0 |
| Integration | 25 / 0 / 0 / 0 | 27 / 0 / 0 / 0 |
| System | 8 / 4 / 0 / 0 | 5 / 1 / 6 / 0 |
| System (NFR) | 6 / 1 / 0 / 2 | 5 / 1 / 0 / 3 |

Sesli sistem testleri (TC-S-01…06, 11, 12) yapay sesle otomatik yürütüldü (Piper → sanal mikrofon → görüşme ekranı); insan sesiyle yapılmadı (System_Test_Report, Bölüm 2).

## 3. Gereksinim kapsamı

| | v1.0 | v1.1 |
|---|---|---|
| Tasarım kapsamı (FR+NFR) | %100 (25/25) | %100 (25/25) |
| Yürütme kapsamı (FR+NFR) | %96 (24/25) | %92 (23/25) |
| İş kuralları (BR-01…06), yürütme | %100 (6/6) | %100 (6/6) |
| Fail içeren gereksinim | FR-04…10, FR-14 (sesli testler), NFR-06 | FR-03 (BUG-07), NFR-06 |
| Hiçbir testi yürütülmemiş | NFR-05 | NFR-05, NFR-01 (v1.0'da Pass) |

v1.1'de Fail içeren gereksinim sayısının düşmesi kısmen 6 sesli testin Blocked kalmasından gelir; bu testler kota açılınca yeniden yürütülmeden v1.1 için sesli akışta iyileşme iddia edilemez.

UAT'nin zorunlu 6 kabul kriterinin (AC-01.1, 03.1, 03.2, 04.1, 05.1, 06.1) her birinin en az bir otomatik birim/entegrasyon testi her iki sürümde Pass. Sesli sistem testlerinde v1.0'da AC-01.1 ve AC-06.1 geçti; AC-03.1 (TC-S-03), AC-04.1 (TC-S-04) ve AC-05.1 (TC-S-05) Fail. UAT henüz yapılmadı.

## 4. Kod kapsamı

| | v1.0 | v1.1 | Eşik |
|---|---|---|---|
| Deyim | %91,8 (1728/1882) | %92,4 (1793/1941) | ≥ %80 |
| Dal | %82,1 (345/420) | %84,2 (372/442) | ≥ %70 |

## 5. Hatalar

| | v1.0 | v1.1 |
|---|---|---|
| KSLOC (Radon) | 2,273 | 2,339 (son aday) |
| Bu sürümün testlerinde bulunan hata | 8 (BUG-01…05; BUG-07, 08, 09 sesli testlerde) | 1 (BUG-06) |
| **Hata yoğunluğu (hata / KSLOC)** | **3,52** | **0,43** |
| Severity (C / H / M / L) | 0 / 2 / 5 / 1 | 0 / 0 / 1 / 0 |
| Düzeltilen (yeni testi geçen) | 8 / 8 | 1 / 1 |
| Bulan testle gerçek serviste retest'i geçen | 5 / 8 | 0 / 1 |
| **Düzeltme oranı (toplam)** | | **%100** (9/9) |
| **Kapanma oranı (bulan testle retest dahil)** | | **%55,6** (5/9) |
| Açık (düzeltilmemiş) | | 0; BUG-06…09'un gerçek servisli retest'i Groq kotası açılınca |

- BUG-06'nın kaynağı v1.0 kodunda da vardı; v1.1 testinde bulunduğu için v1.1 satırında sayıldı. v1.0 koduna ait bulunan hata 9 alınırsa v1.0 hata yoğunluğu 3,96 hata/KSLOC olur.
- Dokuz hatanın sekizi sohbet katmanında (`chat/`, `web/chat_routes.py`), biri (BUG-07) arama modülünde (`domain/search.py`). Dördü (BUG-02, 06, 08, 09) modelin araç seçimi veya tarih yorumu gibi yalnızca gerçek LLM'de görülen davranışlardan doğuyor.
- "Kapanma": düzeltme v1.1 dalında ve retest geçti (Issue etiketi "durum: resolved"); Issue'lar PR #9 `main`'e birleşince kapanır. BUG-06…09 ikinci adayda (`16f0ccf`) düzeltildi; yeni testleri geçti, hatayı bulan testlerle gerçek servisli retest'i bekliyor.
- Birleştirmeden önce kod incelemesinde 16 bulgu (5'i onay şartı), CI statik analizinde 7 Ruff bulgusu ve 1 yüksek karmaşıklık yakalandı; bunlar sürüme girmediği için hata yoğunluğuna dahil değildir.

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

v1.1, hata düzeltmeleri ve CR-01'le birlikte otomatik testlerde Pass oranını, kod kapsamını ve NFR-06 sonucunu iyileştirdi; regresyonda geçen hiçbir otomatik test kalmadı. Sesli sistem testleri (yapay ses) v1.0'da 4 başarısızlık ve 3 yeni hata ortaya çıkardı; v1.1'deki sesli testlerin çoğu kota yüzünden Blocked. En zayıf ölçüler sesli akış, NFR-06 ve insan gerektiren testlerdir (NFR-05, NFR-08). Hata yoğunluğunun sohbet katmanında toplanması, bu modüldeki değişikliklerde gerçek servisli ölçümlerin (NFR-02, NFR-06) regresyona her zaman dahil edilmesini gerektiriyor.
