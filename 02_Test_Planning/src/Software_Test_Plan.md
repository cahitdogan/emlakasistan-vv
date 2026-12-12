# Software Test Plan

<div class="subtitle">EmlakAsistan — Türkçe sesli emlak randevu asistanı</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | EA-STP |
| Sürüm | 1.0 (ilk STP, kod geliştirmeden önce) |
| Tarih | 12.12.2026 |
| Hazırlayan | Cahit DOĞAN, Cemil Can Öz (geliştirici ve QA ekibi) |
| İşveren ekibi | Ahmet Sudeys Soylu, Hakan İslam Özdoğan |
| Dayandığı standartlar | ISO/IEC/IEEE 29119-3 (test dokümantasyonu), 29119-4 (test teknikleri), IEEE 1012 (V&V), ISO/IEC 25010 (kalite özellikleri). Ders yönergesine göre uyarlanmıştır. |

</div>

**Revizyon geçmişi**

| Sürüm | Tarih | Açıklama | Hazırlayan |
|---|---|---|---|
| 1.0 | 12.12.2026 | İlk STP; kod geliştirmeden önce GitHub'a kaydedildi | C. DOĞAN, C. C. Öz |

[TOC]

## 1. Giriş

### 1.1 Amaç

Bu plan, EmlakAsistan'ın v1.0 ve v1.1 sürümlerinin nasıl doğrulanacağını (verification) ve geçerleneceğini (validation) tanımlar. Kapsamı, test seviyelerini, stratejiyi, araçları, ortamı, veriyi, takvimi, rolleri, riskleri, giriş/çıkış kriterlerini ve hata yönetimini belirler.

### 1.2 Test edilecek ürün

EmlakAsistan, emlak ofisinin web sitesinde müşteriyle Türkçe sesli konuşan, ilanı numara veya tariften tanıyan, ilan sorularını veritabanından cevaplayan ve danışmanın panelde işaretlediği müsait aralıklara gösterim randevusu veren bir web uygulamasıdır. Danışman ve yönetici için web paneli vardır. Üç rol (müşteri, danışman, yönetici) ve beş modül (Ses, Sohbet, İlan arama, Randevu, Panel) içerir.

### 1.3 Referanslar

| Belge | Sürüm | Konum |
|---|---|---|
| Project Vision | v1.1 | `01_Requirements/Project_Vision.pdf` |
| SRS | v2 | `01_Requirements/SRS.pdf` |
| User Stories ve Acceptance Criteria | v1.0 | `01_Requirements/User_Stories.pdf` |
| Use Case Specifications | v1.0 | `01_Requirements/Use_Case_Specs.pdf` |
| Requirements Review (işveren) | 04.12.2026 | `01_Requirements/Requirements_Review.pdf` |
| Gereksinim Yorumları ve Teknik Kararlar | v1.0 | `02_Test_Planning/Technical_Decisions.pdf` |
| Test Design Specification | v1.0 | `02_Test_Planning/Test_Design.pdf` |
| Risk analizi | v1.0 | `02_Test_Planning/Risk_Analysis.xlsx` |
| Test case'ler ve yürütme kaydı | v1.0 | `02_Test_Planning/Test_Cases.xlsx` |
| İzlenebilirlik matrisi | v1.0 | `02_Test_Planning/Traceability_Matrix.xlsx` |

### 1.4 Terimler

| Terim | Anlamı |
|---|---|
| Sahte servis (fake) | Gerçek LLM, STT veya TTS yerine testte kullanılan, önceden belirlenmiş cevap, hata veya gecikme üreten sınıf (SRS 2.4) |
| FixedClock | Testlerde "şimdi"yi sabitleyen saat bileşeni (Technical_Decisions 4.5) |
| G | Test tasarımlarında referans gün (bir Pazartesi) |
| Y-xx | Technical_Decisions belgesindeki gereksinim yorumu |
| TC-U / TC-I / TC-S / TC-N | Unit / Integration / System fonksiyonel / System fonksiyonel olmayan test case |

## 2. Test amaçları

