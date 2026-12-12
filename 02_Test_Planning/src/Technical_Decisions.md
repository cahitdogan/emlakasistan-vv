# Gereksinim Yorumları ve Teknik Kararlar

<div class="subtitle">EmlakAsistan — Geliştirici ve QA ekibi kararları</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | EA-TD |
| Sürüm | 1.2 (Y-02, v1.1 Change Request CR-01 ile güncellendi; önceki: 1.1, 4.3 kısaltma yöntemi koda göre güncellendi) |
| Tarih | 12.12.2026 |
| Hazırlayan | Geliştirici ve QA ekibi: Cahit DOĞAN, Cemil Can Öz |
| Dayandığı belgeler | EmlakAsistan Project Vision v1.1, SRS v2, User Stories v1.0, Use Case Specifications v1.0, Requirements Review (işveren ekibi: A. S. Soylu, H. İ. Özdoğan) |
| Kullanıldığı yer | Software Test Plan, test tasarımları, Test_Cases.xlsx, Risk_Analysis.xlsx ve uygulama mimarisi |

</div>

[TOC]

## 1. Amaç

İşveren ekibinin SRS v2 belgesi iyi yapılandırılmıştır ve iş kurallarının sınır değerleri örnekleriyle verilmiştir. Yine de bazı noktalar ya açıkça geliştirici ekibe bırakılmış (teknoloji seçimi, STT güven eşiği, API tasarımı) ya da birden fazla şekilde yorumlanabilecek durumdadır. Bu belge iki şeyi kayıt altına alır:

1. **Gereksinim yorumları (Y-01…Y-18):** Belirsiz noktalarda verdiğimiz kararlar. Test case'lerdeki beklenen sonuçlar bu kararlardan türetilir; böylece beklenen sonuç test yazılırken uydurulmaz, önceden yazılmış bir karara dayanır.
2. **Teknik kararlar ve risk çözümleri (Bölüm 3–5):** Projenin en riskli parçaları (gerçek zamanlı ses, konuşma tanıma doğruluğu, uydurma bilgi, eş zamanlı randevu, zamana bağlı kurallar) için araştırılan düşük maliyetli çözümler.

<div class="note">
Yorumlar işveren ekibine sorulmadan geliştirici ekip kararı olarak verilmiştir. SRS'i değiştirmezler; SRS'in açık bıraktığı yeri doldururlar. UAT sırasında işverenin beklentisi farklı çıkarsa fark hata değil, Change Request olarak ele alınır ve bu belgeye sürüm notu eklenir.
</div>

## 2. Gereksinim yorumları

Her yorumda ilgili gereksinim, belirsizlik, kararımız ve kararın teste etkisi yazılıdır. Kararlarda üç ilke izlendi: (1) SRS'te açıkça yazanı harfiyen uygulamak, (2) belirsiz kısımda User Stories kabul kriterleriyle uyumlu olan yorumu seçmek, (3) deterministik ve otomatik test edilebilir bir kural tercih etmek.

### 2.1 Randevu saatleri ve müsait aralıklar

<div class="req" markdown="1">

