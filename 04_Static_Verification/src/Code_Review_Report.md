# Code Review Report

<div class="subtitle">EmlakAsistan — Pull Request üzerinden iki yönlü kod incelemesi</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | EA-CRR |
| Sürüm | 1.0 |
| Tarih | 12.12.2026 |
| Hazırlayan | Cemil Can Öz, Cahit DOĞAN |
| İncelenen PR'lar | [#2](https://github.com/cahitdogan/emlakasistan-vv/pull/2) (geliştiren Cemil Can Öz, inceleyen Cahit DOĞAN), [#3](https://github.com/cahitdogan/emlakasistan-vv/pull/3) (geliştiren Cahit DOĞAN, inceleyen Cemil Can Öz) |
| Kayıt yeri | GitHub PR incelemeleri, satır yorumları ve geliştirici yanıtları (bütün metinler PR sayfalarında) |

</div>

[TOC]

## 1. İnceleme süreci

- Her modül ayrı bir dalda geliştirildi ve Pull Request ile `main`'e açıldı. `main`'e doğrudan push yapılmadı.
- PR'ı açmayan üye inceleyici oldu: kodu yerelde çekti, testleri çalıştırdı, bulguyu tekrar üretip satır yorumu yazdı. Genel yorumda bulgular önem sırasına göre ve "onay şartı" / "bu turda olursa iyi" / "sonraki commit'e kalabilir" diye ayrıldı.
- İnceleme sonucu: **Changes requested** → geliştirici düzeltme commit'i ve her yoruma yanıt → inceleyici bulguyu kendi senaryosuyla yeniden dener → **Approved** → birleştirme. CI'daki iki iş (statik analiz, testler) yeşil olmadan birleştirme yapılmadı.
- Her düzeltilen bulgu için en az bir otomatik test eklendi; test eski kodda kırmızı, düzeltmeden sonra yeşil.

Kontrol listesi (her iki incelemede kullanıldı): gereksinime uygunluk (SRS, BR, Y kararları); hata yönetimi ve NFR-07; girdi doğrulama (NFR-04); yetkilendirme (NFR-03); eş zamanlılık; test edilebilirlik ve test kapsamı; okunabilirlik, tekrar ve karmaşıklık; statik analiz bulguları.

## 2. PR #2 — Domain kuralları, veritabanı, randevu/aralık servisleri ve panel

| Alan | Değer |
|---|---|
| Geliştiren / inceleyen | Cemil Can Öz / Cahit DOĞAN |
| Boyut | 38 dosya, +2.532 satır |
| İncelenen commit | `eee24d2` (80 test geçiyor) |
| İnceleme | 12.12.2026 17:37, **Changes requested**, genel yorum + 8 satır yorumu |
| Düzeltme | `c43d227` (Ruff), `5131fde` (diğer bulgular); 84 test, kapsam %93 |
| Onay ve birleştirme | 17:52 **Approved**, 17:53 birleştirildi (`6728d87`) |

### 2.1 Bulgular

