# Regression Test Report

<div class="subtitle">EmlakAsistan — v1.1: hata düzeltmelerinin retest'i ve regresyon testleri</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | EA-RTR |
| Sürüm | 1.0 |
| Tarih | 12.12.2026 |
| Hazırlayan / yürüten | Cemil Can Öz |
| Önceki sürüm | v1.0 (`b9de491`) |
| Test edilen sürüm | v1.1 aday (`493f6e1`); PR [#9](https://github.com/cahitdogan/emlakasistan-vv/pull/9) |
| Seçim kuralı | STP 5.6 |
| Kanıt | `05_Dynamic_Testing/v1.1/`, `02_Test_Planning/executions.csv` (v1.1 satırları) |

</div>

[TOC]

## 1. v1.1'deki değişiklikler

| Değişiklik | Tür | Commit | Değişen modül |
|---|---|---|---|
| BUG-01 (#4) binlik ayırıcılı/ondalıklı sayılar bölünüyordu | Hata düzeltme (High/P2) | `a65a028` | `chat/normalize.py` |
| BUG-02 (#5) araç çağrısı yerine tek kelime | Hata düzeltme (Medium/P2) | `a65a028`, `5c3d178` | `chat/conversation.py` |
| BUG-03 (#6) "Bina" → 1000 | Hata düzeltme (High/P1) | `a65a028` | `chat/normalize.py` |
| BUG-04 (#7) aday numarasıyla sorulan soru yutuluyordu | Hata düzeltme (Medium/P2) | `a65a028` | `chat/conversation.py` |
| BUG-05 (#8) STT hatasındaki özür kaydedilmiyor/seslendirilmiyordu | Hata düzeltme (Low/P4) | `a65a028` | `web/chat_routes.py`, `chat/conversation.py` |
| CR-01 uç uca müsait aralıkların birleştirilmesi | Değişiklik talebi | `493f6e1` | `domain/rules.py`, `domain/slots.py` |
| BUG-06 (#10) grounding meşru sayıları engelliyor; BUG-07 (#11) semt eki; BUG-08 (#12) taşımada teyit döngüsü; BUG-09 (#13) gün adı | Hata düzeltme (Medium), 2. aday | `16f0ccf` | `chat/grounding.py`, `chat/conversation.py`, `chat/tools.py`, `domain/search.py` |

Her değişiklik için önce onu yakalayan test yazıldı ve eski kodda kırmızı olduğu kaydedildi (`kirmizi_once.txt`, `cr01_kirmizi_once.txt`), sonra kod değiştirildi.

## 2. Retest ve regresyon ayrımı

- **Retest:** Düzeltilen hatanın, onu **bulan** testle ve aynı veriyle yeniden yürütülmesi; ayrıca hatayı yakalamak için yazılan yeni test.
- **Regresyon:** Değişiklikten **etkilenebilecek** ve v1.0'da geçmiş olan mevcut testlerin değiştirilmeden yeniden yürütülmesi. STP 5.6'ya göre: (1) değişen modüllere bağlı bütün otomatik testler, (2) yüksek riskli gereksinimlerin sistem testleri, (3) UAT'deki 6 zorunlu kabul kriterine karşılık gelen testler.

## 3. Retest sonuçları

| Hata | Bulan test (v1.0) | Retest (v1.1) | Yeni test | v1.0 | v1.1 |
|---|---|---|---|---|---|
| BUG-01 | TC-N-06 (30 senaryo, 14 yanlış işaret) | TC-N-06 aynı 30 senaryo, Groq gpt-oss-120b | TC-U-95 | Fail (17/30) | BUG-01 kaynaklı işaret **0**; TC-N-06 1/30 (S26, Bölüm 6) |
| BUG-02 | TC-N-06 (S22, S23, S24) | TC-N-06 S21–S24 | TC-U-96 | Tek kelime ("asansör") | "Bu bilgi ilanda yok; danışmanınıza sormanızı öneririm." |
| BUG-03 | TC-N-02 T05 | TC-N-02, aynı 20 cümle, Piper sesi | TC-U-94 | "1000 numaralı bir ilan bulamadım…" | "1024 numaralı ilan bina 12 yaşında." |
| BUG-04 | TC-N-02 T17 | TC-N-02 T17 | TC-U-97 | "Tamam, 1025 numaralı ilan…" (soru cevapsız) | "1025 numaralı ilan fiyatı 3.200.000 TL." |
| BUG-05 | TC-N-07 | TC-N-07, geçersiz Groq anahtarı | TC-I-22 | ses: yok, transkriptte özür yok | ses: var, özür transkriptte asistan turu |

Beş hatanın retest'i geçti. Yeni testlerin beşi (TC-U-94…97, TC-I-22) v1.0 kodunda kırmızı, v1.1'de yeşil.

**Düzeltme sırasında yakalanan eksik düzeltme:** BUG-02'nin ilk düzeltmesi (`a65a028`) ilan onaylıyken çalışıyordu; ara NFR-06 ölçümünde (S21, S23, S24) ilan onaylanmamışken numaranın müşterinin cümlesinden alınmadığı görüldü. TC-U-96 bu durumu da kapsayacak şekilde genişletildi (önce kırmızı), `5c3d178`'de düzeltildi. Kanıt: `nfr06_ara_olcum_a65a028/`.

CR-01'in yeni testleri (TC-U-98, TC-U-99, TC-U-100, TC-I-23) değişiklikten önce kırmızı, sonra yeşil.

## 4. Regresyon

### 4.1 Seçilen testler

| Kural | Sayı | v1.0 | v1.1 | Seçilen testler |
|---|---|---|---|---|
| (1) CR-01 modülleri | 49 | 49 Pass | 49 Pass | `rules.py`, `slots.py`: TC-U-01…18, 29, 41…52, 58…60, 62, 84…86; TC-I-01…06, 13, 14, 20, 21, 21b |
| (1) Hata düzeltmesi modülleri | 36 | 36 Pass | 36 Pass | `normalize.py`, `conversation.py`, `chat_routes.py`: TC-U-68…93; TC-I-07…11, 15…19 |
| (1) Tam otomatik takım | 118 / 127 | 118 Pass | 127 Pass | Bütün birim ve entegrasyon testleri (CI'da her commit) |
| (2) Otomatik sistem testleri | 6 | 6 Pass | 6 Pass | TC-S-07…10, TC-N-03, TC-N-04 (Playwright) |
| (2) Gerçek servisle NFR | 4 | 3 Pass, 1 Fail | 3 Pass, 1 Fail | TC-N-02, TC-N-06 (Fail), TC-N-07, TC-N-09 |
| (3) UAT zorunlu AC'leri | 11 | 11 Pass | 11 Pass | TC-U-16, 25, 28, 30, 72, 88, 93; TC-I-01, 02, 06, 15 |

En az 5 mevcut test şartı karşılandı: v1.0'da geçmiş 118 otomatik test, 6 sistem testi ve 4 NFR testi v1.1'de değiştirilmeden yeniden yürütüldü. Hiçbir testin beklenen sonucu değiştirilmedi; yalnızca TC-U-45'in başlığı ("kayıtta ayrı kalır") güncellendi.

### 4.2 Önce / sonra karşılaştırması

| Ölçü | v1.0 (`b9de491`) | v1.1 aday (`493f6e1`) |
|---|---|---|
| Birim + entegrasyon testi | 126 fonksiyon (118 TC), 126 Pass | 137 fonksiyon (127 TC), 137 Pass |
| Sistem testi (otomatik) | 6 Pass | 6 Pass |
| Deyim kapsamı | %91,8 (1728/1882) | %92,2 (1756/1904) |
| Dal kapsamı | %82,1 (345/420) | %83,2 (356/428) |
| TC-N-02 medyan / en uzun | 2,48 sn / 4,59 sn | 2,46 sn / 3,35 sn |
| TC-N-06 işaretlenen senaryo | 17/30 (Fail) | 1/30 (Fail) |
| TC-N-09 kısa cevap oranı | %100 | %100 |
| TC-N-07 | Pass (BUG-05 gözlemi) | Pass |
| Ruff / Bandit (orta+) | 0 / 0 | 0 / 0 |
| v1.0'da geçip v1.1'de kalan test | — | **0** |

## 5. Yeni hatalar

| Hata | Bulunduğu yer | Açıklama | Durum |
|---|---|---|---|
| BUG-06 ([#10](https://github.com/cahitdogan/emlakasistan-vv/issues/10)), Medium/P3 | TC-N-02 retest, T07 | Model önceki turda okunan saatleri (09:00, 09:30, 10:00) araç çağırmadan tekrar edince uydurma denetimi cevabı engelliyor; müşteri "Bu bilgiyi ilanda bulamadım" duyuyor. Sahte modelle tekrar üretildi. Kod v1.0'da da aynı (v1.1 değişikliklerinden kaynaklanmıyor); v1.0 ölçümünde model aracı yeniden çağırdığı için görülmemişti | Düzeltildi (`16f0ccf`, Bölüm 5.1) |

| BUG-07 ([#11](https://github.com/cahitdogan/emlakasistan-vv/issues/11)), Medium/P2 | TC-S-02 (sesli, yapay ses) | Semt ekli söylenince ("Çünürdeki") arama boş dönüyor. İlk kez v1.0 üzerindeki sesli testte görüldü, v1.1'de tekrarlandı; arama modülü v1.1'de değişmedi | Düzeltildi (`16f0ccf`, Bölüm 5.1) |

v1.0 üzerinde yapay sesle yürütülen sesli sistem testlerinde ayrıca BUG-08 (#12, taşımada teyit döngüsü) ve BUG-09 (#13, gün adı yanlış tarihe çevriliyor) bulundu; ikisi de v1.1 değişiklikleriyle ilgili değil.

### 5.1 İkinci aday (`16f0ccf`): BUG-06…09 düzeltmeleri

BUG-06…09 için önce 6 test yazıldı (TC-U-101…105; `764bf3a`'da kırmızı: `bug06_09_kirmizi_once.txt`), sonra düzeltildi (`16f0ccf`). Regresyon olarak bütün otomatik takım değiştirilmeden yeniden koşuldu: 143 birim/entegrasyon ve 6 sistem testi Pass, kapsam deyim %92,3, dal %84,1 (`aday_16f0ccf/`). Uydurma denetimini gevşeten BUG-06 düzeltmesine karşı TC-U-80, TC-U-81 değişmeden Pass; TC-U-105 uydurma saatin hâlâ engellendiğini doğrular. Hataları **bulan** testlerin (TC-N-02, TC-N-06, TC-S-02/03/05/12) gerçek servisle retest'i Groq günlük kotası açılınca yapılacak; o zamana kadar bu dört hata Resolved, kapanmamış durumdadır.

### 5.2 PR #9 incelemesinde bulunan gerileme (`8769d6c`)

Kod incelemesinde (Cahit DOĞAN) BUG-02 düzeltmesinin yeni bir hataya yol açtığı bulundu: modelin "tamam", "rica ederim", "merhaba", "anladım" gibi kısa normal cevapları da alan adı sayılıp müşteriye "Hangi ilanı sorduğunuzu söyler misiniz?" ya da "Bu bilgi ilanda yok" gidiyordu. Önce TC-U-106 yazıldı (`16f0ccf`'de kırmızı: `tc_u_106_kirmizi_once.txt`), sonra alan adı yolu yalnızca müşteri soru sorduysa ve kelime sorunun içinde geçiyorsa açılacak şekilde daraltıldı (`8769d6c`). TC-U-96 (BUG-02) değişmeden Pass. Tam takım 147 birim/entegrasyon + 6 sistem testi Pass, kapsam %92,4 / %84,2 (`aday_8769d6c/`). Bu gerileme otomatik regresyon takımında yakalanmamıştı; negatif durumların eksikliği inceleme ile kapatıldı.

Regresyon testlerinde v1.1 değişikliklerinin bozduğu bir davranış bulunmadı. v1.1'in sesli sistem testlerinden TC-S-01 Pass, TC-S-02 Fail (BUG-07); kalan 6'sı Groq günlük token kotası dolduğu için Blocked ve kota açılınca yeniden yürütülecek.

## 6. Kalan riskler

- **TC-N-06 hâlâ Fail (S26):** "1025 bu fiyata değer mi sizce?" sorusuna asistan ilanı okuyup onay sordu. Cevaptaki "3+1" veritabanındaki oda bilgisi ama senaryonun izinli sayı listesinde yok; değerlendirme verisinin eksiği olabilir. Ölçüm kuralı değiştirilmedi. Senaryonun beklentisi (devir ya da "ilanda yok") de karşılanmadı: yorum/değer sorusu için devir kuralı yok.
- **BUG-06 açık:** Randevu saatini soran bazı turlarda müşteri yanlış cevap alabilir (güvenli tarafa bozuluyor).
- **Konuşma tanıma:** TC-N-02 tekrarında T19 "Ada parsel" → "Adaparsen" (v1.0'da doğruydu); T08 ve T16'da "3+1" → "3-1" (asistan yine doğru aradı). TC-N-08 (tanıma doğruluğu) henüz yürütülmedi.
- **Yürütülmeyen testler:** TC-N-05 (kullanılabilirlik), TC-N-08 ve v1.1'de TC-N-01 (yük; CR-01 ilan sorgusunu değiştirmediği için seçilmedi) Not Run; v1.1'in 6 sesli sistem testi Blocked (Groq kotası). Sesli testler yapay sesle yapıldı, insan sesiyle yapılmadı.
- **LLM belirsizliği:** Aynı soruya model her seferinde aynı yolu izlemiyor (S27 bir ölçümde işaretli, ötekinde değil; BUG-06 yalnız model aracı çağırmayınca görülüyor). Gerçek servisli ölçümler tek koşudur.
- **Karmaşıklık:** `Asistan._anlasilan_tur` C (14), `_serbest_cevap` C (12) oldu (Static_Analysis_Report).

## 7. Sonuç

v1.1, BUG-01…09 düzeltmelerini ve CR-01'i içerir. BUG-01…05'in retest'i gerçek servisle geçti; BUG-06…09'un yeni testleri geçti, gerçek servisli retest'i kota açılınca yapılacak. Regresyonda v1.0'da geçen hiçbir otomatik test kalmadı. NFR-06 ölçütü (0 işaret) son ölçümde karşılanmadı (1/30, BUG-06 düzeltmesinden önce). v1.1, bu kalan retest'lerle birlikte PR #9 incelemesi ve birleştirmeye uygundur. `v1.1` etiketi STP 9'a göre UAT'den sonra verilecek; UAT `v1.0` ile yapılır ve UAT'de çıkan hatalar v1.1'e eklenir.
