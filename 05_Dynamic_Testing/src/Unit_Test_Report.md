# Unit Test Report

<div class="subtitle">EmlakAsistan — Birim testleri (pytest), v1.0 ve v1.1</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | EA-UTR |
| Sürüm | 1.0 |
| Tarih | 12.12.2026 |
| Hazırlayan | Cemil Can Öz, Cahit DOĞAN |
| Test edilen sürümler | v1.0 (`b9de491`), v1.1 aday (`493f6e1`) |
| Araçlar | pytest 9.2, pytest-cov / coverage.py 7 (branch), sahte LLM/STT/TTS, FixedClock |
| Kanıt | `05_Dynamic_Testing/v1.0/` ve `v1.1/`: `junit_unit_integration.xml`, `pytest_unit_integration.txt`; `Coverage_Report/` |

</div>

[TOC]

## 1. Kapsam ve yaklaşım

Birim testleri tek bir fonksiyonu veya sınıfı veritabanı, ağ ve gerçek servis olmadan dener (STP 4). Zamana bağlı kurallar enjekte edilen `FixedClock` ile saniye hassasiyetinde sınanır; sohbet katmanı betikli sahte LLM (`FakeLLM`) ile çalışır. Test fonksiyonunun adı katalogdaki ID ile başlar (`test_TC_U_01_...`), sonuç `tools/sonuclari_aktar.py` ile yürütme kaydına aktarılır. Testler CI'da her push ve PR'da çalışır (`.github/workflows/ci.yml`, "Birim ve entegrasyon testleri + kapsam").