1. SRS v2'deki {{REQ_COUNT}} için en az bir uygun testi tasarlamak ve yürütmek (gereksinim kapsamı %100).
2. İş kurallarının sınırlarını ve kombinasyonlarını sistematik tekniklerle (EP, BVA, karar tablosu, durum geçişi) doğrulamak.
3. Ürünün en önemli kalite özelliği olan güvenilirliği (Vision Bölüm 4) kanıtlamak: çift randevu yok, müsait aralık dışı randevu yok, uydurma bilgi yok.
4. Fonksiyonel olmayan gereksinimleri (performans, güvenlik, kullanılabilirlik, hata toleransı, tanıma doğruluğu) ölçülebilir hedeflerle test etmek.
5. Bağımsız UAT ile ürünün işverenin kabul kriterlerini karşıladığını göstermek (geçerleme).
6. v1.0'dan v1.1'e geçişte değişikliğin mevcut işlevleri bozmadığını regresyon testiyle göstermek.
7. Deyim kapsamı ≥ %80 ve dal kapsamı ≥ %70 hedefini uygulama kodunda tutturmak.

## 3. Kapsam

### 3.1 Test edilecek özellikler

| Modül | Gereksinimler |
|---|---|
| Ses | FR-01, FR-15, NFR-02, NFR-08 |
| Sohbet | FR-02, FR-03, FR-06, FR-11, FR-14, NFR-06, NFR-07, NFR-09 |
| İlan arama | FR-03, FR-04, FR-05, BR-05, NFR-01 |
| Randevu | FR-07, FR-08, FR-09, FR-10, BR-01…BR-04 |
| Panel | FR-12, FR-13, FR-16, BR-06, NFR-03, NFR-05 |
| Ortak | NFR-04 (bütün uç noktalar), SRS 2.4 kısıtları (KVKK, sahte servis, kanal ayrımı) |

### 3.2 Kapsam dışı

| Konu | Gerekçe |
|---|---|
| Sözleşme, ödeme, pazarlık, ilan girişi, telefon hattı, WhatsApp, hatırlatma, dış takvim | Vision ve SRS 1.2'de ürün kapsamı dışı |
| Gerçek müşteri verisiyle canlı kullanım | Vision 2; yalnızca örnek veri |
| Transkriptlerin 12 ay sonra silinmesi (SRS 6.3) | Proje süresinde gözlemlenemez; silme işi birim testiyle sınanır, takvimli çalışma inceleme (inspection) ile doğrulanır |
| Üçüncü taraf servislerin (Groq, Piper) iç doğruluğu | Yalnızca bizim entegrasyonumuz ve ürün düzeyindeki etkisi (NFR-02, NFR-08) ölçülür |
| Yük altında gerçek LLM/STT performansı | NFR-01 sahte servislerle tanımlıdır; ücretsiz kota yük testine uygun değildir |
| Gerçek ortama veya üçüncü taraf sistemlere güvenlik testi | Yönerge gereği güvenlik testleri yalnızca kendi yerel test ortamımızda yapılır |

## 4. Test seviyeleri

{{TC_LEVEL_TABLE}}

| Seviye | Odak | Ortam ve yöntem | Sorumlu |
|---|---|---|---|
| Unit | İş kuralları (BR-01…BR-06), doğrulayıcılar, öneri ve arama algoritmaları, durum makineleri, sayı normalleştirici, grounding kontrolü | pytest, FixedClock, bellek içi SQLite; dış servis yok | Kodu yazan geliştirici |
| Integration | API + veritabanı + sahte servisler; modüller arası veri akışı, işlem bütünlüğü, eş zamanlılık, hata yayılımı, erişim kontrolü | pytest + FastAPI TestClient, geçici SQLite dosyası | Her iki üye |
| System (fonksiyonel) | Kullanıcı gözünden uçtan uca akışlar; use case normal/alternatif/istisnai akışları | Çalışan uygulama. Panel akışları Playwright ile otomatik; sesli akışlar gerçek servislerle elle yürütülür, ekran kaydı kanıt olarak saklanır. | Her iki üye |
| System (NFR) | NFR-01…NFR-09 ölçüm koşullarıyla | k6, pytest, değerlendirme betikleri, kullanılabilirlik oturumları | Bölüm 10'a göre |
| UAT | İşverenin kabul kriterleri; zorunlu AC-01.1, AC-03.1, AC-03.2, AC-04.1, AC-05.1, AC-06.1 ve en az 6 senaryo | Ders sorumlusunun eşleştirdiği değerlendirici grup; geliştirici yönlendirmesi yok | Değerlendirici grup; koordinasyon bizde |
| Regression | v1.1 değişikliğinden etkilenebilecek mevcut işlevler; en az 5 mevcut test yeniden yürütülür | Seçim kuralı Bölüm 5.6 | Her iki üye |

