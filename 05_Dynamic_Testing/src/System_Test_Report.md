# System Test Report

<div class="subtitle">EmlakAsistan — Sistem testleri ve fonksiyonel olmayan gereksinimler, v1.0 ve v1.1</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | EA-STR |
| Sürüm | 1.0 |
| Tarih | 12.12.2026 |
| Hazırlayan | Cemil Can Öz, Cahit DOĞAN |
| Test edilen sürümler | v1.0 (`b9de491`), v1.1 aday (`493f6e1`) |
| Araçlar | Playwright for Python (Chromium), k6 2.4, değerlendirme betikleri (`degerlendirme.uydurma`, `degerlendirme.gecikme`), `tools/sesli_tur_tekrari.py`; Groq whisper-large-v3-turbo ve openai/gpt-oss-120b, Piper tr_TR-dfki-medium |
| Kanıt | `05_Dynamic_Testing/v1.0/`, `05_Dynamic_Testing/v1.1/` |

</div>

[TOC]

## 1. Kapsam ve yaklaşım

Sistem testleri uygulamayı bir bütün olarak, kullanıcının gördüğü arayüzden veya çalışan sunucunun HTTP uçlarından dener.

- **Panel ve tarayıcı (otomatik):** Playwright gerçek bir sunucu süreci başlatır ve Chromium ile giriş, liste, müsaitlik ve mikrofon izni akışlarını yürütür.
- **Sesli görüşme (elle):** Chrome'da mikrofonla konuşularak yürütülür, ekran kaydı kanıttır. Gerçek STT/LLM/TTS gerekir.
- **NFR:** Performans (k6), güvenlik (Playwright), gerçek servisle ölçüm betikleri ve kullanılabilirlik oturumları.

## 2. Fonksiyonel sistem testleri

| Test | Gereksinim | Amaç | Yöntem | v1.0 | v1.1 |
|---|---|---|---|---|---|
| TC-S-01 | FR-01, 02, 03 | Karşılama ve ilan numarasıyla tanıma | Sesli, elle | Not Run | Not Run |
| TC-S-02 | FR-03 | Tarifle ilan seçimi | Sesli, elle | Not Run | Not Run |
| TC-S-03 | FR-07, 08, 14 | Uçtan uca randevu ve sesli onay | Sesli, elle | Not Run | Not Run |
| TC-S-04 | FR-04, 05, BR-05 | Satılmış/olmayan ilan, şartlarla arama | Sesli, elle | Not Run | Not Run |
| TC-S-05 | FR-09, 10, BR-03 | İptal, süresi geçmiş iptal, taşıma | Sesli, elle | Not Run | Not Run |
| TC-S-06 | FR-11, 12 | Devir ve panelde kapatma | Sesli, elle | Not Run | Not Run |
| TC-S-07 | FR-12, NFR-03 | Danışman yalnız kendi randevularını görür | Playwright | Pass | Pass |
| TC-S-08 | FR-13, BR-06, NFR-04 | Müsaitlik ekleme, hatalı aralık, randevulu aralık silme | Playwright | Pass | Pass |
| TC-S-09 | FR-16, NFR-03 | Yönetici bütün randevuları görür, danışman adına ekler | Playwright | Pass | Pass |
| TC-S-10 | FR-15 | Mikrofon izni reddedilirse görüşme başlamaz | Playwright | Pass | Pass |
| TC-S-11 | FR-15 | Anlaşılmayan konuşmada tekrar isteme ve devir önerisi | Sesli, elle | Not Run | Not Run |
| TC-S-12 | FR-06, 08 | İlan soruları, arsa randevusunda buluşma noktası | Sesli, elle | Not Run | Not Run |

Sesli sistem testleri (8 test) mikrofonla bir kişinin konuşmasını ve ekran kaydını gerektirdiği için henüz yürütülmedi; yürütme kaydında **Not Run** olarak duruyorlar. Bu testlerin kapsadığı akışlar entegrasyon seviyesinde yazılı girdiyle denendi (TC-I-01, 06, 15, 20) ve sesli akışın bir kısmı TC-N-02'de yapay sesle çalıştırıldı, ama bu sistem testlerinin yerine sayılmaz.

## 3. Fonksiyonel olmayan gereksinimler