| # | Tür / önem | Yer | Bulgu | Sonuç | Test |
|---|---|---|---|---|---|
| CR2-1 | Doğruluk / yüksek (onay şartı) | `randevu_service.olustur` | Her `IntegrityError` BR-01 sayılıyor. Aynı yeni müşteri aynı anda iki farklı boş saate istek atınca ikincisi telefon tekilliğine takılıyor ama müşteriye "saat az önce doldu" deniyor (yanlış raporlama). İnceleyici tekrar üretti: `[('14:00','ok'), ('10:00','BR-01')]` | Düzeltildi: hatanın hangi kısıttan geldiğine bakılıyor; müşteri yarışında mevcut müşteriyle bir kez daha deneniyor | TC-I-02b, TC-I-02c |
| CR2-2 | Güvenlik / yüksek (onay şartı) | `auth.py:44` | Oturumun süresi yok; çıkış yapılmazsa belirteç süresiz geçerli | Düzeltildi: 8 saati geçen oturum reddedilip siliniyor | TC-I-12b |
| CR2-3 | Statik analiz (onay şartı) | `seed.py`, `panel_routes.py` | CI'da 3 Ruff bulgusu (2 × E501, 1 × I001) | Düzeltildi (`c43d227`) | CI 48987763018 |
| CR2-4 | Hata yönetimi / orta | `panel_routes.py:288` | Panel formlarında (POST) yetki hatası çıplak JSON 403 dönüyor, GET'te HTML sayfası | Düzeltildi: üç formda da HTML hata sayfası | TC-I-21b |
| CR2-5 | Girdi doğrulama / orta | `ilan_routes.py:24` | `tur`, `islem` serbest metin; `tur=ev` 422 yerine boş sonuç dönüyor (NFR-04) | Düzeltildi: `Literal` ile 422 | `test_ilan_api_numara_ve_sartla_sorgu` (TC ID'si olmayan altyapı testi) |
| CR2-6 | Okunabilirlik / düşük | `panel_routes.py:223` | 403 sayfası kodu 4 yerde tekrar ediyor | Düzeltildi: `_yetki_yok_sayfasi` yardımcısı | TC-I-21b |
| CR2-7 | Bakım / düşük | `panel_routes.py:68` | Görüşme durumları düz metin; sabit kullanılmalı | **Ertelendi**: sohbet PR'ındaki `chat/states.py` gelince oradan alınacak | — |
| CR2-8 | Performans / düşük | `aralik_service.py:55` | Aralık silinirken danışmanın bütün randevuları çekiliyor; tarih filtresi yeterli | **Ertelendi** (veri boyutunda etkisi yok) | — |
| CR2-9 | Güvenlik / düşük | `auth.py:23` | Yanlış parola denemesine sınır yok | **Bilinçli olarak ertelendi**: NFR-03'te istenmiyor | — |

İnceleyicinin olumlu bulguları: çift randevunun `randevu_dilimi` UNIQUE kısıtıyla veritabanında kesilmesi (TC-I-02, 10 paralel istek), taşımanın tek işlemde yapılması (TC-I-05), 401/403 matrisinin tek testte toplanması (TC-I-12), test adlarının TC ID ile başlaması.

## 3. PR #3 — Sohbet ve ses katmanı, değerlendirme betikleri, sistem testleri

| Alan | Değer |
|---|---|
| Geliştiren / inceleyen | Cahit DOĞAN / Cemil Can Öz |
| Boyut | 41 dosya, +2.726 / −21 satır |
| İncelenen commit | `870efef` (120 test geçiyor, Ruff temiz) |
| İnceleme | 12.12.2026 18:01, **Changes requested**, genel yorum + 7 satır yorumu |
| Düzeltme | `1a8e1f2` (7 bulgunun 7'si, her biri için test), `ac0cae9` (Test_Cases/RTM) |
| Onay ve birleştirme | 18:16 **Approved**, 18:19 birleştirildi (`b9de491` = `v1.0`) |

### 3.1 Bulgular

| # | Tür / önem | Yer | Bulgu | Sonuç | Test |
|---|---|---|---|---|---|
| CR3-1 | Doğruluk / yüksek (onay şartı) | `handoff.py:16` | `.lower()` Türkçe "İ"yi "i̇" yapıyor; "İndirim yapar mısınız?", "İnsanla görüşmek istiyorum" devri tetiklemiyor (FR-11). Whisper cümle başını büyük yazdığı için gerçekte sık | Düzeltildi: `tr_kucuk` ve kelime sınırı | TC-U-88 |
| CR3-2 | Doğruluk / yüksek (onay şartı) | `conversation.py:164` | `devir_onerildi` bayrağı sıfırlanmıyor: devir önerisinden sonra ilan onayındaki "evet" müşteriyi danışmana atıyor | Düzeltildi: bayrak yalnız sonraki tur için geçerli | TC-U-92 |
| CR3-3 | Doğruluk / orta | `conversation.py:40` | `evet_mi("sorun değil olur")` → hayır; "doğru değil mi" → hayır | Düzeltildi: onay kalıpları; "değil mi" belirsiz | TC-U-90 |
| CR3-4 | Doğruluk / orta | `handoff.py:7` | "fiyatini öğrenebilir miyim" pazarlık, "bankaya yakın mı" kredi diye devrediliyor | Düzeltildi: daraltılmış kalıplar | TC-U-89 |
| CR3-5 | Doğruluk / orta | `conversation.py:162`, `normalize.py` | LLM'e normalleştirilmiş metin gidiyor; "evin altı" → "evin 6", "yüzde on" → "100 10" | **Kısmen uygulandı** (gerekçeyle): normalleştirme R-19 (telefon/saat) önlemi olduğu için LLM'e yine normalleştirilmiş metin gidiyor; "altı", "yüz" tek başına kelime kalıyor, "yüzde" sayı değil. İnceleyici gerekçeyi kabul etti | TC-U-91 |
| CR3-6 | Doğruluk / orta | `tools.py:319` | `randevu_id` hem ID hem sıra olarak deneniyor; ID'ler [2, 5] iken "ikincisi" birinci randevuyu seçiyor | Düzeltildi: araçta yalnız `sira` var | TC-U-93 |
| CR3-7 | Bakım / düşük | `tools.py:358` | SQLAlchemy `.tuples()` eskimiş, uyarı veriyor | Düzeltildi | — |

İnceleyicinin olumlu bulguları: fiyat, saat ve randevu özeti gibi kritik cümlelerin şablondan kurulması; grounding'in cevaptaki sayıları araç sonuçlarıyla karşılaştırması; müşteri cümlesinin işlemden önce kaydedilmesi (NFR-07); sahte adaptörlerle testlerin gerçek servise gitmemesi.

Onayda sonraki commit'e bırakılan notlar: "fiyatı biraz düşer mi" araya kelime girince devredilmiyor; "ikiye" sayıya dönüyor. Bu ikisi NFR-08 ölçümüne bırakıldı.

## 4. Statik analizle birlikte bulunan sorunlar

İncelemeden önce CI statik analiz işi her iki PR'da da başarısız oldu ve bulgular incelemeye dahil edildi (ayrıntı `Static_Analysis_Report.pdf`): PR #2'de 3 Ruff bulgusu; PR #3'te 4 Ruff bulgusu ve `normalize._dizi_cevir` için cyclomatic complexity D (27). PR #3'teki statik analiz düzeltmesi (`870efef`) incelemeden önce yapıldı; karmaşıklık C (13)'e indi.

## 5. Özet

| Ölçü | PR #2 | PR #3 | Toplam |
|---|---|---|---|
| İnceleme bulgusu | 9 | 7 | 16 |
| Onay şartı (yüksek) | 3 | 2 | 5 |
| Düzeltilen | 6 | 6 | 12 |
| Kısmen uygulanan (gerekçeyle kabul) | 0 | 1 | 1 |
| Ertelenen | 3 | 0 | 3 |
| Bulgu için eklenen test | 4 | 6 | 10 |
| İnceleme → onay süresi | 15 dk | 15 dk | |

Ertelenen bulgular ve durumu:

| Bulgu | Gerekçe | Durum (v1.1) |
|---|---|---|
| CR2-9 giriş deneme sınırı | SRS/NFR-03 istemiyor; risk düşük (yerel panel) | Açık, bilinçli olarak ertelendi |
| CR2-8 aralık sorgu filtresi | Veri boyutunda performans etkisi yok | Açık |
| CR2-7 görüşme durum sabitleri | `chat/states.py` ile birleşince yapılacaktı | Açık |

Kod incelemesi, birleştirmeden önce iki gerçek doğruluk hatasını (CR2-1 yanlış raporlama, CR3-2 yanlış devir) ve bir güvenlik eksiğini (CR2-2) yakaladı. İncelemede yakalanmayan 5 hata (BUG-01…05) sonra dinamik testlerde (NFR-02, NFR-06, NFR-07) bulundu ve v1.1'de düzeltildi (`Bug_Report.xlsx`); hepsi sohbet katmanında, gerçek LLM ve konuşma tanıma çıktısıyla ortaya çıkan türden hatalardı.
