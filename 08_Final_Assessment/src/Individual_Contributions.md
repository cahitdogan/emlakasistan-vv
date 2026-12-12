# Individual Contributions

<div class="subtitle">EmlakAsistan — Ekip üyelerinin katkıları</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | EA-IC |
| Sürüm | 1.0 (taslak; her üye kendi bölümünü yazar ve onaylar) |
| Tarih | 12.12.2026 |
| Ekip | Cahit DOĞAN, Cemil Can Öz (geliştirici ve QA) |

</div>

## 1. Depodaki iz (git ve GitHub'dan)

| Çıktı | Cahit DOĞAN | Cemil Can Öz |
|---|---|---|
| İşveren belgelerinin alınması | `4c853fe` | |
| Gereksinim yorumları, teknik kararlar, risk analizi | `1ba96c0` | |
| STP, test tasarımı, test case'ler, RTM, test verisi (kod öncesi) | `cda6918` | |
| Proje iskeleti ve CI | PR #1 (`d7de591`) | |
| Domain kuralları, veritabanı, randevu/aralık servisleri, panel | | PR #2 (`eee24d2`, `c43d227`, `5131fde`) |
| Sohbet ve ses katmanı, değerlendirme betikleri, sistem testleri | PR #3 (`b110f42`, `870efef`, `1a8e1f2`) | |
| Kod incelemesi | PR #2'nin incelemesi (9 bulgu) | PR #3'ün incelemesi (7 bulgu) |
| v1.0 test yürütme, NFR-01/02/06/07/09 ölçümleri, BUG-01…05 kayıtları | `7e77ed2`…`e63cd16` | |
| v1.1: BUG-01…05 düzeltmeleri (test önce), CR-01, retest/regresyon, NFR-02/06/07/09 yeniden ölçümü, BUG-06 kaydı | | PR #9 (`5820fd8`…`cc8682e`) |
| Raporlar: Code Review, Static Analysis, Unit/Integration/System, Change Request, Regression, Bug Report, Quality Metrics, V&V Summary (taslak) | | Bu belgeyle aynı commit |
| Sesli sistem testleri, TC-N-05, TC-N-08, UAT | _yapılacak_ | _yapılacak_ |

## 2. Cemil Can Öz

_Taslak; Cemil Can Öz kendi cümleleriyle düzenleyecek._

- **Geliştirme:** Randevu kuralları (BR-01…BR-06) ve Y kararları için saf domain modülü; randevu, taşıma, iptal ve müsait aralık servisleri; çift randevuyu engelleyen dilim tablosu; danışman ve yönetici paneli. v1.1'de sohbet katmanındaki beş hatanın düzeltmesi ve CR-01 (uç uca aralıklar).
- **Test:** PR #2'deki birim ve entegrasyon testleri (eş zamanlılık, taşıma geri alma, erişim matrisi) ve incelemeden sonra eklenen TC-I-02b, 02c, 12b, 21b. v1.1'de TC-U-94…100, TC-I-22, TC-I-23; v1.1 retest ve regresyon; NFR-02, 06, 07, 09 ölçümlerinin tekrarı.
- **İnceleme:** PR #3'te 7 bulgu (2'si onay şartı: büyük "İ" ile devir kaçması, devir önerisi bayrağı).
- **Hata yönetimi:** BUG-01…05'in düzeltilmesi ve retest'i, BUG-06'nın bulunup kaydedilmesi, Bug_Report ve Regression raporu.

## 3. Cahit DOĞAN

_Cahit DOĞAN kendi katkısını buraya yazacak._