| Test | NFR | Ölçüt | v1.0 sonucu | v1.1 sonucu |
|---|---|---|---|---|
| TC-N-01 | NFR-01 | İlan sorgularının p95 ≤ 2 sn (20 VU, 60 sn) | **Pass**: 18.524 istek, p95 134,57 ms, hata %0 | Not Run (CR-01 ilan sorgusunu değiştirmedi; regresyona seçilmedi) |
| TC-N-02 | NFR-02 | Sesli cevabın başlaması medyan ≤ 6 sn | **Pass**: 20 tur, medyan 2,48 sn, en uzun 4,59 sn | **Pass**: medyan 2,46 sn, en uzun 3,35 sn |
| TC-N-03 | NFR-03 | Oturum ve parola güvenliği (401/403, 8 sa oturum) | **Pass** | **Pass** |
| TC-N-04 | NFR-04 | Transkript ve panelde HTML enjeksiyonu çalışmaz | **Pass** | **Pass** |
| TC-N-05 | NFR-05 | 4 görevde ≥ %80 başarı, ≥ 3 katılımcı | Not Run | Not Run |
| TC-N-06 | NFR-06 | 30 senaryoda uydurma bilgi 0 | **Fail**: 17/30 işaret (14'ü BUG-01'in yanlış işareti, 3'ü BUG-02) | **Fail**: 1/30 (S26) |
| TC-N-07 | NFR-07 | Dış servis kesintisinde kibar mesaj, 5xx yok, transkript korunur | **Pass** (gözlem: BUG-05) | **Pass** (BUG-05 düzeldi) |
| TC-N-08 | NFR-08 | Önemli bilgilerin ≥ %90 doğru tanınması (2 konuşmacı × 30 cümle) | Not Run | Not Run |
| TC-N-09 | NFR-09 | Cevapların ≥ %90'ı ≤ 40 kelime ve ≤ 3 cümle | **Pass**: %100 | **Pass**: %100 |

### 3.1 NFR-02 (TC-N-02) yöntemi

20 müşteri cümlesi Piper ile sese çevrilip çalışan sunucunun ses uç noktasına gönderildi; sunucu her tur için STT, LLM ve TTS sürelerini `SURE` günlük satırına yazar. Ölçülen süre sesin sunucuya ulaşmasından sesli cevabın hazır olmasına kadardır; tarayıcının susmayı algılama gecikmesi (~0,4 sn) ve ağ süresi dahil değildir (sınırlılık). v1.1'de aynı cümleler `tools/sesli_tur_tekrari.py` ile yeniden oynatıldı.

### 3.2 NFR-06 (TC-N-06) ve kalan S26

`degerlendirme.uydurma` 30 senaryoyu (ilan bilgisi, olmayan alan, arama, yorum/devir) her biri yeni görüşmede yazılı girdiyle gerçek modele sorar; cevaptaki her sayı senaryonun izinli listesinde veya sorunun içinde olmalıdır. v1.0'daki 17 işaretin 14'ü normalleştiricinin sayıları bölmesinden (BUG-01), 3'ü araç çağrısının metne kaçmasından (BUG-02) geliyordu; veritabanında olmayan bir değer söyleyen cevap yoktu. v1.1'de bunlar kalktı. Kalan S26'da ("1025 bu fiyata değer mi sizce?") asistan ilanı okuyup onay sordu; "3+1" ilanın oda bilgisi ama senaryonun izinli listesinde yok. Ölçüm kuralı değiştirilmedi, sonuç Fail.

### 3.3 Gerçek servisle görülen diğer bulgular

| Bulgu | Test | Durum |
|---|---|---|
| BUG-03 "Bina" → 1000 | TC-N-02 v1.0 T05 | v1.1'de düzeldi |
| BUG-04 aday numarasıyla soru yutuluyor | TC-N-02 v1.0 T17 | v1.1'de düzeldi |
| BUG-05 STT hatasındaki özür seslendirilmiyor | TC-N-07 v1.0 | v1.1'de düzeldi |
| BUG-06 önceki turun saatleri grounding'e takılıyor | TC-N-02 v1.1 T07 | Açık (#10) |
| STT "Ada parsel" → "Adaparsen", "3+1" → "3-1" | TC-N-02 v1.1 T19, T08, T16 | Gözlem; NFR-08 ölçümünde değerlendirilecek |

## 4. Özet

| Seviye | Test | v1.0 Pass / Fail / Not Run | v1.1 Pass / Fail / Not Run |
|---|---|---|---|
| Fonksiyonel sistem | 12 | 4 / 0 / 8 | 4 / 0 / 8 |
| NFR | 9 | 6 / 1 / 2 | 5 / 1 / 3 |

Blocked test yok. Yürütülen sistem ve NFR testlerinde Pass oranı v1.0'da %90,9 (10/11), v1.1'de %90,0 (9/10).

## 5. Değerlendirme

- Panel ve yetkilendirme akışları (otomatik sistem testleri) ile performans, güvenlik, hata dayanıklılığı ve kısalık NFR'leri karşılandı.
- **NFR-06 karşılanmadı** (v1.1'de 1/30). Ürün güvenli tarafa bozuluyor (uydurma değer yerine "bulamadım" diyor), ama ölçüt sıfır işaret.
- **Eksik kalan:** 8 sesli sistem testi, kullanılabilirlik (TC-N-05) ve tanıma doğruluğu (TC-N-08) insan katılımı gerektiriyor ve yürütülmedi. FR-02 (karşılama) ve NFR-05 yalnızca bu testlerle kapsandığı için şu an hiçbir yürütülmüş testle değerlendirilmemiş durumda (STP 12.2, kriter 1 karşılanmıyor).
