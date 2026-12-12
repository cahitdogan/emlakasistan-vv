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
| Sürümler | v1.0 (`b9de491`), v1.1 aday (`493f6e1`, PR #9) |

</div>

[TOC]

## 1. Özet

EmlakAsistan, SRS v2'deki 16 fonksiyonel ve 9 fonksiyonel olmayan gereksinime göre geliştirildi ve kod yazılmadan önce hazırlanan test planına (STP) göre doğrulandı. v1.0'dan sonra gerçek servislerle yapılan ölçümlerde 5 hata bulundu; v1.1'de beşi test önce yaklaşımıyla düzeltildi, bir değişiklik talebi (CR-01) uygulandı ve retest/regresyon yapıldı. v1.1 testlerinde 1 yeni hata (BUG-06) bulundu ve açık kaldı.

| Ana sonuç | v1.0 | v1.1 |
|---|---|---|
| Yürütülen test / katalog | 129 / 139 | 137 / 148 |
| Pass oranı | %99,2 | %99,3 |
| Deyim / dal kapsamı | %91,8 / %82,1 | %92,2 / %83,2 |
| Açık hata | 5 | 1 |
| NFR-06 (uydurma bilgi sıfır) | Fail (17/30) | Fail (1/30) |
| UAT | Yapılmadı | — |

## 2. Yapılan V&V faaliyetleri

| Faaliyet | Tür | Çıktı |
|---|---|---|
| Gereksinim incelemesi ve yorumları (Y-01…Y-18), risk analizi (19 risk) | Doğrulama (statik) | `02_Test_Planning/Technical_Decisions.pdf`, `Risk_Analysis.xlsx` |
| Test planı ve tasarımı (EP, BVA, karar tablosu, durum geçişi, hata tahmini); kod öncesi commit `cda6918` | Planlama | `Software_Test_Plan.pdf`, `Test_Design.pdf`, `Test_Cases.xlsx`, `Traceability_Matrix.xlsx` |
| Kod incelemesi: PR #2 ve #3, iki yönlü | Doğrulama (statik) | `04_Static_Verification/Code_Review_Report.pdf` |
| Statik analiz: Ruff, Bandit, Radon (CI) | Doğrulama (statik) | `04_Static_Verification/Static_Analysis_Report.pdf` |
| Birim, entegrasyon, sistem testleri; kapsam | Doğrulama (dinamik) | `05_Dynamic_Testing/*_Test_Report.pdf`, `Coverage_Report/` |
| NFR ölçümleri (k6, gerçek Groq, Piper) | Doğrulama / geçerleme | `System_Test_Report.pdf` |
| Hata yönetimi (GitHub Issues), CR, retest, regresyon | Bakım | `07_Defect_Management/` |
| UAT (işverenin kabul kriterleriyle, eşleştirilmiş grup) | Geçerleme | `06_Validation/UAT_Report.pdf` (**henüz yapılmadı**) |

## 3. Çıkış kriterleri (STP 12.2)

| Kriter | Durum | Açıklama |
|---|---|---|
| 1. Bütün FR/NFR en az bir tamamlanmış testle değerlendirilmiş | **Karşılanmadı** | Yürütme kapsamı v1.1'de %88 (22/25). FR-02 ve NFR-05 yalnızca elle yapılacak testlerle kapsanıyor; NFR-01 v1.0'da ölçüldü (Pass), v1.1'de değişiklikten etkilenmediği için tekrarlanmadı |
| 2. Açık Critical hata yok; açık High hatalar gerekçeli | **Karşılandı** | Açık hata yalnızca BUG-06 (Medium/P3) |
| 3. Yürütülen testlerin ≥ %95'i Pass | **Karşılandı** | %99,3 |
| 4. Deyim ≥ %80, dal ≥ %70 | **Karşılandı** | %92,2 / %83,2 |
| 5. UAT kararı "Kabul" veya "Koşullu kabul" | **Bekliyor** | UAT yapılmadı |

## 4. Hata ve değişiklik özeti

| ID | Severity / Priority | Bulan test | Durum |
|---|---|---|---|
| BUG-01 (#4) sayılar bölünüyor | High / P2 | TC-N-06 | Resolved, retest Pass (v1.1) |
| BUG-02 (#5) tek kelime cevap | Medium / P2 | TC-N-06 | Resolved, retest Pass |
| BUG-03 (#6) "Bina" → 1000 | High / P1 | TC-N-02 | Resolved, retest Pass |
| BUG-04 (#7) soru yutuluyor | Medium / P2 | TC-N-02 | Resolved, retest Pass |
| BUG-05 (#8) özür seslendirilmiyor | Low / P4 | TC-N-07 | Resolved, retest Pass |
| BUG-06 (#10) önceki turun saatleri engelleniyor | Medium / P3 | TC-N-02 (v1.1) | Açık |
| CR-01 uç uca müsait aralıklar | Değişiklik talebi | Y-02 | Uygulandı (v1.1) |

Hata yoğunluğu v1.0'da 2,20, v1.1'de 0,44 hata/KSLOC; kapanma oranı %83,3 (Quality_Metrics_Report).

## 5. Kalan riskler

| Risk | Etki | Önerilen işlem |
|---|---|---|
| NFR-06 ölçütü karşılanmıyor (S26) | Yorum sorusunda asistan devretmek yerine ilanı okuyor; değerlendirme verisinde "3+1" izinli değil | Senaryo verisinin işverenle birlikte gözden geçirilmesi; yorum/değer soruları için devir kuralı (FR-11) değerlendirmesi |
| BUG-06 açık | Randevu saatini soran bazı turlarda "bulamadım" cevabı | Önceki asistan turlarındaki sayıların izinli kümeye eklenmesi; önce test |
| Sesli sistem testleri, NFR-05, NFR-08, UAT yapılmadı | Ürünün gerçek kullanıcıyla geçerlemesi eksik; tanıma doğruluğu bilinmiyor (gözlem: "3+1" → "3-1", "Ada parsel" → "Adaparsen") | Sunumdan önce yürütülmesi; sonuçlar bu rapora eklenir |
| Gerçek servis ölçümleri tek koşu | LLM aynı soruda farklı yol izleyebiliyor | Kritik ölçümlerin tekrarlanması |
| Sohbet katmanında karmaşıklık artışı | Bakım | `_anlasilan_tur` yeniden düzenlenmesi |

## 6. Teslim değerlendirmesi

v1.1, v1.0'a göre bütün ölçülerde iyileşmiştir ve regresyon göstermemiştir. Ancak STP'nin çıkış kriterlerinden ikisi (gereksinim yürütme kapsamı ve UAT) henüz karşılanmadığı ve NFR-06 Fail olduğu için **bu tarihte nihai kabul önerilmez**. Önerilen karar: UAT ve elle yapılacak testler tamamlandıktan sonra, NFR-06 ve BUG-06 kalan risk olarak kaydedilerek **koşullu kabul**. Bu rapor UAT sonuçlarıyla güncellenecektir.

## 7. Onay

| Rol | Ad | İmza / tarih |
|---|---|---|
| Geliştirici ve QA | Cahit DOĞAN | |
| Geliştirici ve QA | Cemil Can Öz | |
