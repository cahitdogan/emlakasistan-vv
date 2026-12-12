# Integration Test Report

<div class="subtitle">EmlakAsistan — Entegrasyon testleri (API + SQLite + sahte servisler), v1.0 ve v1.1</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | EA-ITR |
| Sürüm | 1.0 |
| Tarih | 12.12.2026 |
| Hazırlayan | Cemil Can Öz, Cahit DOĞAN |
| Test edilen sürümler | v1.0 (`b9de491`), v1.1 aday (`493f6e1`) |
| Araçlar | pytest 9.2, FastAPI TestClient (httpx), SQLite (her test kendi dosyası), sahte LLM/STT/TTS |
| Kanıt | `05_Dynamic_Testing/v1.0/` ve `v1.1/`: `junit_unit_integration.xml`, `pytest_unit_integration.txt` |

</div>

[TOC]

## 1. Kapsam ve yaklaşım

Entegrasyon testleri modüllerin birlikte çalışmasını dener: HTTP API → servis katmanı → domain kuralları → SQLite veritabanı, ve sohbet akışlarında API → `Asistan` → araçlar → servisler. Dış servisler (Groq STT/LLM, Piper) sahte adaptörlerle yerine konur; başarılı, hata ve zaman aşımı kipleri denenir (SRS 2.4, STP 5.3). Her test ortak seed verisini (50 ilan, D-1, D-2, yönetici) kendi geçici veritabanına yükler.

| Test dosyası | Konu |
|---|---|
| `test_randevu_ve_panel.py` | Eş zamanlı randevu (10 iş parçacığı), taşıma ve geri alma, iptal, erişim matrisi (401/403), oturum süresi, panel sayfaları, satılan ilan, CR-01 (TC-I-23) |
| `test_sohbet_akislari.py` | Uçtan uca sohbetle randevu (UC-01), iptal/taşıma (UC-03), devir (UC-04), LLM/STT/TTS hatası ve zaman aşımı (NFR-07), girdi doğrulama (NFR-04), uydurma değerin engellenmesi, KVKK zamanı, BUG-05 (TC-I-22) |

## 2. Test tasarımı

Katalogda 27 entegrasyon test case'i (v1.0: 25): denklik sınıfları 9, hata tahmini 8, karar tablosu 4, durum geçişi 2, sınır değer 2, use case 2; 13 pozitif, 14 negatif.

Öne çıkan senaryolar:

| Test | Ne doğrular |
|---|---|
| TC-I-02 | Aynı saate 10 eş zamanlı istekten yalnızca biri randevu olur, 9'u BR-01 (UNIQUE dilim kısıtı) |
| TC-I-02b, 02c | Aynı yeni müşteri iki farklı boş saate aynı anda istek atınca ikisi de oluşur (code review CR2-1) |
| TC-I-05 | Taşıma ortasında hata olursa eski randevu ve dilimleri olduğu gibi kalır |
| TC-I-07, 08, 09 | LLM hatası, LLM zaman aşımı, STT ve TTS hatasında 5xx yok, kibar mesaj, müşteri cümlesi transkriptte |
| TC-I-11 | Geçersiz metin, ses ve panel girdileri 4xx; SQL enjeksiyonu denemesi veriyi değiştirmez |
| TC-I-12, 12b | Rol × uç nokta erişim matrisi; 8 saatlik oturum sınırı |
| TC-I-16 | LLM'in uydurduğu sayı müşteriye ulaşmaz (NFR-06) |
| TC-I-22 (v1.1) | STT hatasındaki özür seslendirilir ve transkripte yazılır (BUG-05) |
| TC-I-23 (v1.1) | Uç uca aralıklarda 11:30 randevusu 2 dilimle kaydedilir; randevunun uzandığı aralık panelden silinemez (CR-01) |

## 3. Sonuçlar

| Ölçü | v1.0 (`b9de491`) | v1.1 aday (`493f6e1`) |
|---|---|---|
| Entegrasyon test case (katalog) | 25 | 27 (+TC-I-22, TC-I-23) |
| Pass / Fail / Blocked / Not Run | 25 / 0 / 0 / 0 | 27 / 0 / 0 / 0 |
| Pass oranı | %100 | %100 |

TC-I-22 ve TC-I-23 v1.0 kodunda Fail (`v1.1/kirmizi_once.txt`, `v1.1/cr01_kirmizi_once.txt`), v1.1'de Pass.

## 4. Bulunan hatalar

PR #2 incelemesinde yazılan TC-I-02b, birleştirmeden önce müşteri tekilliği yarışında yanlış hata mesajı verilmesini (BR-01 yanlış raporlama) yakaladı; düzeltme `5131fde`. v1.0 sonrası bulunan hataların entegrasyon testine dönüşeni BUG-05 (TC-I-22). Entegrasyon testleri v1.1'de yeni hata bulmadı.

## 5. Değerlendirme ve sınırlılıklar

Entegrasyon seviyesinde bütün testler v1.0 ve v1.1'de geçti. Sınırlılıklar:

- Sahte LLM betikli olduğu için modelin araç seçimi gerçekçi değildir; gerçek modelle davranış NFR-06 ve NFR-02 ölçümlerinde görülür (System_Test_Report).
- SQLite kullanıldı; eş zamanlılık testi veritabanı kısıtını doğrular, çok süreçli sunucu yükünü değil (yük testi TC-N-01, k6).
