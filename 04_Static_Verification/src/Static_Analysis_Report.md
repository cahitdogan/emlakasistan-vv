# Static Analysis Report

<div class="subtitle">EmlakAsistan — Ruff, Bandit ve Radon ile statik analiz</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | EA-SAR |
| Sürüm | 1.0 |
| Tarih | 12.12.2026 |
| Hazırlayan | Cemil Can Öz, Cahit DOĞAN |
| İncelenen sürümler | v1.0 (`b9de491`), v1.1 aday (`493f6e1`); düzeltme öncesi `eee24d2` (PR #2) ve `b110f42` (PR #3) |
| Araçlar | Ruff 0.17.7 (lint), Bandit 1.9.4 (güvenlik), Radon 6.0.1 (LOC, cyclomatic complexity, maintainability index); Python 3.13 |

</div>

[TOC]

## 1. Amaç ve kapsam

Bu rapor, uygulama kodunun (`03_Application/src`) çalıştırılmadan incelenmesinin sonuçlarını verir: kodlama standardı ihlalleri, güvenlik açığı belirtileri ve karmaşıklık/bakım kolaylığı metrikleri. Statik analiz her push ve Pull Request'te CI'da otomatik çalışır (STP 5.4, `.github/workflows/ci.yml`, "Statik analiz" işi). Bulgu varsa iş başarısız olur ve PR birleştirilmez.

## 2. Araçlar ve eşikler

| Araç | Ne ölçer | CI'daki kural |
|---|---|---|
| Ruff | `pyproject.toml`: E, W (pycodestyle), F (pyflakes), I (import sırası), B (bugbear), UP, SIM, C90 (mccabe, en fazla 10), S (bandit kuralları); satır sınırı 120 | Tek bulgu işi başarısız yapar |
| Bandit | Güvenlik açığı belirtileri (komut çalıştırma, SQL, sabit parola, güvensiz XML vb.) | Orta ve yüksek önem derecesi (`-ll`) işi başarısız yapar |
| Radon raw | LOC, LLOC, SLOC, yorum satırı | Raporlanır |
| Radon cc | Fonksiyon başına cyclomatic complexity (A 1–5, B 6–10, C 11–20, D 21–30, E/F > 30) | Raporlanır; D ve üstü incelemede düzeltilir. Radon `and`/`or` işleçlerini de saydığı için değerleri Ruff'ın mccabe ölçümünden yüksektir; bu yüzden Radon'da C olan fonksiyonlar Ruff C901 sınırını (10) aşmaz |
| Radon mi | Dosya başına maintainability index (A ≥ 20, B 10–19, C < 10) | Raporlanır |

Ham çıktılar `04_Static_Verification/kanit/<commit>/` altında (`ruff.txt`, `bandit.txt`, `radon_raw.txt`, `radon_cc.txt`, `radon_mi.txt`). Bu dosyalar ilgili commit'in temiz kopyasında (`git worktree`) yerel olarak yeniden üretilmiştir; CI'daki aynı raporlar ilgili çalışmanın "statik-analiz-raporlari" artefaktındadır.

## 3. Önce / sonra: CI çalışmaları

| PR | Durum | Commit | CI çalışması | Statik analiz işi | Bulgular |
|---|---|---|---|---|---|
| #2 (Cemil, domain + panel) | Önce | `eee24d2` | [48985478572](https://github.com/cahitdogan/emlakasistan-vv/actions/runs/48985478572) | **Başarısız** | Ruff 3: `seed.py` 63 ve 106'da E501 (121, 126 > 120), `panel_routes.py` I001 import sırası |
| #2 | Sonra | `5131fde` | [48987763018](https://github.com/cahitdogan/emlakasistan-vv/actions/runs/48987763018) | Başarılı | 0 |
| #3 (Cahit, sohbet + ses) | Önce | `b110f42` | [48988353018](https://github.com/cahitdogan/emlakasistan-vv/actions/runs/48988353018) | **Başarısız** | Ruff 4: `conversation.py` F401 (kullanılmayan `BITTI` import'u), `handoff.py`, `normalize.py`, `tools.py` E501. Radon: `normalize._dizi_cevir` **D (27)** |
| #3 | Sonra | `870efef` | [48988516385](https://github.com/cahitdogan/emlakasistan-vv/actions/runs/48988516385) | Başarılı | 0; `_dizi_cevir` C (13) |
| #9 (Cemil, v1.1) | — | `5c3d178`, `6bf45a9`, `493f6e1` | [48999286500](https://github.com/cahitdogan/emlakasistan-vv/actions/runs/48999286500) ve sonrakiler | Başarılı | 0 |

Başarısız çalışmalar kanıt olarak silinmeden bırakılmıştır. Düzeltme commit'leri: PR #2'de `c43d227` (Ruff) ve `5131fde`; PR #3'te `870efef`.

### 3.1 `_dizi_cevir` karmaşıklığının azaltılması

`b110f42`'de sözlü sayı dizisini çeviren `normalize._dizi_cevir` tek fonksiyonda saat, telefon, oda sayısı ve düz sayı ayrımını yapıyordu (CC 27, D). `870efef`'te parça birleştirme `_Parca` sınıfına, saat ve sayı biçimleme `_saat_metni` ve `_sayi_metni` fonksiyonlarına ayrıldı; `_dizi_cevir` C (13) oldu. Davranış değişmedi: normalleştirme testleri (TC-U-76…79) aynı sonuçla geçti.

## 4. Metrikler: v1.0 ve v1.1

| Metrik | v1.0 (`b9de491`) | v1.1 aday (`493f6e1`) |
|---|---|---|
| LOC (toplam satır) | 3.103 | 3.141 |
| SLOC (kaynak satırı) | 2.273 | 2.298 |
| LLOC (mantıksal satır) | 2.373 | 2.399 |
| Yorum satırı (satır içi + tek satır) | 95 + 136 | 103 + 142 |
| Analiz edilen blok (fonksiyon/sınıf/metot) | 294 | 296 |
| Ortalama cyclomatic complexity | A (2,82) | A (2,85) |
| C notlu fonksiyon (11–20) | 9 | 10 |
| D ve üstü fonksiyon | 0 | 0 |
| Maintainability index: A notlu dosya | 35 / 35 | 35 / 35 |
| En düşük MI | `chat/tools.py` A (26,46) | `chat/conversation.py` A (25,74) |
| Ruff bulgusu | 0 | 0 |
| Bandit bulgusu (düşük / orta / yüksek) | 0 / 0 / 0 | 0 / 0 / 0 |

### 4.1 C notlu fonksiyonlar

| Fonksiyon | Dosya | v1.0 | v1.1 | Not |
|---|---|---|---|---|
| `ilan_bilgisi` | `chat/tools.py` | C (14) | C (14) | Alan adı eşleme ve eksik alan ayrımı |
| `bos_saatleri_bul` | `chat/tools.py` | C (14) | C (14) | Y-01'in üç önerme durumu |
| `_dizi_cevir` | `chat/normalize.py` | C (13) | C (13) | PR #3'te D (27)'den indirildi |
| `_Parca.ekle` | `chat/normalize.py` | C (13) | C (13) | Sayı birleştirme kuralları; her koşul yorumlu |
| `ilan_ara` | `domain/search.py` | C (13) | C (13) | Filtre kombinasyonları |
| `_musaitlik_sayfasi` | `web/panel_routes.py` | C (12) | C (12) | 15 günlük takvim görünümü |
| `normallestir` | `chat/normalize.py` | C (11) | C (11) | |
| `Asistan._llm_dongusu` | `chat/conversation.py` | C (11) | C (11) | Araç çağrı döngüsü |
| `Asistan._anlasilan_tur` | `chat/conversation.py` | C (11) | **C (14)** | BUG-04 düzeltmesi bir dal ekledi |
| `Asistan._serbest_cevap` | `chat/conversation.py` | B | **C (12)** | BUG-02 düzeltmesi bir dal ekledi |

v1.1'deki iki artış hata düzeltmelerinden geliyor ve eşik (D) altında kaldı. `_anlasilan_tur` turun deterministik adımlarını sırayla denediği için en çok büyüyen fonksiyon; v1.1 sonrası için aday soru tespitinin ayrı bir yardımcıya alınması önerilir (bakım riski, Bölüm 6).

## 5. Bandit: güvenlik bulguları

v1.0 ve v1.1'de orta veya yüksek önemde bulgu yok. Bilinçli olarak işaretlenmiş (`# nosec`) yerler:

| Yer | Kural | Gerekçe |
|---|---|---|
| `adapters/tts.py` (Piper çağrısı) | B404, B603 | Piper ayrı süreçte, sabit argümanlarla ve shell olmadan çalışır; metin stdin ile verilir, komut satırına girmez |
| `tools/sonuclari_aktar.py` | B404, B603, B607, B314, B405 | Yalnızca `git rev-parse` çağrılır ve projenin kendi ürettiği JUnit XML okunur (uygulama kodu değil) |

SQL sorguları SQLAlchemy ile parametreli kurulur; ham SQL metni birleştirilmez. Parolalar Argon2 (`argon2-cffi`) ile özetlenir; olmayan kullanıcı için de sahte özet doğrulanır (zamanlama farkı yok), oturum belirteci `secrets` ile üretilir. API anahtarı ve parolalar yalnızca `.env`'de tutulur ve depoya girmez (`.gitignore`).

## 6. Sonuç ve öneriler

- İki PR'da toplam 7 Ruff bulgusu ve 1 yüksek karmaşıklık (D) bulgusu CI tarafından yakalandı; hepsi PR birleşmeden düzeltildi. v1.0 ve v1.1 statik analiz açısından temizdir.
- Kod tabanı bakım kolaylığı bakımından iyi durumda (bütün dosyalar MI A, ortalama CC A).
- İzlenecek risk: sohbet katmanında (`conversation.py`, `tools.py`, `normalize.py`) C notlu fonksiyonlar toplanıyor ve v1.0'daki 5 hatanın 5'i de bu katmanda bulundu. Bu modüllerdeki değişikliklerde regresyon seçimi geniş tutulur (STP 5.6).