| Y-01 | Önerilecek 3 saatin seçimi |
|---|---|
| İlgili | FR-07, AC-03.7, AC-08.1, AC-08.2 |
| Belirsizlik | FR-07 ilk seferde en fazla 3 seçenek söylenmesini istiyor ama daha fazla boş saat varsa hangilerinin seçileceğini yazmıyor. Örneğin AC-08.1'deki 13:00–16:00 aralığında 5 geçerli başlangıç var. |
| Karar | (a) Müşteri zaman belirtmediyse: şimdiden sonraki **en erken 3** boş başlangıç. (b) Müşteri yalnızca gün belirttiyse: o günün en erken 3 boş başlangıcı. (c) Müşteri gün ve saat belirttiyse ve o saat geçersizse: o gündeki boş başlangıçlardan istenen saate **en yakın 3** tanesi (eşitlikte erken olan). Seçilen saatler her zaman **kronolojik** sırayla okunur. O gün hiç boş saat yoksa UC-01 6a uygulanır: en yakın müsait gün söylenir. |
| Gerekçe | AC-03.7 (11:30 istenince 10:00, 10:30, 11:00) ve AC-08.2 (15:30 istenince 15:00'e kadar olan saatler) bu kuralla karşılanır. Müşteriye istediği saate yakın seçenek sunulur. |
| Teste etkisi | Birim testi: 13:00–16:00 aralığında 15:30 istendiğinde beklenen öneri 14:00, 14:30, 15:00; zaman belirtilmediğinde 13:00, 13:30, 14:00. |

</div>

<div class="req" markdown="1">

| Y-02 | Uç uca eklenen müsait aralıklar |
|---|---|
| İlgili | FR-13, BR-02 a |
| Belirsizlik | FR-13 aynı gündeki aralıkların çakışamayacağını söylüyor; 10:00–12:00 ve 12:00–14:00 gibi uç uca aralıkların çakışma sayılıp sayılmadığı yazmıyor. BR-02 a ise randevunun **bir** aralığın tamamen içinde kalmasını istiyor. |
| Karar | Uç uca aralıklar çakışma sayılmaz ve kaydedilir; otomatik birleştirilmez. BR-02 a harfiyen uygulanır: iki aralığın sınırına taşan randevu (örnekte 11:30) reddedilir. Aralık ekranında uç uca aralık eklenirken "Bu iki aralık ayrı tutulur; sınırı geçen randevu verilmez. Tek aralık olarak girmeniz önerilir." uyarısı gösterilir. |
| Gerekçe | SRS metnine harfiyen uyum, test kâhini (beklenen sonuç) açık kalır. Kullanıcı açısından eksik bir davranış olduğu için **v1.1 Change Request adayıdır** (uç uca aralıkların birleştirilmesi). |
| Teste etkisi | Sınır değer: 10:00–12:00 ile 12:00–14:00 kabul; 10:00–12:00 ile 11:30–14:00 ret (çakışma). Randevu: 11:00 kabul, 11:30 ret, 12:00 kabul. |
| v1.1 değişikliği | **CR-01** ile değişti (`07_Defect_Management/Change_Request.pdf`): uç uca aralıklar kayıtta ayrı kalır, ama randevu zamanı (BR-02 a) ve boş saat hesabında tek aralık sayılır. Örnekte 11:30 artık kabul; randevunun uzandığı iki aralık da BR-06 ile silinemez. |

</div>

<div class="req" markdown="1">

| Y-03 | Müsait aralığın saat listesi, en kısa süresi ve gün penceresi |
|---|---|
| İlgili | FR-13, BR-02 a, BR-02 d, NFR-04 |
| Belirsizlik | Saat listesinin hangi saatler arasında olduğu, en kısa aralık süresi ve "önümüzdeki 14 gün"ün bugünü kapsayıp kapsamadığı yazmıyor. |
| Karar | Saat listesi **08:00–21:00**, 30 dakika adımlı (başlangıç 08:00…20:00, bitiş 09:00…21:00). Aralık **en az 60 dakika** olmalıdır; daha kısa aralığa hiçbir randevu sığmadığı için (BR-02 a) "Aralık en az 60 dakika olmalı" mesajıyla reddedilir. Panel **bugün ve sonraki 14 günü** (15 takvim günü) listeler. Bitişi şimdiden önce olan aralık eklenemez. |
| Gerekçe | BR-02 d en geç başlangıcı "şimdi + 14 gün" olarak verir; bu an bugünden 14 gün sonraki güne düşer. Panel yalnızca 14 gün gösterseydi BR-02 d'nin sınırı hiçbir zaman sınanamazdı. 08:00–21:00 gösterim randevuları için makul ve listeyi kısa tutar. |
| Teste etkisi | Sınır değer: süre 30 dk ret, 60 dk kabul; bitiş = başlangıç ret; başlangıç 07:30 listede yok (API'de 4xx); gün = bugün+14 kabul, bugün+15 ret. |

</div>

<div class="req" markdown="1">

| Y-04 | Zaman sınırlarının hassasiyeti |
|---|---|
| İlgili | BR-02 c, BR-02 d, BR-03 |
| Belirsizlik | BR-03 sınırı açıkça kapsayıcı yazmış (tam 2 saat kala izin). BR-02 c ve d için sınırın dahil olup olmadığı ve karşılaştırmanın hangi hassasiyette yapılacağı yazmıyor. |
| Karar | Bütün zaman kuralları **saniye hassasiyetinde** ve **sınır dahil** uygulanır: BR-02 c `başlangıç − şimdi ≥ 2 sa 00 dk 00 sn`, BR-02 d `başlangıç − şimdi ≤ 14 gün`, BR-03 `başlangıç − şimdi ≥ 2 sa`. Saat dilimi `Europe/Istanbul`. Uygulama saati doğrudan okumaz; enjekte edilebilir bir `Clock` bileşeni kullanır (bkz. 4.5). |
| Gerekçe | "En erken" ve "en geç" ifadeleri dilde kapsayıcıdır; BR-03'teki açık örnekle tutarlıdır. |
| Teste etkisi | Sabitlenmiş saatle: şimdi 10:00:00 iken 12:00 başlangıç kabul, şimdi 10:00:01 iken ret. BR-03 için 1 sa 59 dk 59 sn ret, 2 sa 00 dk 00 sn kabul. |

</div>

### 2.2 İlan bulma ve arama

<div class="req" markdown="1">

| Y-05 | Tarifle ilan tanımada sıralama |
|---|---|
| İlgili | FR-03, AC-01.2, UC-01 3a |
| Belirsizlik | Tarife 3'ten fazla aktif ilan uyarsa hangilerinin okunacağı yazmıyor. |
| Karar | FR-05'teki kuralın aynısı: tarife uyan aktif ilanlar **fiyata göre artan**, eşitlikte ilan numarasına göre artan sıralanır; ilk 3 okunur. Tek ilan uyarsa AC-01.1'deki gibi tek cümleyle özetlenir ve onay sorulur. Hiç ilan uymazsa Y-06 uygulanır. |
| Teste etkisi | Birim testi: 4 uyan ilanda en ucuz 3'ü döner; aynı fiyatlı iki ilanda küçük numaralı önce gelir. |

</div>

<div class="req" markdown="1">

| Y-06 | Uygun ilan yoksa "hangi şart yüzünden" |
|---|---|
| İlgili | FR-05, AC-04.3, UC-02 E1 |
| Belirsizlik | Sonuç boşsa hangi şartın sebep olarak söyleneceği için bir yöntem yok; birden fazla şart birlikte sonucu boşaltabilir. |
| Karar | Sunucuda deterministik bir algoritma kullanılır. Kesin şartlar sabit sırayla ele alınır: ilan türü, kiralık/satılık, semt, oda sayısı, en yüksek fiyat. Her şart **tek başına** kaldırılıp arama tekrarlanır. Kaldırıldığında sonuç veren şartlar "engelleyen şart" olarak söylenir (en fazla 2, sıradaki ilk ikisi). Hiçbir şart tek başına sonuç vermiyorsa "Bu şartların hepsine birden uyan ilan yok" denir. Her iki durumda da şartlar müşteri istemeden esnetilmez ve esnetilmiş sonuç okunmaz. |
| Gerekçe | AC-04.3'teki örnek (Merkez, 3+1, kiralık, en fazla 10 bin → sebep bütçe) bu algoritmayla elde edilir. Kararı LLM'e bırakmak tutarsız sonuç verirdi; SRS 5'e göre kurallar sunucuda uygulanır. |
| Teste etkisi | Karar tablosu: tek engelleyen şart, iki engelleyen şart, hiçbir şart tek başına yetmiyor. |

</div>

### 2.3 Randevu iptali ve taşıma

<div class="req" markdown="1">

| Y-07 | Taşımada BR-04 (kişi başı 3 randevu) |
|---|---|
| İlgili | FR-10, BR-04 |
| Belirsizlik | FR-10 yalnızca BR-01, BR-02 ve BR-03'e uyulmasını istiyor; BR-04'ün taşımada kontrol edilip edilmeyeceği yazmıyor. |
| Karar | Taşıma aktif randevu sayısını değiştirmediği için **BR-04 taşımada uygulanmaz**. 3 aktif randevusu olan müşteri randevularından birini taşıyabilir. |
| Teste etkisi | Negatif olmayan sınır testi: 3 aktif randevulu numarayla taşıma başarılı olmalı. |

</div>

<div class="req" markdown="1">

| Y-08 | Pasif veya satılmış ilanın randevusunu taşıma |
|---|---|
| İlgili | FR-10, BR-05, SRS 5.1 |
| Belirsizlik | BR-05'e göre ilan pasifleşince eski randevular iptal edilmez. Taşıma ise SRS 5.1'e göre yeni bir aktif randevu açar; BR-05 pasif ilana yeni randevuyu yasaklar. |
| Karar | Pasif veya satılmış ilanın randevusu **taşınamaz**, yalnızca iptal edilebilir. Asistan ilanın artık müsait olmadığını söyler; iptal veya danışmana devir önerir. |
| Teste etkisi | Karar tablosunda taşıma için "ilan aktif mi" koşulu. |

</div>

<div class="req" markdown="1">

| Y-09 | Randevunun kendi saatiyle çakışan taşıma |
|---|---|
| İlgili | FR-10, BR-01 |
| Belirsizlik | 14:00 randevusu 14:30'a taşınırken çakışma kontrolü eski randevuyu da sayarsa randevu kendisiyle çakışır. |
| Karar | Çakışma kontrolünde taşınan randevunun kendisi hariç tutulur; 14:00 → 14:30 diğer kurallar sağlanıyorsa kabul edilir. Aynı saate taşıma "Randevunuz zaten bu saatte" mesajıyla reddedilir. Teknik çözüm 4.4'te. |
| Teste etkisi | Entegrasyon testi: 14:00 → 14:30 başarılı, eski randevu "Taşındı", yeni randevu "Aktif". |

</div>

<div class="req" markdown="1">

| Y-10 | Telefon numarasıyla kimlik eşleştirme |
|---|---|
| İlgili | SRS 2.2, FR-09, FR-10, AC-05.4, UC-03 E1 |
| Belirsizlik | Müşteri yalnızca telefon numarasıyla eşleştiriliyor. Numarayı bilen üçüncü bir kişi randevuyu iptal edebilir ve randevu bilgisini duyabilir. SMS doğrulaması kapsam dışı. |
| Karar | Risk SRS'in tasarımından gelir ve **kabul edilen risk** olarak kaydedilir (Risk_Analysis R-12). Azaltmak için: (a) randevu bilgisi yalnızca telefon sesli onaylandıktan sonra okunur ve yalnızca tarih, saat, ilan numarası söylenir; (b) bir görüşmede **3 farklı telefon** numarasıyla randevu bulunamazsa o görüşmede iptal ve taşıma kapatılır ve danışmana devir önerilir. |
| Teste etkisi | Güvenlik testi: aynı görüşmede 3 yanlış numaradan sonra 4. deneme reddedilir. |

</div>

### 2.4 Randevu ve görüşme durumları

<div class="req" markdown="1">

| Y-11 | "Aktif randevu" tanımı ile devam eden randevu |
|---|---|
| İlgili | SRS 1.3, SRS 5.1, BR-04, BR-06, FR-12, FR-16 |
| Belirsizlik | SRS 1.3'e göre aktif randevu başlama saati gelmemiş randevudur. SRS 5.1'e göre ise durum başlangıçtan 60 dakika sonra "Tamamlandı" olur. Aradaki 60 dakikada randevunun nasıl sayılacağı belirsiz. |
| Karar | Durum alanı başlangıçtan 60 dakika sonrasına kadar "Aktif" kalır. Kurallar şöyle uygulanır: **BR-04 sayımı ve müşterinin iptal/taşıma listesi** SRS 1.3 tanımını kullanır (durum Aktif **ve** başlangıç > şimdi). **Panel listeleri (FR-12, FR-16) ve BR-06** durum = Aktif olan bütün randevuları kullanır; böylece danışman o an süren gösterimini görür ve içindeki aralık silinemez. "Tamamlandı" geçişi okuma anında hesaplanır; ayrı bir zamanlayıcı yoktur. |
| Teste etkisi | Durum geçişi testi: başlangıç + 59 dk "Aktif", başlangıç + 60 dk "Tamamlandı". BR-04: başlamış randevu sayılmaz. |

</div>

<div class="req" markdown="1">

| Y-12 | Normal biten görüşmenin durumu |
|---|---|
| İlgili | SRS 5.1, SRS 6.3 |
| Belirsizlik | Görüşme durumlarında "Kapat" ile devirsiz biten görüşme için geçiş yok; tablo dışındaki geçişlere izin verilmiyor. |
| Karar | Yeni son durum **"Bitti"** eklenir: Asistanda → (müşteri "Kapat"a basar veya 10 dakika hiç tur olmaz) → Bitti. Devredilmiş görüşmede "Kapat" durumu değiştirmez; görüşme danışman kapatana kadar "Devredildi" kalır. Bitti ve Kapandı son durumlardır. |
| Gerekçe | SRS 6.3 görüşmenin bitiş zamanını ve durumunu saklamayı istiyor; devirsiz bitişin bir durumu olmalı. |
| Teste etkisi | Durum geçişi diyagramına "Bitti" eklenir; Bitti → Devredildi gibi geçersiz geçişler negatif test olur. |

</div>

### 2.5 Konuşma tanıma ve değerlendirme setleri

<div class="req" markdown="1">

| Y-13 | STT güven eşiği |
|---|---|
| İlgili | FR-15, NFR-08 |
| Belirsizlik | FR-15 "belirlenen eşik" diyor, değer vermiyor. |
| Karar | Güven değeri Whisper'ın döndürdüğü segment değerlerinden hesaplanır: `güven = süre ağırlıklı ortalama(exp(avg_logprob))`. `no_speech_prob > 0,6` olan segmentler boş sayılır. Başlangıç eşiği **0,55**'tir ve ortam değişkeniyle ayarlanır (`STT_MIN_CONFIDENCE`). Eşik NFR-08 kayıtlarıyla kalibre edilir; kullanılan son değer System Test Report'ta yazılır. |
| Teste etkisi | Sınır değer (sahte STT ile): 0,54 tekrar istenir, 0,55 kabul, 0,56 kabul. |

</div>

<div class="req" markdown="1">

| Y-14 | "Aynı konuda üst üste 2 kez anlaşılamama" |
|---|---|
| İlgili | FR-15, AC-09.2 |
| Karar | Sayaç art arda başarısız turları sayar. Başarısız tur: boş sonuç, eşik altı güven, 60 saniyeyi aşan tur ya da 0,5 saniyeden kısa kayıt. Başarılı bir tur sayacı sıfırlar. Sayaç 2 olduğunda devir önerilir. |
| Teste etkisi | Durum geçişi: başarısız → başarısız → devir önerisi; başarısız → başarılı → başarısız → devir önerisi yok. |

</div>

<div class="req" markdown="1">

| Y-15 | Kısa ses kaydı: API hatası ile FR-15 ilişkisi |
|---|---|
| İlgili | NFR-04, FR-15 |
| Karar | 0,5 saniyeden kısa ya da 60 saniyeden uzun ses API'de `422` ile reddedilir (NFR-04). Görüşme ekranı bu cevabı müşteriye "Sizi duyamadım, tekrar söyler misiniz?" olarak yansıtır ve tur Y-14 sayacına başarısız olarak eklenir. |

</div>

<div class="req" markdown="1">

| Y-16 | NFR-06, NFR-08 ve NFR-09 değerlendirme setlerini kim hazırlar |
|---|---|
| İlgili | NFR-06, NFR-08, NFR-09, Vision başarı ölçütleri |
| Karar | Setleri geliştirici ve QA ekibi hazırlar ve kod yazılmadan önce `02_Test_Planning/Test_Data/` altında saklar. **NFR-06/09:** 30 yazılı senaryo; her birinde soru, ilgili ilan ve veritabanındaki doğru değer. **NFR-08:** 30 cümle × 2 konuşmacı (iki ekip üyesi, yazılı izinle) = 60 kayıt; her cümlenin beklenen önemli bilgileri JSON olarak tutulur. Ad ve telefonlar uydurmadır (ör. 0555 000 00 01); gerçek kişisel veri kullanılmaz. Ek olarak Piper ile üretilmiş sentetik kayıtlar yalnızca ön deneme için kullanılır, NFR-08 sonucuna katılmaz. |

</div>

### 2.6 Müşteri kaydı

<div class="req" markdown="1">

| Y-17 | Aynı telefon numarasıyla tekrar gelen müşteri |
|---|---|
| İlgili | SRS 2.2, SRS 6.3, BR-04 |
| Karar | Müşteri telefon numarasıyla tekil tutulur. Aynı numara yeniden randevu alırsa mevcut müşteri kaydı kullanılır; ad farklı söylenmişse kayıt sesli onaylanan son adla güncellenir. Eski randevuların adı değişmez. |

</div>

<div class="req" markdown="1">

| Y-18 | Aynı müşterinin aynı saatte iki randevusu |
|---|---|
| İlgili | BR-01, BR-04 |
| Karar | BR-01 danışman bazında tanımlıdır. Aynı müşterinin farklı danışmanlarla aynı saatte iki randevusu SRS'te yasaklanmadığı için engellenmez. En fazla 3 aktif randevu sınırı (BR-04) geçerlidir. |

</div>

## 3. Mimari özeti

SRS 2.4 teknoloji seçimini geliştirici ekibe bırakıyor ve üç şart koyuyor: dış servisler testte sahteyle değiştirilebilmeli, ses katmanı iş mantığından ayrı olmalı, veriler kalıcı saklanmalı. Seçimlerimiz bunları ve düşük maliyet hedefini karşılayacak şekilde yapıldı.

| Katman | Seçim | Gerekçe |
|---|---|---|
| Sunucu | Python 3.13, FastAPI | Hızlı geliştirme; pytest, coverage.py, Ruff ve Radon ile doğal uyum |
| Veritabanı | SQLite (SQLAlchemy) | Kurulum gerektirmez, dosyada kalıcıdır, CI'da sıfır maliyet. Çakışma kuralı veritabanı kısıtıyla korunur (4.4). SQLAlchemy sayesinde gerekirse PostgreSQL'e geçilebilir. |
| Arayüz | Sunucu tarafı şablonlar (Jinja2) ve sade JavaScript | Derleme adımı yok; kapsam ölçümü Python koduna odaklanır |
| İş kuralları | Saf Python `domain` modülü | BR-01…BR-06 ve Y kararları LLM'den bağımsız; birim testleriyle doğrudan sınanır |
| Dış servisler | `SpeechToText`, `TextToSpeech`, `LanguageModel` arayüzleri; her birinin gerçek ve sahte (`Fake…`) sürümü | SRS 2.4 ve 6.2. Sahte sürümler başarılı, hata ve zaman aşımı modlarında çalışır (NFR-07 testleri). |
| Kanal ayrımı | Sohbet servisi yalnızca metin alır; ses uç noktası sesi metne çevirip aynı servisi çağırır | SRS 2.4 (telefon hattı gibi yeni kanal) ve 6.2 (yazılı girdi kabul eden asistan API'si) |
| Kimlik doğrulama | Oturum çerezi, parolalar Argon2id ile özetlenir | NFR-03, SRS 6.3 (parola düz metin saklanmaz) |

**Sohbet akışı.** LLM yalnızca anlamayı ve doğal cümle kurmayı yapar; veriye ve kurallara tool calling ile erişir. Araçlar: `ilan_getir`, `ilan_ara`, `bos_saatleri_bul`, `randevu_olustur`, `randevulari_bul`, `randevu_iptal`, `randevu_tasi`, `devret`. Her araç girdiyi doğrular ve iş kurallarını sunucuda uygular; kural ihlalinde kural kodunu (ör. `BR-03`) döndürür (SRS 6.4).

## 4. Riskli kısımlar için çözümler

### 4.1 Gerçek zamanlı ses ve sessizlik algılama (FR-01)

**Sorun.** Müşteri düğmeye basmadan konuşacak; sistem sustuğunu anlayıp turu bitirmeli. Akış sesli telefon görüşmesi gibi olmalı.

**Çözüm.**

- Tarayıcıda **@ricky0123/vad-web** kütüphanesi kullanılır. Silero VAD modelini ONNX Runtime Web ile tarayıcıda çalıştırır, konuşmanın bittiğini algılayınca ses parçasını geri çağrıyla verir. Ücretsiz ve açık kaynaktır.
- Konuşma bitince parça WAV olarak HTTP POST ile sunucuya gönderilir. Sürekli akış (WebSocket) gerekmez çünkü görüşme tur tabanlıdır. Bu, hem kodu hem testi basitleştirir.
- Asistan konuşurken VAD duraklatılır; böylece asistanın sesi müşteri konuşması sanılmaz.
- 60 saniye üst sınırı istemcide (kayıt durdurulur) ve sunucuda (NFR-04 doğrulaması) uygulanır.
- Yedek: VAD modeli yüklenemezse Web Audio API ile basit enerji eşiği kullanılır (1,2 sn sessizlik turu bitirir).

**Maliyet:** 0 TL.

### 4.2 Konuşma tanıma (STT) ve NFR-08 doğruluk hedefi

**Sorun.** Önemli bilgilerin (ilan no, semt, oda sayısı, fiyat, telefon, tarih, saat) en az %90'ı doğru tanınmalı. Türkçede sayılar yazıyla söylenir ("sıfır beş yüz otuz iki", "on sekiz bin", "üç artı bir").

**Çözüm.**

- **Groq üzerinde Whisper Large v3 Turbo.** Türkçeyi destekler, ücretli fiyatı saatlik ses başına 0,04 $'dır. Ücretsiz kademe kredi kartı istemez: dakikada 20 istek, günde 2.000 istek, saatte 7.200 saniye ses. Projenin bütün kullanımı (60 değerlendirme kaydı ve birkaç yüz deneme turu) bu kotanın içinde kalır.
- `response_format=verbose_json` ile segment başına `avg_logprob` ve `no_speech_prob` alınır; FR-15 güven değeri bunlardan hesaplanır (Y-13).
- `prompt` parametresine alan sözlüğü verilir: semt adları (Merkez, Çünür, Gazi Kemal…), "ilan numarası", "artı bir", "kiralık", "satılık", "imar". Whisper bu parametreyi yazımı yönlendirmek için kullanır.
- Tanınan metin, LLM'e gitmeden önce **Türkçe sayı normalleştiricisinden** geçer: "sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, sıfır bir" → `05550000001`, "on sekiz bin" → `18000`, "üç artı bir" → `3+1`, "saat ikide" → `14:00` (bağlama göre öğleden sonra). Kendi yazacağımız, birim testli küçük bir modüldür.
- FR-14 gereği telefon ve randevu bilgisi sesli onaylanmadan kaydedilmez. Bu, tanıma hatasının kayda geçmesini engelleyen ikinci güvenlik katmanıdır.
- Ölçüm otomatik bir betikle yapılır: her kaydın beklenen bilgileri JSON'dan okunur, normalleştirilmiş çıktıyla karşılaştırılır. WER, açık kaynak **jiwer** kütüphanesiyle ayrıca raporlanır.
- Hedef tutmazsa sonuç "Fail" olarak raporlanır, hata kaydı açılır ve kalan risk V&V raporunda yazılır.

**Yedek:** Groq'a erişilemezse aynı model yerel olarak **faster-whisper** ile çalıştırılabilir (ücretsiz, CPU'da daha yavaş).
**Maliyet:** Ücretsiz kademe ile 0 TL.

### 4.3 LLM: uydurma bilgi (NFR-06), kısalık (NFR-09) ve maliyet

**Sorun.** Asistan veritabanında olmayan fiyat, adres, metrekare, imar bilgisi veya randevu saati söylememeli (hedef sıfır). Cevapların %90'ı 40 kelime ve 3 cümleyi geçmemeli.

**Çözüm: LLM'in bilgi üretebileceği yeri daraltmak.**

1. **Kritik cümleler şablonla üretilir, LLM'e yazdırılmaz.** Randevu onayı (FR-08), sesli tekrar ve telefonun rakam rakam okunması (FR-14), boş saat önerileri (FR-07) ve ilan özeti (AC-01.1) sunucuda veritabanı değerleriyle şablondan kurulur. Bu cümlelerde uydurma bilgi oluşamaz.
2. **LLM bilgiyi yalnızca araç sonucundan alır.** Sistem istemi, araç sonucunda olmayan hiçbir değeri söylememesini ister; boş alan için FR-06'daki cevap verilir.
3. **Doğrulama katmanı (grounding check).** LLM cevabındaki sayılar (fiyat, m², kat, aidat, ada/parsel, tarih, saat) bu turdaki araç sonuçlarıyla karşılaştırılır. Araç sonucunda olmayan bir değer varsa cevap okunmaz; yerine "Bu bilgiyi ilanda bulamadım, danışmanınıza sormanızı öneririm" şablonu söylenir ve olay günlüğe yazılır. Bu katman deterministiktir ve birim testleriyle sınanır.
4. **Kısalık.** `max_tokens` sınırı ve istem talimatı kullanılır. Cevap 3 cümleyi veya 40 kelimeyi geçerse cümle sınırında kesilir; ek LLM çağrısı yapılmaz (kota tasarrufu). Bir seferde en fazla 3 ilan okunur. *(v1.0 geliştirme sırasında güncellendi: ilk sürümde önce LLM'den kısaltma istenmesi planlanmıştı.)*

**Sağlayıcı.** OpenAI uyumlu API kullanılır; sağlayıcı ortam değişkeniyle (`LLM_BASE_URL`, `LLM_MODEL`) değiştirilir:

- **Birincil: Groq, `openai/gpt-oss-120b`.** Tool calling destekler ve hızlıdır (NFR-02 için önemli). Ücretsiz kademe: dakikada 30 istek, günde 1.000 istek, dakikada 8.000 ve günde 200.000 token.
- **Kota darboğazı:** Dakikada 8.000 token sınırı, istem ve araç tanımları kısa tutulmazsa dakikada birkaç tura izin verir. Önlem olarak sistem istemi ve araç tanımları 1.500 token altında tutulur ve geçmiş konuşma özetlenir. 30 senaryoluk değerlendirme yaklaşık 250.000 token tutar; iki güne bölünerek ücretsiz koşulur.
- **Ücretli kademe gerekirse:** Groq'un 1 Aralık 2026 fiyatı milyon giriş tokeni için 0,33 $, milyon çıkış tokeni için 0,71 $'dır. Projenin tamamı (yaklaşık 2–3 milyon token) 2 $'ın altında kalır.
- **Yedek: OpenRouter.** `:free` modellerde dakikada 20, günde 50 istek; en az 10 $ kredi alınmışsa günde 1.000 istek.

**CI ve otomatik testler gerçek LLM kullanmaz** (SRS 2.4); yalnızca NFR-02, NFR-06 ve NFR-09 ölçümleri gerçek servisle elle koşulur.

### 4.4 Eş zamanlı randevu isteklerinde çakışma (BR-01)

**Sorun.** Aynı saate aynı anda gelen iki istekten yalnızca biri kabul edilmeli (Vision: "aynı anda gelen isteklerde bile çift randevu oluşmaz"). SRS 6.2 kuralın mümkünse veritabanı kısıtıyla da korunmasını istiyor.

**Çözüm: yarım saatlik dilim tablosu.** BR-02 b'ye göre randevular yalnızca :00 ve :30'da başlar ve 60 dakika sürer; yani her randevu tam olarak iki yarım saatlik dilim kaplar. `randevu_dilimi(danisman_id, dilim_baslangic, randevu_id)` tablosunda `(danisman_id, dilim_baslangic)` üzerinde **UNIQUE** kısıt vardır. Randevu oluşturulurken iki dilim satırı randevuyla aynı işlemde eklenir. Çakışan ikinci istek kısıt hatası alır ve BR-01 ihlali olarak döner.

- SQLite ve PostgreSQL'de aynı şekilde çalışır; ek eklenti gerekmez.
- **Taşıma (FR-10, Y-09):** Tek işlem içinde eski randevunun dilimleri silinir, yeni dilimler eklenir, eski randevu "Taşındı" olur. Yeni dilim alınamazsa işlem geri alınır ve eski randevu hiç değişmez. Eski dilimler önce silindiği için randevu kendisiyle çakışmaz.
- **İptal:** Dilim satırları silinir; saat yeniden boşa çıkar (FR-09).
- SQLite WAL modu ve `busy_timeout` ile eş zamanlı yazmalar sıraya girer.

**Test:** Entegrasyon testinde 10 iş parçacığı aynı danışman ve saat için aynı anda randevu ister; tam olarak 1 başarılı, 9 `BR-01` sonucu beklenir.
**Maliyet:** 0 TL.

### 4.5 Zamana bağlı kuralların test edilmesi (BR-02 c/d, BR-03, durum geçişleri)

**Sorun.** "2 saat sonra", "14 gün sonra", "başlangıçtan 60 dakika sonra Tamamlandı" gibi kurallar gerçek saatle tekrarlanabilir şekilde test edilemez. UAT'deki kabul kriterleri de göreli zaman kullanır ("yarın 14:00", "1 saat sonrasına randevu").

**Çözüm.**

- Uygulama saati doğrudan okumaz; FastAPI bağımlılığı olarak `Clock` arayüzü enjekte edilir. Üretimde `SystemClock(Europe/Istanbul)`, testlerde `FixedClock` kullanılır. Böylece sınır değerleri saniye hassasiyetinde sınanır (Y-04).
- **UAT verisi:** `python -m app.seed --uat` komutu, User Stories'teki ortak test verisini **çalıştırıldığı ana göre** üretir: 5 örnek ilan ve 30–50 ilanlık tam veri seti, D-1 ve D-2 için önümüzdeki 14 günün Pazartesi–Cumartesi 09:00–18:00 aralıkları, AC-05.1 için 3 saat sonrasına ve AC-05.2 için 1 saat sonrasına randevular. 1 saat sonrasına randevu API'den alınamayacağı için (BR-02 c) seed betiği bu kaydı doğrudan veritabanına yazar.
- Test modu veya saat değiştiren uç nokta eklenmez; üretim kodunda testi kolaylaştıran gizli kapı bırakılmaz.

**Maliyet:** 0 TL.

### 4.6 Ses sentezi (TTS)

**Sorun.** Türkçe, anlaşılır ve hızlı ses gerekiyor; ücretli servisler maliyet ve kredi kartı gerektiriyor.

**Çözüm.**

- **Piper** (yerel, açık kaynak, CPU'da ONNX ile çalışır) ve Türkçe **`tr_TR-dfki-medium`** sesi. Kısa cümleler bir saniyenin altında sentezlenir; ağ gecikmesi ve kota yoktur. Piper `TextToSpeech` arayüzünün arkasında ayrı süreç olarak çağrılır.
- Lisanslar: Piper'ın güncel sürümü (OHF-Voice/piper1-gpl) GPL-3.0, Türkçe ses modeli CC BY-NC-SA 4.0 (ticari olmayan kullanım). Bu ders projesi için uygundur; README'deki üçüncü taraf lisansları bölümünde belirtilir.
- SRS 6.2 TTS'i dış HTTPS servisi olarak tarif eder, ancak SRS 2.4 sağlayıcı seçimini geliştirici ekibe bırakır. Arayüz değişmediği için ileride bulut servisine geçmek tek sınıf değişikliğidir. Bu sapma STP'de belirtilir.
- **Yedek ve NFR-07:** TTS hata verirse cevap ekranda yazılı görünür; tarayıcıda Türkçe ses varsa `speechSynthesis` ile okunur.
- Değerlendirilip seçilmeyen: Google Cloud TTS. Aylık ücretsiz karakter kotası yeterli olsa da faturalandırma hesabı ve kredi kartı gerektirir.

**Maliyet:** 0 TL.

### 4.7 Fonksiyonel olmayan testler

| NFR | Araç ve yöntem | Maliyet |
|---|---|---|
| NFR-01 performans | **k6**: 20 sanal kullanıcı, 60 sn; 50 ilan ve 200 randevulu veri, sahte LLM/STT/TTS; `p(95)<2000` eşiği k6 çıktısında doğrudan geçti/kaldı verir | 0 TL |
| NFR-02 yanıt süresi (Should) | Sunucu her tur için STT, LLM ve TTS sürelerini ayrı ayrı günlüğe yazar; 20 tur gerçek servislerle koşulur, medyan hesaplanır | Ücretsiz kota |
| NFR-03 erişim kontrolü | pytest ile her korumalı uç nokta için yetkisiz, başka danışman ve yönetici istekleri (401/403 matrisi) | 0 TL |
| NFR-04 girdi doğrulama | Eşdeğerlik sınıfı ve sınır değer testleri; SQL ve HTML enjeksiyon dizeleri; bozuk/boş ses dosyası. Güvenlik testleri yalnızca kendi yerel ortamımızda yapılır. | 0 TL |
| NFR-05 kullanılabilirlik | Her rol için en az 3 katılımcı. Aynı kişi iki rolü de üstlenebilir, yani en az 3 kişi gerekir; ekip üyeleri katılımcı olmaz. Görev formu, süre ölçümü, tekrar ve hata sayısı, yorumlar. Uzaktan ekran paylaşımıyla da yapılabilir. | 0 TL |
| NFR-06 / NFR-09 | 30 yazılı senaryo gerçek LLM ile; cevap–veritabanı karşılaştırması ve kelime/cümle sayımı betikle otomatik | Ücretsiz kota |
| NFR-07 hata toleransı | Sahte servislerin hata ve zaman aşımı modları; veritabanı hatası için işlem ortasında hata fırlatan test | 0 TL |
| NFR-08 tanıma doğruluğu | 60 kayıt, otomatik karşılaştırma betiği ve jiwer ile WER (4.2) | Ücretsiz kota |

### 4.8 Gizli bilgiler ve kişisel veri

- API anahtarları yalnızca `.env` dosyasında tutulur; `.env` `.gitignore`'dadır ve depoda yalnızca anahtarsız `.env.example` bulunur. CI gerçek servis kullanmadığı için GitHub Secrets gerekmez.
- Örnek veride gerçek kişi adı ve telefon kullanılmaz. Ses kayıtları yalnızca iki ekip üyesine aittir ve yazılı izinle `Test_Data/` altında tutulur.
- KVKK aydınlatma metni görüşme ekranında gösterilir; asistan randevu bilgilerini almadan önce bunu söyler (SRS 2.4) ve müşteri kaydına bilgilendirme zamanı yazılır.

### 4.9 UAT'de uygulamanın değerlendirici gruba sunulması

- **Birincil:** Değerlendirici grup uygulamayı README'deki komutlarla kendi bilgisayarında çalıştırır. Groq anahtarını kendileri ücretsiz alır (kredi kartı gerekmez). Mikrofon `localhost` üzerinde HTTPS olmadan çalışır.
- **Yedek:** UAT oturumu boyunca uygulama bizim bilgisayarımızda çalışır ve **Cloudflare Quick Tunnel** ile geçici bir HTTPS adresinden açılır. Ücretsizdir ve hesap gerektirmez; tarayıcı mikrofon için HTTPS istediğinden gereklidir.

## 5. Maliyet özeti

| Kalem | Seçim | Tahmini maliyet |
|---|---|---|
| Konuşma tanıma | Groq Whisper Large v3 Turbo, ücretsiz kademe | 0 $ |
| Dil modeli | Groq gpt-oss-120b, ücretsiz kademe; gerekirse ücretli kademe | 0 $ (en kötü durumda 2 $'ın altında) |
| Ses sentezi | Piper, yerel | 0 $ |
| Sessizlik algılama | @ricky0123/vad-web | 0 $ |
| Veritabanı | SQLite | 0 $ |
| CI | GitHub Actions | 0 $ |
| Performans testi | k6 | 0 $ |
| UAT erişimi | Yerel kurulum veya Cloudflare Quick Tunnel | 0 $ |
| **Toplam** | | **0 $, en kötü durumda 2 $'ın altında** |

## 6. SRS'ten bilinçli sapmalar

| Konu | SRS | Bizim uygulamamız | Gerekçe |
|---|---|---|---|
| TTS bağlantısı | 6.2: giden HTTPS servisi | Yerel Piper, aynı `TextToSpeech` arayüzü | SRS 2.4 sağlayıcı seçimini ekibe bırakır; maliyet 0, gecikme düşük |
| Görüşme durumu | 5.1: Asistanda, Devredildi, Kapandı | "Bitti" son durumu eklendi | Devirsiz biten görüşmenin durumu tanımsızdı (Y-12) |
| Telefon denemesi | Sınır yok | Görüşme başına 3 farklı numara | Kabul edilen kimlik riskini azaltma (Y-10) |

Bu sapmalar işlevsel gereksinimlerin hiçbirini kaldırmaz veya zayıflatmaz. Test Case ve RTM'de ilgili satırlarda bu belgeye atıf yapılır.

## 7. Kaynaklar

- Groq, Whisper Large v3 Turbo model sayfası ve hız sınırları: console.groq.com/docs/model/whisper-large-v3-turbo, console.groq.com/docs/rate-limits
- Groq, Speech-to-Text belgeleri (`verbose_json`, `prompt`): console.groq.com/docs/speech-to-text
- Groq gpt-oss-120b fiyat değişikliği (1 Aralık 2026): pricingsaas.com/news/article/groq-raised-gpt-oss-120b-and-20b-token-prices
- OpenRouter hız sınırları: openrouter.ai/docs/api/reference/limits
- Piper (OHF-Voice/piper1-gpl) ve Türkçe sesler: github.com/OHF-Voice/piper1-gpl, huggingface.co/rhasspy/piper-voices (tr/tr_TR)
- @ricky0123/vad-web: github.com/ricky0123/vad
- Google Cloud Text-to-Speech fiyatlandırması: cloud.google.com/text-to-speech/pricing
- jiwer (WER hesaplama), k6 (yük testi), faster-whisper: proje sayfaları