## 5. Test stratejisi

### 5.1 Risk tabanlı önceliklendirme

Her gereksinimin hata olasılığı ve etkisi 1-5 ölçeğinde puanlanmıştır (`Risk_Analysis.xlsx`, "Gereksinim Önceliği" sayfası). Yüksek riskli gereksinimlerin testleri her seviyede önce tasarlanır ve önce yürütülür. Her yüksek riskli gereksinim için en az bir pozitif ve bir negatif test vardır.

{{REQ_PRIORITY_TABLE}}

### 5.2 Test tasarım teknikleri

Teknikler ve tasarım tabloları `Test_Design.pdf` içindedir. Test case'lerin tekniklere dağılımı:

{{TC_TECHNIQUE_TABLE}}

### 5.3 Test edilebilirlik için mimari kararlar

- **Sahte servisler:** LLM, STT ve TTS arayüzlerinin sahte sürümleri başarılı, hata ve zaman aşımı modlarında çalışır. Otomatik testler ve CI hiçbir gerçek servise bağlanmaz (SRS 2.4).
- **Enjekte edilebilir saat:** Bütün zaman kuralları `Clock` üzerinden okunur. Testlerde FixedClock ile saniye hassasiyetinde sınır değerler denenir.
- **Kurallar LLM'den bağımsız:** BR-01…BR-06 ve Y kararları saf Python `domain` modülündedir; birim testleri LLM olmadan yazılır.
- **Yazılı girdi:** Asistan API'si metin de kabul eder; entegrasyon ve değerlendirme testleri sesle uğraşmadan çalışır (SRS 6.2).
- **Veritabanı kısıtı:** Çakışma kuralı yarım saatlik dilim tablosunda UNIQUE kısıtla da korunur; eş zamanlılık testi bu kısıtı doğrular.

### 5.4 Otomasyon ve CI

- Her push ve Pull Request'te GitHub Actions şu işleri çalıştırır: Ruff (lint), Radon (karmaşıklık raporu), Bandit (güvenlik statik analizi), unit ve integration testleri, coverage ölçümü (deyim + dal) ve kapsam eşiği kontrolü.
- Sistem testlerinden Playwright ile otomatikleştirilenler ve NFR-01 k6 testi yerel olarak çalıştırılır; çıktıları rapora eklenir.
- Gerçek servis gerektiren NFR-02, NFR-06, NFR-08, NFR-09 ölçümleri ücretsiz kota nedeniyle elle başlatılır; betikleri depodadır ve sonuç dosyaları saklanır.
- Yönerge gereği en az bir başarısız CI çalıştırması gösterilir. Doğal bir başarısızlık olmazsa `ci-demo-failure` dalında kasıtlı olarak başarısız bir test eklenir ve açıkça etiketlenir.

### 5.5 Statik doğrulama

- **Code Review:** Her öğrenci diğerinin en az bir Pull Request'ini inceler. Kontrol listesi: algoritmik doğruluk, okunabilirlik, modülerlik, tekrar, hata yönetimi, güvenlik. Bulgular, geliştirici yanıtı ve kapanış commit'i rapora eklenir.
- **Statik analiz:** Ruff, Radon (cyclomatic complexity, maintainability index, LOC) ve Bandit kullanılır. En az üç metrik raporlanır. Sorunlar önceliklendirilir, düzeltilir ve aynı araç ve ayarlarla önce/sonra karşılaştırılır.

### 5.6 Yeniden test ve regresyon

- **Retest:** Düzeltilen her hata, onu bulan testle ve aynı veriyle yeniden yürütülür. Sonuç ayrı satıra yazılır.
- **Regresyon seçimi:** (1) Change Request'in etkilediği modüllere bağlı bütün otomatik testler, (2) yüksek riskli gereksinimlerin sistem testleri, (3) UAT'deki zorunlu 6 kabul kriterine karşılık gelen testler. En az 5 mevcut test yeniden yürütülür; tam otomatik takım ayrıca CI'da her commit'te çalışır.
- Önce/sonra sonuçları, yeni hatalar ve kalan riskler `Regression_Test_Report.pdf` içinde karşılaştırılır.

