# V&V Summary Report

<div class="subtitle">EmlakAsistan — Doğrulama ve geçerleme özeti, v1.0 ve v1.1</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | EA-VVSR |
| Sürüm | 1.0 (UAT öncesi durum) |
| Tarih | 12.12.2026 |
| Hazırlayan | Cemil Can Öz, Cahit DOĞAN |
| Ürün | EmlakAsistan: Türkçe sesli emlak randevu asistanı ve danışman paneli |
| İşveren ekibi | Ahmet Sudeys Soylu, Hakan İslam Özdoğan |
| Sürümler | v1.0 (`b9de491`), v1.1 aday (`8769d6c`, PR #9) |

</div>

[TOC]

## 1. Özet

EmlakAsistan, SRS v2'deki 16 fonksiyonel ve 9 fonksiyonel olmayan gereksinime göre geliştirildi ve kod yazılmadan önce hazırlanan test planına (STP) göre doğrulandı. v1.0'dan sonra gerçek servislerle yapılan ölçümlerde 5 hata bulundu; v1.1'de beşi test önce yaklaşımıyla düzeltildi, bir değişiklik talebi (CR-01) uygulandı ve retest/regresyon yapıldı. v1.1 testlerinde 1 yeni hata (BUG-06), v1.0 üzerinde yapay sesle yürütülen sesli sistem testlerinde 3 yeni hata (BUG-07, 08, 09) bulundu; dördü de ikinci adayda (`16f0ccf`) test önce düzeltildi, gerçek servisli retest'leri Groq kotası açılınca yapılacak.

| Ana sonuç | v1.0 | v1.1 |
|---|---|---|
| Yürütülen test / katalog | 137 / 139 | 145 / 154 (6 Blocked) |
| Pass oranı | %96,4 | %98,6 |
| Deyim / dal kapsamı | %91,8 / %82,1 | %92,4 / %84,2 |
| Açık hata (düzeltilmemiş) | 5 | 0 (4'ünün gerçek servisli retest'i bekliyor) |
| NFR-06 (uydurma bilgi sıfır) | Fail (17/30) | Fail (1/30) |
| UAT | Yapılmadı | — |

## 2. Yapılan V&V faaliyetleri

| Faaliyet | Tür | Çıktı |
|---|---|---|
| Gereksinim incelemesi ve yorumları (Y-01…Y-18), risk analizi (19 risk) | Doğrulama (statik) | `02_Test_Planning/Technical_Decisions.pdf`, `Risk_Analysis.xlsx` |
| Test planı ve tasarımı (EP, BVA, karar tablosu, durum geçişi, hata tahmini); kod öncesi commit `cda6918` | Planlama | `Software_Test_Plan.pdf`, `Test_Design.pdf`, `Test_Cases.xlsx`, `Traceability_Matrix.xlsx` |
| Kod incelemesi: PR #2 ve #3, iki yönlü | Doğrulama (statik) | `04_Static_Verification/Code_Review_Report.pdf` |
| Statik analiz: Ruff, Bandit, Radon (CI) | Doğrulama (statik) | `04_Static_Verification/Static_Analysis_Report.pdf` |
| Birim, entegrasyon, sistem testleri (sesli olanlar yapay sesle); kapsam | Doğrulama (dinamik) | `05_Dynamic_Testing/*_Test_Report.pdf`, `Coverage_Report/` |
| NFR ölçümleri (k6, gerçek Groq, Piper) | Doğrulama / geçerleme | `System_Test_Report.pdf` |
| Hata yönetimi (GitHub Issues), CR, retest, regresyon | Bakım | `07_Defect_Management/` |
| UAT (işverenin kabul kriterleriyle, eşleştirilmiş grup) | Geçerleme | `06_Validation/UAT_Report.pdf` (**henüz yapılmadı**) |

## 3. Çıkış kriterleri (STP 12.2)

| Kriter | Durum | Açıklama |
|---|---|---|
| 1. Bütün FR/NFR en az bir tamamlanmış testle değerlendirilmiş | **Karşılanmadı** | Yürütme kapsamı v1.0'da %96 (24/25), v1.1'de %92 (23/25). NFR-05 (kullanılabilirlik) yürütülmedi; NFR-01 v1.0'da ölçüldü (Pass), v1.1'de tekrarlanmadı |
| 2. Açık Critical hata yok; açık High hatalar gerekçeli | **Karşılandı** | Düzeltilmemiş hata yok; BUG-06…09 (Medium) gerçek servisli retest bekliyor |
| 3. Yürütülen testlerin ≥ %95'i Pass | **Karşılandı** | v1.0 %96,4, v1.1 %98,6 |
| 4. Deyim ≥ %80, dal ≥ %70 | **Karşılandı** | %92,4 / %84,2 |
| 5. UAT kararı "Kabul" veya "Koşullu kabul" | **Bekliyor** | UAT yapılmadı |

## 4. Hata ve değişiklik özeti

| ID | Severity / Priority | Bulan test | Durum |
|---|---|---|---|
| BUG-01 (#4) sayılar bölünüyor | High / P2 | TC-N-06 | Resolved, retest Pass (v1.1) |
| BUG-02 (#5) tek kelime cevap | Medium / P2 | TC-N-06 | Resolved, retest Pass |
| BUG-03 (#6) "Bina" → 1000 | High / P1 | TC-N-02 | Resolved, retest Pass |
| BUG-04 (#7) soru yutuluyor | Medium / P2 | TC-N-02 | Resolved, retest Pass |
| BUG-05 (#8) özür seslendirilmiyor | Low / P4 | TC-N-07 | Resolved, retest Pass |
| BUG-06 (#10) grounding meşru sayıları engelliyor | Medium / P3 | TC-N-02 (v1.1), sesli testler | Resolved, retest bekliyor |
| BUG-07 (#11) semt ekli söylenince arama boş | Medium / P2 | TC-S-02 (sesli) | Resolved, retest bekliyor |
| BUG-08 (#12) taşımada telefon teyidi döngüsü | Medium / P2 | TC-S-05 (sesli) | Resolved, retest bekliyor |
| BUG-09 (#13) gün adı yanlış tarihe çevriliyor | Medium / P2 | TC-S-12 (sesli) | Resolved, retest bekliyor |
| CR-01 uç uca müsait aralıklar | Değişiklik talebi | Y-02 | Uygulandı (v1.1) |

Hata yoğunluğu v1.0'da 3,52, v1.1'de 0,43 hata/KSLOC; düzeltme oranı %100, bulan testle retest dahil kapanma oranı %55,6 (Quality_Metrics_Report).

## 5. Kalan riskler

| Risk | Etki | Önerilen işlem |
|---|---|---|
| NFR-06 ölçütü karşılanmıyor (S26) | Yorum sorusunda asistan devretmek yerine ilanı okuyor; değerlendirme verisinde "3+1" izinli değil | Senaryo verisinin işverenle birlikte gözden geçirilmesi; yorum/değer soruları için devir kuralı (FR-11) değerlendirmesi |
| BUG-06…09'un gerçek servisli retest'i yapılmadı | Düzeltmeler sahte modelle test edildi; gerçek modelin davranışı (ör. gün tablosunu kullanması, taşıma aracını seçmesi) henüz doğrulanmadı | Groq kotası açılınca NFR-06, NFR-02 tekrarı ve v1.1 sesli sistem testleri; sonuçlar Issue'lara ve bu rapora |
| Sesli testler yapay sesle yapıldı; v1.1'de 6'sı Blocked | Gerçek kullanıcı sesiyle davranış bilinmiyor; çok sıfırlı telefonlar sesle zor tanınıyor | UAT ve insanla sesli denemeler; kota açılınca v1.1 sesli testlerinin tekrarı; telefon için yazılı giriş seçeneğinin öne çıkarılması |
| NFR-05, NFR-08, UAT yapılmadı | Ürünün gerçek kullanıcıyla geçerlemesi eksik; tanıma doğruluğu bilinmiyor (gözlem: "3+1" → "3-1", "Ada parsel" → "Adaparsen") | Sunumdan önce yürütülmesi; sonuçlar bu rapora eklenir |
| Gerçek servis ölçümleri tek koşu | LLM aynı soruda farklı yol izleyebiliyor | Kritik ölçümlerin tekrarlanması |
| Sohbet katmanında karmaşıklık artışı | Bakım | `_anlasilan_tur` yeniden düzenlenmesi |

## 6. Teslim değerlendirmesi

v1.1, v1.0'a göre otomatik testlerde, kod kapsamında ve NFR-06'da iyileşmiştir ve regresyon göstermemiştir. Ancak yapay sesli sistem testleri sesli akışta 4 başarısızlık ve 3 yeni hata (BUG-07…09) ortaya çıkardı, v1.1'in sesli testleri kota yüzünden tamamlanamadı, STP'nin iki çıkış kriteri (gereksinim yürütme kapsamı ve UAT) karşılanmadı ve NFR-06 Fail. Bu nedenle **bu tarihte nihai kabul önerilmez**. Önerilen karar: BUG-06…09 düzeltmeleri ikinci adaya alındı; gerçek servisli retest (NFR-06 ve sesli testler), UAT ve kullanılabilirlik testi tamamlandıktan sonra **koşullu kabul**. Bu rapor UAT sonuçlarıyla güncellenecektir.

## 7. Onay

| Rol | Ad | İmza / tarih |
|---|---|---|
| Geliştirici ve QA | Cahit DOĞAN | |
| Geliştirici ve QA | Cemil Can Öz | |