| Test dosyası | Konu | Gereksinim |
|---|---|---|
| `test_randevu_kurallari.py` | BR-01…BR-05 sınırları, DT-1 kural sırası; CR-01 (TC-U-98) | FR-08, FR-09, FR-10, BR-01…05 |
| `test_musait_aralik.py` | Aralık doğrulama (Y-02, Y-03), BR-06 / DT-5; CR-01 (TC-U-100) | FR-13, BR-06 |
| `test_saat_onerisi.py` | Boş saat bulma ve Y-01 öneri kuralı; CR-01 (TC-U-99) | FR-07 |
| `test_durum_gecisleri.py`, `test_gorusme_durumlari.py` | Randevu (ST-1) ve görüşme (ST-2) durum geçişleri | FR-08…10, FR-01, FR-11 |
| `test_girdi_dogrulama.py` | Telefon, ad, ilan no, saat, ses süresi (EP, BVA) | NFR-04 |
| `test_ilan_ve_arama.py` | İlan arama, en ucuz 3, sebep | FR-03…05 |
| `test_sohbet_birim.py` | Anlaşılamama ve devir önerisi, devir hedefi, sesli onay, normalleştirme, grounding, kısaltma; BUG-01…04 (TC-U-94…97) | FR-11, FR-14, FR-15, NFR-06, NFR-08, NFR-09 |
| `test_altyapi.py` | Saat, ayarlar, sahte adaptörler (TC ID'siz altyapı testleri) | — |

## 2. Test tasarımı

Katalogdaki 100 birim test case'inin (v1.0: 93) tekniğe göre dağılımı: sınır değer analizi 34, denklik sınıfları 33, karar tablosu 15, durum geçişi 11, hata tahmini 7. 47'si pozitif, 53'ü negatif. Tasarım tabloları (BVA-x, EP-x, DT-x, ST-x, EG-x) `Test_Design.pdf` içindedir. Örnek sınırlar: randevu en erken 2 saat sonra (tam 2 sa kabul, 1 sn eksik ret), en geç 14 gün; aralık süresi 60 dk; STT güven eşiği 0,54 / 0,55 / 0,56; kısa cevap 3 cümle / 40 kelime.

## 3. Sonuçlar

| Ölçü | v1.0 (`b9de491`) | v1.1 aday (`493f6e1`) |
|---|---|---|
| Birim test case (katalog) | 93 | 106 (+13: TC-U-94…106) |
| Pass / Fail / Blocked / Not Run | 93 / 0 / 0 / 0 | 106 / 0 / 0 / 0 |
| Pass oranı | %100 | %100 |
| Çalışma süresi (birim + entegrasyon) | ~10 sn | ~11 sn (kapsamla ~20 sn) |

v1.1'de eklenen birim testleri ve amaçları:

| Test | Amaç | Düzeltmeden önce | Sonra |
|---|---|---|---|
| TC-U-94 | BUG-03: "Bina", "onu" sayıya dönmez | Fail | Pass |
| TC-U-95 | BUG-01: 3.200.000, 0,30, 14:30 bölünmez; doğru cevap engellenmez | Fail | Pass |
| TC-U-96 | BUG-02: araçsız tek kelime → "ilanda yok" (ilan onaylı ve onaysız) | Fail | Pass |
| TC-U-97 | BUG-04: aday numarasıyla soru aynı turda cevaplanır | Fail | Pass |
| TC-U-98 | CR-01: uç uca aralıkların sınırında 11:30 kabul; boşluklu/farklı gün birleşmez | Fail | Pass |
| TC-U-99 | CR-01: boş saatlere 11:30 girer | Fail | Pass |
| TC-U-100 | CR-01: sınırdan taşan randevunun ikinci aralığı silinemez | Fail | Pass |
| TC-U-101 | BUG-07: semt hâl ekiyle verilse de eşleşir | Fail | Pass |
| TC-U-102 | BUG-08: doğrulanmış telefonla taşıma teyit döngüsüne girmez | Fail | Pass |
| TC-U-103 | BUG-09: sistem mesajında 7 günün adı ve tarihi | Fail | Pass |
| TC-U-104 | BUG-06: müşterinin saati ve telefon kuralı engellenmez | Fail | Pass |
| TC-U-105 | BUG-06: önceki turun saatleri geçer, uydurma saat engellenir | Fail | Pass |
| TC-U-106 | PR #9 incelemesi: 'tamam', 'rica ederim' gibi kısa cevaplar alan adı sayılmaz (BUG-02 düzeltmesinin gerilemesi) | Fail (16f0ccf) | Pass |

"Önce" sütunu: `v1.1/kirmizi_once.txt`, `v1.1/cr01_kirmizi_once.txt` ve `v1.1/bug06_09_kirmizi_once.txt`. TC-U-101…105 ikinci adayda (`16f0ccf`), TC-U-106 PR #9 incelemesinden sonra (`8769d6c`) eklendi (`v1.1/tc_u_106_kirmizi_once.txt`).

## 4. Kapsam

Kapsam birim ve entegrasyon testlerinin birlikte koşusundan ölçülür (CI eşiği: deyim ≥ %80, dal ≥ %70).

| | v1.0 | v1.1 |
|---|---|---|
| Deyim | %91,8 (1728/1882) | %92,2 (1756/1904); son aday `8769d6c`: %92,4 (1793/1941) |
| Dal | %82,1 (345/420) | %83,2 (356/428); son aday: %84,2 (372/442) |

Eşiğin altında kalan modül yok. En düşük dal kapsamı `adapters/stt.py` (%30): gerçek Groq çağrısı testlerde bilinçli olarak yapılmaz (SRS 2.4), yalnız hata yolu sahte servisle denenir; gerçek servis TC-N-02/06/07'de ölçülür. `chat/tools.py` dal %68,3: LLM'in seyrek argüman birleşimleri.

## 5. Bulunan hatalar

Birim testleri yazılırken ve PR incelemelerinde bulunan sorunlar birleştirmeden önce düzeltildi (Code_Review_Report). v1.0'dan sonra bulunan 5 hata (BUG-01…05) gerçek servisli NFR testlerinde ortaya çıktı; her biri için v1.1'de bir birim veya entegrasyon testi eklendi. Birim testleri v1.1'de hata bulmadı.

## 6. Değerlendirme

STP 12.2'nin birim seviyesini ilgilendiren çıkış kriterleri v1.0 ve v1.1'de karşılandı: yürütülen birim testlerinin %100'ü Pass (kriter ≥ %95), deyim ≥ %80, dal ≥ %70. Sınırlılık: sohbet katmanının birim testleri modelin davranışını sahte betikle varsayar; modelin gerçekte aracı çağırmaması gibi durumlar (BUG-02, BUG-06) ancak gerçek servisle ortaya çıktı ve sonradan teste dönüştürüldü.
