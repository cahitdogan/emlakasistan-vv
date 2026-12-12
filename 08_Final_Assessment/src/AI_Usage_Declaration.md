# AI Usage Declaration

<div class="subtitle">EmlakAsistan — Yapay zekâ araçlarının kullanımı beyanı</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | EA-AID |
| Sürüm | 1.0 (taslak; iki üyenin de gözden geçirip onaylaması gerekir) |
| Tarih | 12.12.2026 |
| Beyan edenler | Cahit DOĞAN, Cemil Can Öz |
| Araç | Claude (Anthropic), Claude Code üzerinden: yerel ve bulut oturumları |

</div>

[TOC]

## 1. Genel beyan

Projenin kodu, testleri, belgeleri ve kod inceleme taslakları Claude (Claude Code) desteğiyle hazırlandı. Yapay zekâ bir yardımcı olarak kullanıldı: gereksinimleri yorumlama, plan ve test tasarımı, kod ve test yazma, hata ayıklama, ölçüm betiklerini çalıştırma ve rapor taslakları. Hangi işin yapılacağına, bulguların kabul edilip edilmeyeceğine, GitHub'a neyin gönderileceğine ve teslim edilen içeriğe ekip üyeleri karar verdi. Her üye kendi PR'ındaki kodu ve testleri açıklayabilecek şekilde inceledi; sohbet ve ses modülleri iki üye arasında karşılıklı incelendi.

Yapay zekâ, test sonucu veya hata kaydı **üretmek** için kullanılmadı: bütün sonuçlar gerçek araç çıktılarıdır (pytest JUnit XML, coverage XML/HTML, k6 özeti, değerlendirme betiklerinin JSON çıktıları, sunucu günlükleri) ve depoda değiştirilmeden saklanır. Yürütülmeyen testler Not Run olarak bırakıldı.

## 2. Kullanım alanları

| Alan | Yapay zekânın katkısı | Ekibin yaptığı doğrulama |
|---|---|---|
| Gereksinim yorumları, risk analizi, STP, test tasarımı | Taslak, tablo ve test case önerileri; belge üretim betikleri (`tools/`) | İşveren belgeleriyle karşılaştırma; Test_Cases ve RTM elle değil, tek kaynaktan (`tools/test_catalog.py`) betikle üretildi |
| Uygulama kodu | Modül taslakları, hata düzeltmeleri, CR-01 | Her değişiklik testle: önce kırmızı test, sonra düzeltme; CI (Ruff, Bandit, Radon, pytest, kapsam eşiği); karşılıklı PR incelemesi |
| Testler | Test fonksiyonları ve sahte adaptör betikleri | Testin eski kodda gerçekten kırmızı olduğu görüldü ve kaydedildi (`v1.1/kirmizi_once.txt`, `cr01_kirmizi_once.txt`); beklenen sonuçlar katalogdaki tasarımla karşılaştırıldı |
| Kod incelemesi | Bulguların tekrar üretilmesi ve yorum taslakları | Her bulgu inceleyen üye tarafından yerelde tekrar üretildi; gönderilen yorumlar ve geliştirici yanıtları üyelerin onayıyla gönderildi |
| Ölçümler (NFR-02, 06, 07, 09) | Betiklerin çalıştırılması, sonuçların özetlenmesi | Ham çıktılar depoda; işaretlenen her senaryo elle incelendi (ör. S26'daki "3+1") |
| Raporlar (04, 05, 07, 08) | Taslak metin ve tablolar | Rapordaki sayılar yürütme kaydı, katalog, kapsam ve Radon çıktılarından betikle yeniden hesaplandı |

## 3. Yapay zekâ çıktısında bulunan ve düzeltilen hatalar (örnekler)

| Durum | Nasıl fark edildi | Düzeltme |
|---|---|---|
| BUG-02'nin ilk düzeltmesi, ilan onaylı değilken çalışmıyordu | Gerçek LLM ile NFR-06 ara ölçümü (S21, S23, S24) | Önce durumu yakalayan test genişletildi (kırmızı), sonra `5c3d178` |
| Regresyon raporunda bir test grubunun sayısı 52 yazılmıştı | Sayılar yürütme kaydından betikle yeniden sayıldı: 49 | Rapor düzeltildi |
| Statik analiz raporu taslağında parola özetleme yöntemi yanlış yazılmıştı | `auth.py` kodu okunarak kontrol edildi (Argon2) | Rapor düzeltildi |
| Code Review raporu taslağında bir bulgu yanlış teste bağlanmıştı | Test dosyasında arandı | Doğru test adıyla düzeltildi |
| PR #3 incelemesinde "normalleştirilmiş metin LLM'e gitmemeli" önerisi | Geliştirici, R-19 riskini gerekçe göstererek önerinin yarısını uyguladı; inceleyen kabul etti | Code_Review_Report CR3-5 |

## 4. Gizlilik ve güvenlik

- API anahtarları ve panel parolaları yalnızca yerel `.env` dosyasında tutuldu; depoya ve yapay zekâ tarafından üretilen belgelere girmedi.
- Testlerde gerçek kişisel veri kullanılmadı; ses ölçümlerinde yapay ses (Piper) kullanıldı.
- Güvenlik testleri yalnızca kendi yerel ortamımızda yapıldı.

## 5. Üyelerin kendi beyanları

### Cemil Can Öz

Claude Code'u şu işlerde kullandım: PR #2 (domain kuralları, randevu/aralık servisleri, panel) ve inceleme düzeltmeleri; PR #3'ün incelemesinde bulguların tekrar üretilmesi ve yorum taslakları; v1.1'de BUG-01…05 düzeltmeleri ve testleri, CR-01, retest/regresyon ve gerçek servisli ölçümler; 04, 05, 07 ve 08 klasörlerindeki raporların taslakları. GitHub'a giden yorum, Issue ve PR metinlerini gönderilmeden önce okudum ve onayladım. _(Cemil Can Öz gözden geçirip gerekirse düzeltecek.)_

### Cahit DOĞAN

_Cahit DOĞAN kendi kullanımını buraya yazacak._
