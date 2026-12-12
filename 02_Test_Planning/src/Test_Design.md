# Test Design Specification

<div class="subtitle">EmlakAsistan — Gereksinim tabanlı test tasarımları</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | EA-TDS |
| Sürüm | 1.3 (v1.1: hata ve CR-01 testleri TC-U-94…106, TC-I-22, TC-I-23; EG-7…EG-9; PR #9 incelemesi) |
| Tarih | 12.12.2026 |
| Hazırlayan | Cahit DOĞAN, Cemil Can Öz (geliştirici ve QA ekibi) |
| Dayandığı belgeler | SRS v2, User Stories v1.0, Use Case Specifications v1.0, Technical_Decisions v1.0 (Y-01…Y-18) |
| İlgili belgeler | Software_Test_Plan.pdf, Test_Cases.xlsx, Traceability_Matrix.xlsx |

</div>

[TOC]

## 1. Amaç ve gösterim

Bu belge, ders yönergesinin 3.2 bölümünde istenen test tasarım tekniklerinin EmlakAsistan gereksinimlerine nasıl uygulandığını gösterir. Her teknik için tasarım tablosu veya diyagramı ve bu tasarımdan türetilen test case ID'leri verilmiştir. Test case'lerin tam tanımı (ön koşul, veri, adımlar, beklenen sonuç) `Test_Cases.xlsx` içindedir. Tasarımlar kod yazılmadan önce yapılmıştır.

**Zaman gösterimi.** `G` testin referans günüdür (bir Pazartesi), `G+1` ertesi gün. "Şimdi" testlerde sabitlenmiş saattir (`FixedClock`, Technical_Decisions 4.5). Bütün saatler `Europe/Istanbul`.

**Ortak veri.** User Stories belgesindeki ortak test verisi: 1024 (Merkez, 3+1, kiralık, 18.000 TL, aktif, D-1), 1025 ve 1026 (Çünür, 3+1, satılık, aktif, D-2), 1030 (Merkez, 3+1, kiralık, 17.500 TL, satıldı, D-1), 2051 (arsa, Gazi Kemal, imar boş, aktif, D-2). 9999 numaralı ilan yoktur.

| Teknik (yönerge 3.2) | Uygulandığı gereksinimler | Tasarım | Türetilen test sayısı |
|---|---|---|---|
| Equivalence Partitioning | NFR-04, BR-05, FR-03, FR-05, FR-07, FR-13, NFR-03, FR-11, FR-14 | EP-1…EP-11 (Bölüm 2) | 51 |
| Boundary Value Analysis | BR-01, BR-02 a/c/d, BR-03, BR-04, NFR-04, FR-13, FR-15, SRS 5.1, NFR-03, FR-09 | BVA-1…BVA-17 (Bölüm 3) | 36 |
| Decision Table Testing | FR-08, FR-10, FR-05, FR-11, BR-06 | DT-1…DT-5 (Bölüm 4) | 19 |
| State Transition Testing | Randevu, görüşme, anlaşılamama sayacı, sesli onay | ST-1…ST-4 (Bölüm 5) | 14 |
| Statement / Branch Coverage | Uygulama kodunun tamamı | coverage.py, branch modu (Bölüm 6) | Ölçüm |
| Error Guessing | Sayı normalleştirme, uydurma bilgi, eş zamanlılık, işlem hatası, dış servis, devir kalıpları, araç çağrısının metne kaçması, aday seçimiyle soru, göreli tarih | EG-1…EG-9 (Bölüm 7) | 21 |

Kalan testler use case senaryosu, performans, güvenlik, kullanılabilirlik ve ölçüm testleridir (STP Bölüm 4).

## 2. Equivalence Partitioning

Her sınıf için geçerli (G) ve geçersiz (GZ) eşdeğer sınıflar ve her sınıftan seçilen temsilci test verisi.

| Tasarım | Girdi | Sınıf | Temsilci veri | Beklenen | Test |
|---|---|---|---|---|---|
| EP-1 | İlan durumu (BR-05, FR-04) | G1 aktif | 1024 | Bulunur, randevu verilebilir | TC-U-28, TC-U-30 |
| | | GZ1 satıldı | 1030 | BR-05 | TC-U-25, TC-I-18 |
| | | GZ2 pasif | 1031 | BR-05 | TC-U-26 |
| | | GZ3 kayıt yok | 9999 | ILAN_YOK | TC-U-27 |
| EP-2 | Telefon ve ilan no biçimi (NFR-04) | G1 05 ile başlayan 11 rakam | 05321111111 | Geçerli | TC-U-31 |
| | | GZ1 05 dışı başlangıç | 04321111111 | Geçersiz | TC-U-34 |
| | | GZ2 rakam dışı karakter | 0532abc1111 | Geçersiz | TC-U-34 |
| | | GZ3 boş | "" | Geçersiz | TC-U-34 |
| | | İlan no G / GZ | 1024 / 10a4, boş | Kabul / ret | TC-U-40 |
| EP-3 | Ad karakterleri (NFR-04) | G1 Türkçe harf ve boşluk | Ayşe Gül Çağlar Öztürk | Geçerli | TC-U-36 |
| | | GZ1 rakam | Ali3 | Geçersiz | TC-U-37 |
| | | GZ2 HTML / betik | `<b>Ali</b>`, `<script>…` | Geçersiz; kaçışlı gösterim | TC-U-37, TC-N-04 |
| | | GZ3 SQL | `Ali'; DROP TABLE musteri;--` | Geçersiz | TC-U-37, TC-I-11 |
| EP-4 | Başlangıç zamanı (BR-02 a, b) | G1 dakika :00 | 10:00 | Geçerli | TC-U-01 |
| | | G2 dakika :30 | 10:30 | Geçerli | TC-U-07 |
| | | GZ1 diğer dakikalar | 10:15, 10:45 | BR-02 | TC-U-06 |
| | | GZ2 müsait aralık olmayan gün | G+1 10:00 | BR-02 | TC-U-05 |
| EP-5 | Kullanıcı ve sahiplik (NFR-03, BR-01) | G1 kendi kaydı | D-1 → D-1 randevusu | 200 | TC-I-12, TC-S-07 |
| | | GZ1 anonim | oturumsuz | 401 | TC-I-12 |
| | | GZ2 başka danışmanın kaydı | D-1 → D-2 randevusu | 403 | TC-I-12, TC-S-07 |
| | | GZ3 danışman → yönetici işlemi | D-1 → bütün randevular | 403 | TC-I-12, TC-S-09 |
| | | GZ4 başka danışman adına form | D-1 → D-2 aralık/devir formu | 403, HTML hata sayfası | TC-I-21b |
| | | G2 farklı danışmana aynı saat | D-2, G 10:00 | Geçerli | TC-U-18 |
| EP-6 | BR-04'te sayılan randevu (Y-11) | Sayılır: Aktif ve başlamamış | — | Sayılır | TC-U-22, TC-U-23 |
| | | Sayılmaz: İptal, Taşındı, Tamamlandı, başlamış | — | Sayılmaz | TC-U-24 |
| EP-7 | Müsait aralık (FR-13, Y-02, Y-03) | G1 çakışmayan | 10:00-12:00 + 13:00-15:00 | Geçerli | TC-I-13 |
| | | G2 uç uca | 10:00-12:00 + 12:00-14:00 | Geçerli, ayrı kalır | TC-U-45 |
| | | GZ1 aynı günde çakışan | 10:00-12:00 + 11:30-14:00 | Geçersiz | TC-U-44 |
| | | GZ2 liste dışı saat | 07:30, 21:30, :15 | Geçersiz | TC-U-47 |
| EP-8 | Arama şartları (FR-05) | G1 hepsine uyan ilan var | Merkez, 3+1, kiralık, ≤ 20.000 | ≤ 3 aktif ilan | TC-U-53; semt hâl ekiyle ('Çünürdeki'): TC-U-101 (v1.1, BUG-07) |
| | | GZ1 uyan yok | ≤ 10.000 | Sebep söylenir (DT-3) | TC-U-55 |
| EP-9 | Giriş kanalı (SRS 2.4, 6.2) | Ses / metin | Aynı içerik | Aynı cevap | TC-I-10, TC-I-17 |
| EP-10 | Devir konusu (FR-11) | G büyük/küçük harf farkı | 'İndirim…', 'KREDİ…' | Devir nedeni bulunur | TC-U-88 |
| EP-11 | Sesli onay cevabı (FR-14) | G evet / onay kalıbı · G hayır · belirsiz soru | 'sorun değil' · 'hayır' · 'doğru değil mi' | evet · hayır · tekrar sor | TC-U-90 |

## 3. Boundary Value Analysis

Sınırın altı, sınır ve sınırın üstü değerleri seçilmiştir (iki yönlü sınırlarda her iki uç).

| Tasarım | Kural | Sınır | Test değerleri ve beklenen | Test |
|---|---|---|---|---|
| BVA-1 | BR-02 a: aralık 10:00-12:00, 60 dk randevu | Başlangıç ∈ [10:00, 11:00] | 09:30 ret · 10:00 kabul · 11:00 kabul · 11:30 ret | TC-U-04, U-01, U-02, U-03; uç uca aralıkta 11:30 kabul (CR-01): TC-U-98 |
| BVA-2 | BR-02 c: başlangıç − şimdi ≥ 2 sa | 2:00:00 | 1:59:59 ret · 2:00:00 kabul · 2:00:01 kabul | TC-U-09, U-08, U-10 |
| BVA-3 | BR-02 d: başlangıç − şimdi ≤ 14 gün | 14 g 0 sa | 13 g 23:30 kabul · 14 g kabul · 14 g 0:30 ret | TC-U-13, U-11, U-12 |
| BVA-4 | BR-01: mevcut randevu 10:00-11:00 | Uç noktalar | 09:00 kabul · 09:30 ret · 10:30 ret · 11:00 kabul | TC-U-14, U-15, U-16, U-17 |
| BVA-5 | BR-03: başlangıç − şimdi ≥ 2 sa | 2:00:00 | 1:59:59 ret · 2:00:00 kabul · 2:00:01 kabul | TC-U-19, U-20, U-21 |
| BVA-6 | BR-04: en fazla 3 aktif | 3 | 2 mevcut → kabul · 3 mevcut → ret | TC-U-22, U-23 |
| BVA-7 | NFR-04 telefon: 11 rakam | 11 | 10 ret · 11 kabul · 12 ret | TC-U-32, U-31, U-33 |
| BVA-8 | NFR-04 ad: 2-50 karakter | 2 ve 50 | 1 ret · 2 kabul · 50 kabul · 51 ret | TC-U-35 |
| BVA-9 | NFR-04 metin: 1-1000 karakter | 1 ve 1000 | 0 ret · 1 kabul · 1000 kabul · 1001 ret | TC-U-38 |
| BVA-10 | NFR-04 ses: 0,5-60 sn | 0,5 ve 60 | 0,49 ret · 0,50 kabul · 60,00 kabul · 60,01 ret | TC-U-39 |
| BVA-11 | FR-13 aralık (Y-03) | Süre 60 dk; gün G+14; bitiş > başlangıç | 30 dk ret · 60 dk kabul · G+14 kabul · G+15 ret · bitiş = başlangıç ret · bitiş < başlangıç ret | TC-U-43, U-46, U-42, U-41 |
| BVA-12 | FR-15 güven eşiği (Y-13) | 0,55 | 0,54 tekrar · 0,55 kabul · 0,56 kabul | TC-U-68 |
| BVA-13 | SRS 5.1 Tamamlandı (Y-11) | başlangıç + 60 dk | +59:59 Aktif · +60:00 Tamamlandı | TC-U-63 |
| BVA-14 | NFR-09 kısalık | 3 cümle, 40 kelime | 5 cümle / 62 kelime kısaltılır · 3 / 40 değişmez | TC-U-82 |
| BVA-15 | Y-10 telefon denemesi | 3 farklı numara | 3. deneme normal · 4. deneme DENEME_SINIRI | TC-U-83 |
| BVA-16 | NFR-03 oturum süresi (code review sonrası) | 8 sa | 8 sa 00 dk geçerli · 8 sa 01 dk 401 | TC-I-12b |
| BVA-17 | Randevu sırası (code review sonrası) | 1…n | sıra 2 (n=2) seçilir · sıra yok veya 7 (> n) sorulur | TC-U-93 |

Ek sınır testleri: LLM zaman aşımı 15 sn (16 sn gecikme → mesaj, TC-I-08).

## 4. Decision Table Testing

"E": evet, "H": hayır, "–": önemsiz. Her sütun bir kuraldır (K).

### 4.1 DT-1 Randevu oluşturma (FR-08)

Kayıt anında bütün kurallar yeniden kontrol edilir. Birden çok koşul bozuksa kullanıcıya **ilk** bozulan kural söylenir; değerlendirme sırası tablodaki satır sırasıdır (C0 → C7).

<div class="dt" markdown="1">

| Koşul / Sonuç | K1 | K2 | K3 | K4 | K5 | K6 | K7 | K8 | K9 | K10 |
|---|---|---|---|---|---|---|---|---|---|---|
| C0 Girdiler geçerli (NFR-04) | E | H | E | E | E | E | E | E | E | E |
| C1 İlan aktif (BR-05) | E | – | H | E | E | E | E | E | E | H |
| C2 Dakika :00 / :30 (BR-02 b) | E | – | – | H | E | E | E | E | E | H |
| C3 ≥ 2 sa sonra (BR-02 c) | E | – | – | – | H | E | E | E | E | – |
| C4 ≤ 14 gün sonra (BR-02 d) | E | – | – | – | – | H | E | E | E | – |
| C5 Müsait aralığın içinde (BR-02 a) | E | – | – | – | – | – | H | E | E | – |
| C6 Telefonun aktif randevusu < 3 (BR-04) | E | – | – | – | – | – | – | H | E | – |
| C7 Danışmanda çakışma yok (BR-01) | E | – | – | – | – | – | – | – | H | – |
| **Sonuç** | Oluştur | 422 | BR-05 | BR-02 | BR-02 | BR-02 | BR-02 | BR-04 | BR-01 | BR-05 |
| **Test** | U-30, I-01 | U-31…U-40, I-11 | U-25, U-26 | U-06 | U-09 | U-12 | U-03, U-04, U-05 | U-23 | U-15, U-16, I-02 | U-29 |

</div>

### 4.2 DT-2 Randevu taşıma (FR-10, Y-07, Y-08, Y-09)

<div class="dt" markdown="1">

| Koşul / Sonuç | K1 | K2 | K3 | K4 | K5 | K6 | K7 |
|---|---|---|---|---|---|---|---|
| C1 Telefonla eşleşen aktif, başlamamış randevu var | E | H | E | E | E | E | E |
| C2 Eski randevuya ≥ 2 sa var (BR-03) | E | – | H | E | E | E | E |
| C3 İlan hâlâ aktif (Y-08) | E | – | – | H | E | E | E |
| C4 Yeni saat eskisinden farklı (Y-09) | E | – | – | – | E | H | E |
| C5 Yeni saat BR-02'ye uyar | E | – | – | – | E | – | E |
| C6 Yeni saat boş (kendi dilimleri hariç) | E | – | – | – | H | – | E |
| C7 Yeni saat eski randevuyla örtüşüyor | H | – | – | – | – | – | E |
| **Sonuç** | Taşı | Bulunamadı, bilgi yok | BR-03 | BR-05 | BR-01, eski aynen | AYNI_SAAT | Taşı |
| **Test** | U-86, S-05 | I-19 | U-19, U-21 | U-84 | I-03 | U-85 | I-04 |

</div>

C5 = H durumu DT-1'deki BR-02 kontrolüyle aynı fonksiyonu kullanır; TC-U-01…U-13 bu dalı da sınar. BR-04 taşımada kontrol edilmez (Y-07, TC-U-86).

### 4.3 DT-3 Uygun ilan yoksa sebep (FR-05, Y-06)

<div class="dt" markdown="1">

| Koşul / Sonuç | K1 | K2 | K3 | K4 |
|---|---|---|---|---|
| C1 Bütün şartlarla sonuç var | E | H | H | H |
| C2 Tek başına kaldırıldığında sonuç veren şart sayısı | – | 1 | ≥ 2 | 0 |
| **Sonuç** | En ucuz ≤ 3 ilan | O şart söylenir | Sıradaki ilk 2 şart söylenir | "Hepsine birden uyan yok" |
| **Test** | U-53, U-54 | U-55 | U-56 | U-57 |

</div>

K3 verisi: ilan A (Merkez, 3+1, kiralık, 14.000), ilan B (Merkez, 4+1, kiralık, 19.000). Arama: Merkez, 4+1, kiralık, ≤ 15.000. Oda sayısı kaldırılınca A, fiyat kaldırılınca B bulunur; beklenen sebep: "oda sayısı" ve "en yüksek fiyat".

### 4.4 DT-4 Devir hedefi ve özeti (FR-11, UC-04)

<div class="dt" markdown="1">

| Koşul / Sonuç | K1 | K2 | K3 |
|---|---|---|---|
| C1 Görüşmede ilan konuşuldu | E | H | E |
| C2 Telefon alındı | E | – | H |
| **Sonuç** | Son ilanın danışmanı; özet tam | Varsayılan danışman | Son ilanın danışmanı; "iletişim bilgisi yok" |
| **Test** | U-72, I-15, S-06 | U-73 | U-87 |

</div>

### 4.5 DT-5 Müsait aralık silme (BR-06, Y-11)

<div class="dt" markdown="1">

| Koşul / Sonuç | K1 | K2 | K3 | K4 |
|---|---|---|---|---|
| C1 Aralıkta başlamamış Aktif randevu var | E | H | H | H |
| C2 Aralıkta süren randevu var (Aktif, başlamış) | – | E | H | H |
| C3 Aralıkta yalnızca İptal / Taşındı / Tamamlandı randevu var | – | – | E | H |
| **Sonuç** | Silinmez, randevu gösterilir | Silinmez | Silinir | Silinir |
| **Test** | U-58, S-08 | U-60 | U-59 | U-59 |

</div>

## 5. State Transition Testing

Her diyagram için bütün geçerli geçişler (0-switch kapsamı) ve tabloda tanımsız olan geçersiz geçişler test edilir.

### 5.1 ST-1 Randevu (SRS 5.1)

<figure><img src="diagrams/st1_randevu.svg" alt="Randevu durum diyagramı"><figcaption>Şekil 1. Randevu durumları</figcaption></figure>

| Mevcut durum | iptal | taşı | zaman ≥ başlangıç + 60 dk |
|---|---|---|---|
| Aktif (BR-03 sağlanır) | İptal (G1) · TC-U-61, I-06 | Taşındı + yeni Aktif (G2) · I-04 | Tamamlandı (G3) · U-63 |
| Aktif (BR-03 sağlanmaz) | Aktif kalır, BR-03 (G7) · U-19 | Aktif kalır, BR-03 (G7) · U-19 | Tamamlandı · U-63 |
| İptal | ret (G4) · U-62 | ret (G4) · U-62 | — |
| Taşındı | ret (G5) · U-62 | ret (G5) · U-62 | — |
| Tamamlandı | ret (G6) · U-62 | ret (G6) · U-62 | — |

### 5.2 ST-2 Görüşme (SRS 5.1 ve Y-12)

<figure><img src="diagrams/st2_gorusme.svg" alt="Görüşme durum diyagramı"><figcaption>Şekil 2. Görüşme durumları ("Bitti" Y-12 ile eklendi)</figcaption></figure>

| Mevcut durum | devir koşulu | danışman kapatır | Kapat / 10 dk tur yok |
|---|---|---|---|
| Asistanda | Devredildi (G1) · U-64, I-15 | ret (G7) · U-67 | Bitti (G3) · U-65 |
| Devredildi | — (zaten devredildi) | Kapandı (G2) · U-64, S-06 | Devredildi kalır (G4) · U-66 |
| Kapandı | ret (G6) · U-67 | — | — |
| Bitti | ret (G5) · U-67 | — | — |

### 5.3 ST-3 Anlaşılamama sayacı (FR-15, Y-14)

<figure><img src="diagrams/st3_anlasilamama.svg" alt="Anlaşılamama sayacı"><figcaption>Şekil 3. Art arda başarısız tur sayacı</figcaption></figure>

Başarısız tur: boş sonuç, güven < 0,55, 60 sn'yi aşan tur, 0,5 sn'den kısa kayıt. Testler: G1 TC-U-69, G2 TC-U-70 ve TC-S-11, G3 TC-U-71. G4 (code review sonrası): S2'deki devir önerisi yalnızca hemen sonraki tur için geçerlidir; başka bir cümleden sonra gelen "evet" devir yapmaz (TC-U-92).

### 5.4 ST-4 Sesli onay (FR-14)

<figure><img src="diagrams/st4_onay.svg" alt="Sesli onay"><figcaption>Şekil 4. Kayıttan önce sesli tekrar ve onay</figcaption></figure>

Testler: G1 TC-U-74, G2 TC-S-03 ve TC-I-01, G3 TC-U-75 ve TC-S-03, G4 TC-U-32.

## 6. Statement ve Branch Coverage

- Araç: **coverage.py** (pytest-cov), `--cov-branch` ile hem deyim hem dal kapsamı ölçülür. Raporlar `05_Dynamic_Testing/Coverage_Report/` altına HTML ve XML olarak yazılır.
- Kapsam yalnızca `03_Application/src/` altındaki uygulama kodunda ölçülür. Dışlananlar: test kodu, `seed` betiği (test verisi üretir, ürün işlevi değil), gerçek dış servis adaptörlerinin ağ çağrısı satırları (CI'da gerçek servis kullanılmaz, SRS 2.4). Dışlamalar `pyproject.toml` içinde tek tek gerekçesiyle yazılır.
- Hedef: deyim kapsamı ≥ %80, dal kapsamı ≥ %70. CI her çalıştırmada kapsamı ölçer; dal kapsamı %70'in altına düşerse iş başarısız olur.
- coverage.py dal kapsamını kaynak düzeyinde ölçer; "statement coverage" değeri araçtaki satır kapsamıdır (Python'da deyim ≈ satır). Bu sınırlılık raporda belirtilir.

## 7. Error Guessing

| Tasarım | Tahmin edilen hata | Gerekçe | Test |
|---|---|---|---|
| EG-1 | Sözlü sayıların yanlış çevrilmesi ("üç bir" → 31, "iki buçuk" → 2,5, "ikide" → 02:00); eş sesli kelimeler ("altı", "yüz", "yüzde") | Türkçede sayılar yazıyla ve birleşik söylenir; R-19. Eş sesli kelimeler PR #3 code review'ında bulundu. | TC-U-76…U-79, TC-U-91, TC-U-94 ("bina", "onu"; v1.1) |
| EG-2 | LLM'in veritabanında olmayan sayı söylemesi | NFR-06 sıfır hedefi; R-03. v1.1: ayırıcılı sayılar bölünmemeli (BUG-01); meşru sayılar (görüşmede önceden söylenen, SS:00, telefon kuralı) engellenmemeli (BUG-06) | TC-U-80, U-81, I-16, U-95, U-104, U-105 |
| EG-3 | Aynı saate eş zamanlı iki kayıt; aynı yeni müşterinin eş zamanlı iki kaydı | Kontrol ile kayıt arasında yarış durumu; R-04. İkinci yarış PR #2 code review'ında bulundu. | TC-I-02, TC-I-02b, TC-I-02c |
| EG-4 | Taşıma sırasında hata ve yarım kayıt | Çok adımlı işlem; R-13 | TC-I-05 |
| EG-5 | Dış servis hatası / zaman aşımı / geçersiz anahtar | İnternet servislerine bağımlılık; R-09 | TC-I-07, I-08, I-09, I-22 (v1.1), TC-N-07 |
| EG-6 | Devir anahtar kelimelerinin yanlış eşleşmesi ("bankaya yakın", ASCII "fiyatini") | PR #3 code review'ında bulundu | TC-U-89 |
| EG-7 | Araç çağrısının metne kaçması: model aracı çağırmadan alan adını tek kelime döndürür ("asansör"); karşı durum: "tamam", "rica ederim" gibi normal kısa cevaplar alan adı sayılmamalı | v1.0 NFR-06 ölçümünde bulundu (BUG-02); karşı durum PR #9 incelemesinde | TC-U-96, U-106 |
| EG-8 | Okunan aday ilanın numarası ve soru aynı cümlede ("1025'in fiyatı ne kadar?") | v1.0 NFR-02 turlarında bulundu (BUG-04) | TC-U-97 |
| EG-9 | Göreli tarih ifadesinin yanlış güne çevrilmesi ("Pazartesi" → yarın) | v1.0 sesli sistem testinde bulundu (BUG-09) | TC-U-103 |