### 5.7 Yürütme kaydı

Her yürütme `Test_Cases.xlsx` dosyasının "Yürütme Kaydı" sayfasına yazılır: Test ID, sürüm ve commit, tarih, gerçek sonuç, durum (Pass / Fail / Blocked / Not Run), kanıt bağlantısı ve varsa Bug ID. Aynı testin farklı sürümlerdeki sonuçları ayrı satırlardadır. Otomatik testlerin ham çıktıları (pytest JUnit XML, coverage XML/HTML, k6 özeti) değiştirilmeden saklanır.

## 6. Araçlar

| Amaç | Araç |
|---|---|
| Birim ve entegrasyon testi | pytest, FastAPI TestClient (httpx) |
| Kapsam | coverage.py / pytest-cov (`--cov-branch`) |
| Sistem testi (panel) | Playwright for Python (Chromium) |
| Performans | k6 |
| Statik analiz | Ruff, Radon, Bandit |
| CI | GitHub Actions |
| Hata yönetimi | GitHub Issues (etiketler, şablon), proje panosu |
| Tanıma ve uydurma ölçümü | Kendi değerlendirme betikleri (`eval/`), jiwer (WER) |
| Belge ve tablo üretimi | python-markdown + Chrome headless, openpyxl, Graphviz |

## 7. Test ortamı ve sürümler

| Bileşen | Geliştirme ve sistem testi ortamı | CI ortamı |
|---|---|---|
| İşletim sistemi | macOS 26.3 (Apple Silicon) | ubuntu-latest (GitHub Actions) |
| Python | 3.13 | 3.13 |
| Veritabanı | SQLite 3 (dosya) | SQLite 3 (geçici dosya / bellek) |
| Tarayıcı | Chrome 158 (birincil); Edge, Firefox, Safari uyumluluk kontrolü (R-16) | Playwright Chromium (yalnız yerel) |
| k6 | 2.4.0 | — |
| Graphviz | 14.1 | — |
| STT | Groq `whisper-large-v3-turbo` (yalnızca elle yürütülen sistem ve NFR testleri) | Sahte |
| LLM | Groq `openai/gpt-oss-120b` (aynı) | Sahte |
| TTS | Piper, `tr_TR-dfki-medium` | Sahte |

Python bağımlılıklarının kesin sürümleri `03_Application/` altındaki kilit dosyasında sabitlenir. v1.0 ve v1.1 etiketleri, hangi sürümle test edildiğini commit düzeyinde belirler. Her elle yürütülen testte uygulama sürümü, commit SHA, tarayıcı ve dış servis modeli kayda geçer.

## 8. Test verisi yönetimi

| Veri | İçerik | Konum |
|---|---|---|
| Ortak seed | User Stories ortak test verisi (1024, 1025, 1026, 1030, 2051; D-1, D-2; yönetici) ve 45 ek ilan, toplam 50 ilan | `Test_Data/seed_ortak.json` |
| UAT verisi | `seed --uat` komutu ortak veriyi çalıştırıldığı ana göre üretir: önümüzdeki 14 günün Pzt-Cmt 09:00-18:00 aralıkları, 3 saat ve 1 saat sonraya randevular | Seed betiği |
| Performans verisi | 50 ilan, 200 randevu (NFR-01) | `Test_Data/perf_seed.json` |
| NFR-06/09 seti | 30 yazılı senaryo, ilgili ilan ve veritabanındaki doğru değer | `Test_Data/nfr06_senaryolar.json` |
| NFR-08 seti | 30 cümle × 2 konuşmacı = 60 WAV ve beklenen önemli bilgiler (JSON) | `Test_Data/nfr08/` |
| Kullanılabilirlik | Görev formu, katılımcı onay formu, sonuç tablosu | `Test_Data/usability/` |

