# Change Request CR-01

<div class="subtitle">EmlakAsistan — Uç uca müsait aralıkların randevu için birleştirilmesi</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | EA-CR-01 |
| Sürüm | 1.0 |
| Tarih | 12.12.2026 |
| Talep eden | Geliştirici ve QA ekibi (Technical_Decisions Y-02'de v1.1 adayı olarak işaretlendi) |
| Hazırlayan / uygulayan | Cemil Can Öz |
| Hedef sürüm | v1.1 |
| Durum | Uygulandı (`1af171c` testler, `493f6e1` kod); PR [#9](https://github.com/cahitdogan/emlakasistan-vv/pull/9) |

</div>

[TOC]

## 1. Değişikliğin tanımı

Danışman aynı gün için uç uca iki müsait aralık girdiğinde (ör. 10:00–12:00 ve 12:00–14:00) bu aralıklar randevu açısından **tek aralık** sayılır. Kayıtlar veritabanında ayrı kalır; panelde ayrı görünür ve ayrı silinebilir.

| | v1.0 (Y-02 kararı) | v1.1 (CR-01) |
|---|---|---|
| Uç uca aralık eklemek | Kabul, ayrı kayıt | Değişmedi |
| 11:30 randevusu (11:30–12:30, sınırı geçer) | **Ret** (BR-02 a: tek bir aralığa sığmıyor) | **Kabul** |
| Boş saat önerisi | 11:30 önerilmez | 11:30 önerilir |
| Randevulu aralığı silme (BR-06) | Randevunun **başladığı** aralık silinemez | Randevuyla **kesişen** her aralık silinemez (11:30 randevusu varken 12:00–14:00 de silinemez) |
| Arada boşluk olan aralıklar (10:00–12:00, 12:30–14:00) | Ayrı | Değişmedi: birleşmez |

## 2. Gerekçe

- **Kullanıcı açısından eksik davranış:** Danışman günü parça parça girdiğinde (sabah bloğu, öğle bloğu) aradaki sınır saatinde başlayan randevular müşteriye "danışman müsait değil" diye reddediliyordu; oysa danışman kesintisiz müsait. Müşteri yanlış bilgilendiriliyor ve geçerli bir saat kaybediliyor.
- **SRS ile çelişmez:** FR-13 aralıkların çakışmasını yasaklar, uç uca aralıklar hakkında bir şey söylemez. BR-02 a "randevu bir müsait aralığın içinde kalmalı" der; v1.0 bunu kayıt düzeyinde harfiyen uygulamıştı (Y-02). v1.1'de "müsait aralık" danışmanın kesintisiz müsait olduğu süre olarak yorumlanır.
- **Değer / maliyet:** Değişiklik saf domain katmanında (`rules.py`, `slots.py`) birkaç satırdır; veritabanı şeması ve API değişmez.
- UAT henüz yapılmadığı için daha öncelikli bir kullanıcı talebi yoktur. UAT'den daha önemli bir talep gelirse ayrı bir CR olarak değerlendirilecektir.

## 3. Etki analizi

### 3.1 Etkilenen gereksinimler ve kararlar

| Öğe | Etki |
|---|---|
| BR-02 a | Yorumu değişti: "aralık" = aynı gündeki uç uca aralıkların birleşik hâli |
| BR-06 | Silme kontrolü randevunun başlangıcından randevu süresince kesişmeye genişletildi |
| FR-07 (boş saat bulma), FR-08 (randevu), FR-10 (taşıma) | Daha fazla saat geçerli olur; kurallar aynı fonksiyonlardan geçer |
| FR-13 (aralık ekleme) | Değişmedi |
| AC-03.7 | Örnek (10:00–12:00 aralığında 11:30 ret) **tek aralık** için aynen geçerli; uç uca durumda 11:30 kabul |
| Technical_Decisions Y-02 | v1.1 değişikliği notu eklendi (sürüm 1.2) |

### 3.2 Etkilenen modüller

| Modül | Değişiklik |
|---|---|
| `domain/rules.py` | Yeni `birlestir()`; `zaman_ihlali()` birleşik aralıkları kullanır; `aralik_silme_ihlali()` kesişme kontrolü |
| `domain/slots.py` | `bos_baslangiclar()` birleşik aralıklardan hesaplar |
| `services/randevu_service.py`, `services/aralik_service.py`, `chat/tools.py`, panel | Kod değişmedi; davranış domain fonksiyonları üzerinden değişir |

### 3.3 Etkilenen testler

| Test | Etki |
|---|---|
| TC-U-98 (yeni) | Uç uca sınırda 11:30 kabul, 13:30 ret; boşluklu ve farklı gün birleşmez |
| TC-U-99 (yeni) | Boş saatlere 11:30 girer |
| TC-U-100 (yeni) | Sınırdan taşan randevunun ikinci aralığı silinemez |
| TC-I-23 (yeni) | Servis 11:30 randevusunu 2 dilimle kaydeder; panelden ikinci aralık silinince 409 |
| TC-U-45 | Beklenen sonuç değişmedi (aralık ayrı kaydedilir); başlık "kayıtta ayrı kalır" olarak güncellendi |
| TC-U-01…05, TC-U-48…52, TC-U-58…60, TC-I-01, TC-I-03, TC-I-04, TC-I-21, TC-S-08 | Regresyon: aynı fonksiyonları kullanır, değiştirilmeden yeniden koşuldu (`Regression_Test_Report.pdf`) |

## 4. Risk

| Risk | Olasılık / etki | Önlem |
|---|---|---|
| Birleştirme, aralarında boşluk olan veya başka güne ait aralıkları da birleştirir | Düşük / yüksek (geçersiz randevu) | `birlestir` yalnızca aynı tarih ve `başlangıç ≤ önceki bitiş` koşulunda birleştirir; TC-U-98'de iki negatif durum |
| Danışman sınırdan taşan randevusu olan ikinci aralığı silebilir (randevu müsait olmayan saate düşer) | Orta / yüksek | BR-06 kesişme kontrolü; TC-U-100, TC-I-23 |
| Mevcut BR-02 a sınır testlerinin davranışı değişir | Düşük / orta | Tek aralıklı bütün BVA testleri (TC-U-01…05) değiştirilmeden geçiyor |
| Taşıma kuralı (DT-2) farklı davranır | Düşük | Taşıma aynı `zaman_ihlali`'ni kullanır; TC-I-03, TC-I-04 regresyonda geçti |

## 5. Uygulama ve doğrulama

1. Önce testler yazıldı (`1af171c`); v1.0 + BUG düzeltmeleri kodunda dördü de kırmızı: `05_Dynamic_Testing/v1.1/cr01_kirmizi_once.txt`.
2. Kod değişikliği (`493f6e1`); dört test yeşil, bütün takım 137/137 geçti, kapsam deyim %92,2 / dal %83,2, Ruff ve Bandit temiz.
3. Regresyon ve sistem testleri: `Regression_Test_Report.pdf`.

## 6. Onay

| Rol | Ad | Karar | Tarih |
|---|---|---|---|
| Talep eden / uygulayan | Cemil Can Öz | Uygulandı | 12.12.2026 |
| Kod incelemesi (PR #9) | Cahit DOĞAN | _Bekliyor_ | |
| İşveren temsilcisi (bilgilendirme) | Ahmet Sudeys Soylu, Hakan İslam Özdoğan | _Bekliyor_ | |