- Gerçek kişisel veri kullanılmaz: ad ve telefonlar uydurmadır (ör. 0555 000 00 01). Ses kayıtları yalnızca iki ekip üyesine aittir ve yazılı izinle saklanır.
- Her otomatik test kendi veritabanını kurar ve siler; testler birbirine bağımlı değildir.
- API anahtarları depoda yer almaz (`.env`, `.gitignore`).

## 9. Takvim

| Sıra | Faaliyet | Çıktı | Tarih |
|---|---|---|---|
| 1 | Test planlama: kararlar, risk analizi, STP, test tasarımı, test case'ler, RTM | `02_Test_Planning/` (kod öncesi commit) | 12.12.2026 |
| 2 | Geliştirme ve birim/entegrasyon testleri, CI kurulumu | `03_Application/`, `.github/workflows/` | 12-13.12.2026 |
| 3 | Pull Request'ler, çapraz code review, statik analiz (önce) | `04_Static_Verification/` | 13.12.2026 |
| 4 | Sistem ve NFR testleri; v1.0 etiketi | `05_Dynamic_Testing/` | 14.12.2026 |
| 5 | Bağımsız UAT (değerlendirici grup) | `06_Validation/` | Ders sorumlusunun eşleştirmesine göre |
| 6 | Hata düzeltme, Change Request, v1.1 etiketi, retest ve regresyon, statik analiz (sonra) | `07_Defect_Management/` | UAT sonrası |
| 7 | Kalite metrikleri, V&V özeti, bireysel katkı, AI kullanım beyanı | `08_Final_Assessment/` | Regresyon sonrası |

## 10. Roller ve sorumluluklar

| Kişi | Geliştirme | Test sorumluluğu | Diğer |
|---|---|---|---|
| Cahit DOĞAN | Ses katmanı, STT/TTS/LLM adaptörleri ve sahteleri, sohbet servisi, sayı normalleştirici, grounding ve kısaltma | FR-01, FR-02, FR-03, FR-06, FR-11, FR-14, FR-15; NFR-02, NFR-06, NFR-07, NFR-08, NFR-09 | CI yapılandırması, hata yönetimi ve regresyon raporu |
| Cemil Can Öz | Domain kuralları, veritabanı ve dilim tablosu, randevu/aralık/arama servisleri, panel, kimlik doğrulama | FR-04, FR-05, FR-07, FR-08, FR-09, FR-10, FR-12, FR-13, FR-16; BR-01…BR-06; NFR-01, NFR-03, NFR-04, NFR-05 | Statik analiz raporu, UAT koordinasyonu |

- Her üye kendi GitHub hesabıyla commit ve Pull Request açar. Her üye diğerinin en az bir PR'ını inceler.
- Test case'i tasarlayan ile yürüten mümkün olduğunca farklı kişidir; sistem testlerinde her üye diğerinin modülünü test eder.
- UAT'yi ders sorumlusunun eşleştirdiği grup yürütür; biz yalnızca uygulamayı ve kurulum talimatını sağlarız, yürütme sırasında yönlendirme yapmayız.

## 11. Riskler

Tam tablo ve gereksinim bazlı öncelikler `Risk_Analysis.xlsx` dosyasındadır. O: olasılık (1-5), E: etki (1-5), skor = O × E.

<div class="landscape findings-risk" markdown="1">

{{RISK_TABLE}}

</div>

## 12. Giriş, çıkış, durdurma ve yeniden başlama kriterleri

### 12.1 Giriş kriterleri

| Seviye | Kriter |
|---|---|
| Bütün seviyeler | STP, test tasarımları, Test_Cases ve RTM GitHub'a kaydedilmiş; SRS v2 ve Technical_Decisions temel alınmış |
| Unit / Integration | İlgili modül derleniyor (import hatası yok); sahte servisler ve FixedClock hazır; CI çalışıyor |
| System | Bütün Must FR'lerin kodu ana dalda; unit ve integration testlerinin ≥ %90'ı geçiyor; `seed --uat` çalışıyor; açık Critical hata yok |
| UAT | v1.0 etiketlendi; sistem testleri yürütüldü ve sonuçları kaydedildi; README'de kurulum ve çalıştırma adımları değerlendirici grupça denenebilir durumda |
| Regression | Change Request onaylandı; düzeltme commit'i v1.1 adayı dalda |

### 12.2 Çıkış kriterleri

1. Bütün FR ve NFR'ler en az bir tamamlanmış testle değerlendirilmiş (gereksinim kapsamı %100).
2. Açık Critical hata yok; açık High hatalar gerekçeli olarak raporlanmış.
3. Yürütülen testlerin en az %95'i Pass.
4. Deyim kapsamı ≥ %80, dal kapsamı ≥ %70.
5. UAT kararı "Kabul" veya "Koşullu kabul".

Hedefler karşılanmazsa kalan riskler ve teslim kararı V&V Summary Report'ta gerekçelendirilir; başarısız sonuçlar gizlenmez.

### 12.3 Durdurma ve yeniden başlama kriterleri

| Durdurma kriteri | Yeniden başlama kriteri |
|---|---|
| Ana dalda CI kırmızı ve testlerin çalışmasını engelleyen bir hata var | Düzeltme birleştirildi ve CI yeşil |
| Bir Critical hata, ilgili seviyedeki testlerin %30'undan fazlasını Blocked bırakıyor | Hata Resolved; duman testi (TC-I-01, TC-I-12, TC-S-07) geçiyor |
| Gerçek servis (Groq) erişilemiyor veya kota doldu | Yalnızca gerçek servis gerektiren testler (sesli sistem testleri, NFR-02/06/08/09) durur; servis geri gelince veya yedek sağlayıcıya geçilince devam edilir. Diğer testler sürer. |
| Test verisi bozuldu | Seed yeniden yüklendi ve doğrulandı |

## 13. Hata yönetimi

- Hatalar **GitHub Issues** üzerinde, `bug` etiketli ve şablonlu kayıtlarla tutulur. Başlık biçimi: `BUG-xx: <kısa açıklama>`.
- Her kayıtta: Bug ID, ilgili gereksinim ve test ID, başlık, tespit edilen sürüm, ortam, yeniden üretim adımları, beklenen ve gerçek sonuç, severity, priority, sorumlu, durum, kanıt, kök neden (biliniyorsa), düzeltme commit'i, düzeltilen sürüm, yeniden test sonucu.
- **Severity:** Critical (çift randevu, müsait aralık dışı randevu, uydurma bilgi, yetkisiz erişim, veri kaybı) · High (ana akış bozuk, geçici çözüm yok) · Medium (işlev kısmen bozuk, geçici çözüm var) · Low (kozmetik).
- **Priority:** P1 hemen · P2 bu sürümde · P3 sonraki sürüm · P4 zaman kalırsa.
- **Akış:** New → Assigned → In Progress → Resolved → Retest → Closed; yeniden test başarısızsa Reopened. Durum, Issue etiketleri ve proje panosuyla izlenir.
- `Bug_Report.xlsx`, Issue bağlantılarıyla birlikte Issues'tan üretilir. Açık ve ertelenmiş hatalar gerekçeleriyle raporlanır.

## 14. Teslim çıktıları

| Dizin | Çıktı |
|---|---|
| `02_Test_Planning/` | Software_Test_Plan.pdf, Technical_Decisions.pdf, Test_Design.pdf, Risk_Analysis.xlsx, Test_Cases.xlsx, Traceability_Matrix.xlsx, Test_Data/ |
| `03_Application/` | Kaynak kod, testler, bağımlılık ve yapılandırma dosyaları |
| `04_Static_Verification/` | Code_Review_Report.pdf, Static_Analysis_Report.pdf |
| `05_Dynamic_Testing/` | Unit_Test_Report.pdf, Integration_Test_Report.pdf, System_Test_Report.pdf, Coverage_Report/ |
| `06_Validation/` | UAT_Report.pdf |
| `07_Defect_Management/` | Bug_Report.xlsx, Change_Request.pdf, Regression_Test_Report.pdf |
| `08_Final_Assessment/` | Quality_Metrics_Report.pdf, VV_Summary_Report.pdf, Individual_Contributions.pdf, AI_Usage_Declaration.pdf |
| `.github/workflows/` | CI yapılandırması |

## 15. Onay

| Rol | Ad | Tarih | İmza |
|---|---|---|---|
| Geliştirici ve QA | Cahit DOĞAN | 12.12.2026 | |
| Geliştirici ve QA | Cemil Can Öz | 12.12.2026 | |
