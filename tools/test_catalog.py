"""EmlakAsistan test case kataloğu: Test_Cases.xlsx, Traceability_Matrix.xlsx ve STP sayılarının tek kaynağı.

Zaman gösterimi: "G" testin referans günüdür (bir Pazartesi). "Şimdi" testlerde sabitlenmiş saattir (FixedClock).
Ortak veri: User Stories "Ortak test verisi" + Test_Data/seed (1024, 1025, 1026, 1030 satıldı, 2051 arsa, D-1, D-2).
Tasarım referansları (BVA-x, EP-x, DT-x, ST-x, EG-x) Test_Design.pdf içindedir. Y-xx: Technical_Decisions.pdf.
"""

# Gereksinimler ve öncelikleri (SRS v2)
REQUIREMENTS = {
    "FR-01": ("Sesli görüşme, konuşma turu ve transkript", "Must"),
    "FR-02": ("Karşılama: ofis adı, yapay zekâ asistanı, yazıya dökülme", "Must"),
    "FR-03": ("İlanı numara veya tarifle tanıma, onay olmadan randevuya geçmeme", "Must"),
    "FR-04": ("Olmayan veya aktif olmayan ilan için randevu oluşturmama", "Must"),
    "FR-05": ("Şartlara uyan en ucuz 3 aktif ilanı önerme, sebep söyleme", "Must"),
    "FR-06": ("İlan sorularını yalnızca veritabanından cevaplama", "Must"),
    "FR-07": ("Danışmanın müsait aralıklarında boş saat bulma, en fazla 3 öneri", "Must"),
    "FR-08": ("Randevu oluşturma, kayıt öncesi kural kontrolü, özet", "Must"),
    "FR-09": ("Telefonla eşleşen randevuyu iptal etme", "Must"),
    "FR-10": ("Randevuyu tek işlemle başka saate taşıma", "Must"),
    "FR-11": ("İnsan danışmana devir ve devir özeti", "Must"),
    "FR-12": ("Danışman paneli: kendi randevuları ve devirler", "Must"),
    "FR-13": ("Danışmanın müsait aralık ekleyip silmesi", "Must"),
    "FR-14": ("Kayıttan önce sesli tekrar ve onay", "Must"),
    "FR-15": ("Anlaşılamama, düşük güven, 60 sn ve mikrofon izni", "Must"),
    "FR-16": ("Yönetici paneli ve danışman adına müsaitlik", "Must"),
    "NFR-01": ("İlan sorgularının %95'i 2 sn içinde (20 VU, 60 sn)", "Must"),
    "NFR-02": ("Sesli cevabın başlaması medyan ≤ 6 sn", "Should"),
    "NFR-03": ("Erişim kontrolü: 401 / 403", "Must"),
    "NFR-04": ("Girdi doğrulama, 4xx, hiçbir girdi 5xx vermez", "Must"),
    "NFR-05": ("Kullanılabilirlik: %80 görev başarısı", "Must"),
    "NFR-06": ("Uydurma bilgi sıfır (30 senaryo)", "Must"),
    "NFR-07": ("Dış servis ve veritabanı hatalarına dayanıklılık", "Must"),
    "NFR-08": ("Önemli bilgilerin ≥ %90 doğru tanınması", "Must"),
    "NFR-09": ("Cevapların %90'ı ≤ 40 kelime ve ≤ 3 cümle", "Should"),
}
BUSINESS_RULES = {
    "BR-01": "Çakışma yasağı",
    "BR-02": "Randevu zamanı (aralık içi, :00/:30, ≥ 2 sa, ≤ 14 gün)",
    "BR-03": "İptal ve taşıma en geç 2 saat önce",
    "BR-04": "Telefon başına en fazla 3 aktif randevu",
    "BR-05": "Yalnızca aktif ilana randevu",
    "BR-06": "Randevusu olan aralık silinemez",
}

# Gereksinim -> User Story / kabul kriteri ve use case (işveren belgelerinden)
REQ_TRACE = {
    "FR-01": ("US-01", [], "UC-01"),
    "FR-02": ("US-01", ["AC-01.3"], "UC-01"),
    "FR-03": ("US-01", ["AC-01.1", "AC-01.2"], "UC-01"),
    "FR-04": ("US-04", ["AC-04.1", "AC-04.4"], "UC-02"),
    "FR-05": ("US-04", ["AC-04.2", "AC-04.3"], "UC-02"),
    "FR-06": ("US-02", ["AC-02.1", "AC-02.2"], "UC-02"),
    "FR-07": ("US-03, US-08", ["AC-03.7", "AC-08.1", "AC-08.2"], "UC-01"),
    "FR-08": ("US-03", ["AC-03.1", "AC-03.2", "AC-03.3", "AC-03.6"], "UC-01"),
    "FR-09": ("US-05", ["AC-05.1", "AC-05.2", "AC-05.4"], "UC-03"),
    "FR-10": ("US-05", ["AC-05.3"], "UC-03"),
    "FR-11": ("US-06", ["AC-06.1", "AC-06.2"], "UC-04"),
    "FR-12": ("US-07", ["AC-07.1", "AC-07.2"], "UC-05"),
    "FR-13": ("US-08", ["AC-08.1", "AC-08.3", "AC-08.4"], "UC-05"),
    "FR-14": ("US-03, US-05", ["AC-03.4", "AC-03.5"], "UC-01, UC-03"),
    "FR-15": ("US-09", ["AC-09.1", "AC-09.2", "AC-09.3"], "UC-01"),
    "FR-16": ("US-10", ["AC-10.1", "AC-10.2", "AC-10.3"], "UC-05"),
    "NFR-01": ("N/A", [], "N/A"),
    "NFR-02": ("N/A", [], "N/A"),
    "NFR-03": ("US-07, US-10", ["AC-07.2", "AC-10.3"], "UC-05"),
    "NFR-04": ("US-03, US-08", ["AC-03.4", "AC-08.4"], "UC-01, UC-05"),
    "NFR-05": ("N/A", [], "N/A"),
    "NFR-06": ("US-02", ["AC-02.2"], "UC-02"),
    "NFR-07": ("US-09", [], "UC-01"),
    "NFR-08": ("US-09", [], "UC-01"),
    "NFR-09": ("US-02", ["AC-02.1"], "UC-02"),
    "BR-01": ("US-03", ["AC-03.2"], "UC-01"),
    "BR-02": ("US-03, US-08", ["AC-03.7", "AC-08.2"], "UC-01"),
    "BR-03": ("US-05", ["AC-05.2"], "UC-03"),
    "BR-04": ("US-03", ["AC-03.3"], "UC-01"),
    "BR-05": ("US-04", ["AC-04.1"], "UC-01, UC-02"),
    "BR-06": ("US-08", ["AC-08.3"], "UC-05"),
}

P, N = "Pozitif", "Negatif"
UNIT, INT, SYS, NFR = "Unit", "Integration", "System", "System (NFR)"
AUTO, MAN = "Otomatik", "Manuel"

PRE_SLOT = "Şimdi: G-2 09:00:00. D-1'in G günü tek müsait aralığı 10:00-12:00. Başka randevu yok."
PRE_NOW10 = "Şimdi: G 10:00:00 (sabit saat). D-1'in G ve sonraki 14 gün 09:00-18:00 aralıkları var."
PRE_BR01 = "Şimdi: G-2 09:00. D-1'in G günü 08:00-18:00 aralığı ve G 10:00'da aktif randevusu var."
PRE_SEED = "Ortak test verisi yüklü (seed). Sahte LLM/STT/TTS."

# (id, reqs, acs, amaç, seviye, teknik, tür, ön koşul, test verisi, adımlar, beklenen sonuç, tasarım ref., yürütme)
T = []


def tc(*row):
    T.append(row)


# ---------------------------------------------------------------- UNIT: BR-02 a / b (aralık içi, dakika)
tc("TC-U-01", ["BR-02", "FR-08"], ["AC-03.7"], "Aralığın başlangıcındaki randevu kabul edilir", UNIT, "BVA", P,
   PRE_SLOT, "Başlangıç G 10:00", "randevu_kurallarini_kontrol_et() çağrılır", "Geçerli; ihlal listesi boş", "BVA-1", AUTO)
tc("TC-U-02", ["BR-02", "FR-08"], ["AC-03.7"], "Son geçerli başlangıç (bitiş = aralık sonu) kabul edilir", UNIT, "BVA", P,
   PRE_SLOT, "Başlangıç G 11:00", "Kural kontrolü çağrılır", "Geçerli", "BVA-1", AUTO)
tc("TC-U-03", ["BR-02", "FR-08"], ["AC-03.7"], "Aralık sonunu 30 dk aşan randevu reddedilir", UNIT, "BVA", N,
   PRE_SLOT, "Başlangıç G 11:30", "Kural kontrolü çağrılır", "Geçersiz; ihlal kodu BR-02", "BVA-1", AUTO)
tc("TC-U-04", ["BR-02", "FR-08"], [], "Aralık başından önce başlayan randevu reddedilir", UNIT, "BVA", N,
   PRE_SLOT, "Başlangıç G 09:30", "Kural kontrolü çağrılır", "Geçersiz; BR-02", "BVA-1", AUTO)
tc("TC-U-05", ["BR-02", "FR-07"], [], "Müsait aralık girilmemiş güne randevu verilmez", UNIT, "EP", N,
   PRE_SLOT, "Başlangıç G+1 10:00 (aralık yok)", "Kural kontrolü çağrılır", "Geçersiz; BR-02", "EP-4", AUTO)
tc("TC-U-06", ["BR-02", "FR-08"], [], "Başlama dakikası :00/:30 dışında olamaz", UNIT, "EP", N,
   PRE_SLOT, "Başlangıç G 10:15 ve G 10:45", "Her değer için kural kontrolü çağrılır", "İkisi de geçersiz; BR-02", "EP-4", AUTO)
tc("TC-U-07", ["BR-02", "FR-08"], [], "Başlama dakikası :30 kabul edilir", UNIT, "EP", P,
   PRE_SLOT, "Başlangıç G 10:30", "Kural kontrolü çağrılır", "Geçerli", "EP-4", AUTO)
# BR-02 c
tc("TC-U-08", ["BR-02", "FR-08"], [], "Tam 2 saat sonraki başlangıç kabul edilir (Y-04)", UNIT, "BVA", P,
   PRE_NOW10, "Şimdi G 10:00:00; başlangıç G 12:00", "Kural kontrolü çağrılır", "Geçerli", "BVA-2", AUTO)
tc("TC-U-09", ["BR-02", "FR-08"], [], "2 saatten 1 sn kısa süre reddedilir", UNIT, "BVA", N,
   PRE_NOW10, "Şimdi G 10:00:01; başlangıç G 12:00", "Kural kontrolü çağrılır", "Geçersiz; BR-02", "BVA-2", AUTO)
tc("TC-U-10", ["BR-02", "FR-08"], [], "2 saatten 1 sn uzun süre kabul edilir", UNIT, "BVA", P,
   PRE_NOW10, "Şimdi G 09:59:59; başlangıç G 12:00", "Kural kontrolü çağrılır", "Geçerli", "BVA-2", AUTO)
# BR-02 d
tc("TC-U-11", ["BR-02", "FR-08"], [], "Tam 14 gün sonraki başlangıç kabul edilir", UNIT, "BVA", P,
   PRE_NOW10, "Şimdi G 10:00:00; başlangıç G+14 10:00", "Kural kontrolü çağrılır", "Geçerli", "BVA-3", AUTO)
tc("TC-U-12", ["BR-02", "FR-08"], [], "14 günü 30 dk aşan başlangıç reddedilir", UNIT, "BVA", N,
   PRE_NOW10, "Şimdi G 10:00:00; başlangıç G+14 10:30", "Kural kontrolü çağrılır", "Geçersiz; BR-02", "BVA-3", AUTO)
tc("TC-U-13", ["BR-02", "FR-08"], [], "14 günden 30 dk önceki başlangıç kabul edilir", UNIT, "BVA", P,
   PRE_NOW10, "Şimdi G 10:00:00; başlangıç G+14 09:30", "Kural kontrolü çağrılır", "Geçerli", "BVA-3", AUTO)
# BR-01
tc("TC-U-14", ["BR-01", "FR-08"], [], "Mevcut randevu başladığında biten randevu kabul edilir", UNIT, "BVA", P,
   PRE_BR01, "Yeni başlangıç G 09:00 (biter 10:00)", "Kural kontrolü çağrılır", "Geçerli", "BVA-4", AUTO)
tc("TC-U-15", ["BR-01", "FR-08"], [], "Mevcut randevudan 30 dk önce başlayan çakışır", UNIT, "BVA", N,
   PRE_BR01, "Yeni başlangıç G 09:30", "Kural kontrolü çağrılır", "Geçersiz; BR-01", "BVA-4", AUTO)
tc("TC-U-16", ["BR-01", "FR-08"], ["AC-03.2"], "Mevcut randevunun ortasında başlayan çakışır", UNIT, "BVA", N,
   PRE_BR01, "Yeni başlangıç G 10:30", "Kural kontrolü çağrılır", "Geçersiz; BR-01", "BVA-4", AUTO)
tc("TC-U-17", ["BR-01", "FR-08"], [], "Mevcut randevu bittiğinde başlayan kabul edilir", UNIT, "BVA", P,
   PRE_BR01, "Yeni başlangıç G 11:00", "Kural kontrolü çağrılır", "Geçerli", "BVA-4", AUTO)
tc("TC-U-18", ["BR-01"], [], "Çakışma danışman bazındadır: başka danışmana aynı saat verilebilir", UNIT, "EP", P,
   PRE_BR01 + " D-2'nin G 08:00-18:00 aralığı var.", "D-2 için başlangıç G 10:00", "Kural kontrolü çağrılır", "Geçerli", "EP-5", AUTO)
# BR-03
tc("TC-U-19", ["BR-03", "FR-09"], ["AC-05.2"], "Başlangıca 1 sa 59 dk 59 sn kala iptal reddedilir", UNIT, "BVA", N,
   "Aktif randevu G 12:00.", "Şimdi G 10:00:01", "iptal_edilebilir_mi() çağrılır", "Hayır; BR-03", "BVA-5", AUTO)
tc("TC-U-20", ["BR-03", "FR-09"], [], "Tam 2 saat kala iptal kabul edilir", UNIT, "BVA", P,
   "Aktif randevu G 12:00.", "Şimdi G 10:00:00", "iptal_edilebilir_mi() çağrılır", "Evet", "BVA-5", AUTO)
tc("TC-U-21", ["BR-03", "FR-10"], [], "2 saatten 1 sn fazla kala taşıma kabul edilir", UNIT, "BVA", P,
   "Aktif randevu G 12:00.", "Şimdi G 09:59:59", "tasinabilir_mi() çağrılır", "Evet", "BVA-5", AUTO)
# BR-04
tc("TC-U-22", ["BR-04", "FR-08"], [], "2 aktif randevulu numaraya 3. randevu verilir", UNIT, "BVA", P,
   "0555 000 00 01 numarasının 2 aktif randevusu var.", "3. randevu isteği", "Kural kontrolü çağrılır", "Geçerli", "BVA-6", AUTO)
tc("TC-U-23", ["BR-04", "FR-08"], ["AC-03.3"], "3 aktif randevulu numaranın 4. isteği reddedilir", UNIT, "BVA", N,
   "0555 000 00 01 numarasının 3 aktif randevusu var.", "4. randevu isteği", "Kural kontrolü çağrılır", "Geçersiz; BR-04", "BVA-6", AUTO)
tc("TC-U-24", ["BR-04"], [], "İptal edilmiş ve başlamış randevular sayılmaz (Y-11)", UNIT, "EP", P,
   "Numaranın 2 aktif, 1 iptal, 1 başlamış (durum Aktif, başlangıç < şimdi) randevusu var.", "Yeni randevu isteği",
   "Kural kontrolü çağrılır", "Geçerli (sayılan aktif randevu 2)", "EP-6", AUTO)
# BR-05 / FR-04
tc("TC-U-25", ["BR-05", "FR-04"], ["AC-04.1"], "Satılmış ilana randevu verilmez", UNIT, "EP", N,
   PRE_SEED, "İlan 1030 (satıldı)", "Kural kontrolü çağrılır", "Geçersiz; BR-05", "EP-1", AUTO)
tc("TC-U-26", ["BR-05", "FR-04"], [], "Pasif ilana randevu verilmez", UNIT, "EP", N,
   PRE_SEED + " İlan 1031 pasif.", "İlan 1031", "Kural kontrolü çağrılır", "Geçersiz; BR-05", "EP-1", AUTO)
tc("TC-U-27", ["FR-04", "FR-03"], ["AC-04.4"], "Olmayan ilan numarası bulunamaz", UNIT, "EP", N,
   PRE_SEED, "İlan 9999", "ilan_getir(9999) çağrılır", "Sonuç yok; hata kodu ILAN_YOK", "EP-1", AUTO)
tc("TC-U-28", ["FR-03"], ["AC-01.1"], "Aktif ilan numarayla bulunur", UNIT, "EP", P,
   PRE_SEED, "İlan 1024", "ilan_getir(1024) çağrılır", "Daire, Merkez, 18.000 TL, aktif", "EP-1", AUTO)
tc("TC-U-29", ["FR-08", "BR-05", "BR-02"], [], "Birden çok kural bozuksa değerlendirme sırasındaki ilk ihlal döner", UNIT,
   "Decision Table", N, PRE_SLOT, "İlan 1030 (satıldı) ve başlangıç G 10:15", "Kural kontrolü çağrılır",
   "İhlal kodu BR-05 (DT-1 sırası: girdi, BR-05, BR-02 b, c, d, a, BR-04, BR-01)", "DT-1 K10", AUTO)
tc("TC-U-30", ["FR-08"], ["AC-03.1"], "Bütün koşullar sağlanınca randevu oluşturulabilir", UNIT, "Decision Table", P,
   PRE_SLOT, "İlan 1024, G 10:00, telefon 05550000001 (0 randevu)", "Kural kontrolü çağrılır", "Geçerli", "DT-1 K1", AUTO)

# ---------------------------------------------------------------- UNIT: NFR-04 girdi doğrulama
tc("TC-U-31", ["NFR-04"], [], "Geçerli telefon kabul edilir", UNIT, "EP", P,
   "-", "05321111111", "telefon_dogrula() çağrılır", "Geçerli", "BVA-7", AUTO)
tc("TC-U-32", ["NFR-04", "FR-14"], ["AC-03.4"], "10 haneli telefon reddedilir", UNIT, "BVA", N,
   "-", "0532111111", "telefon_dogrula()", "Geçersiz; mesaj '05 ile başlayan 11 hane'", "BVA-7", AUTO)
tc("TC-U-33", ["NFR-04"], [], "12 haneli telefon reddedilir", UNIT, "BVA", N,
   "-", "053211111111", "telefon_dogrula()", "Geçersiz", "BVA-7", AUTO)
tc("TC-U-34", ["NFR-04"], [], "05 ile başlamayan veya rakam dışı karakterli telefon reddedilir", UNIT, "EP", N,
   "-", "04321111111, 0532abc1111, boş dize", "Her değer için telefon_dogrula()", "Üçü de geçersiz", "EP-2", AUTO)
tc("TC-U-35", ["NFR-04"], [], "Ad uzunluk sınırları", UNIT, "BVA", N,
   "-", "1 harf (ret), 2 harf (kabul), 50 harf (kabul), 51 harf (ret)", "Her değer için ad_dogrula()",
   "Ret, kabul, kabul, ret", "BVA-8", AUTO)
tc("TC-U-36", ["NFR-04"], [], "Türkçe harfli ve boşluklu ad kabul edilir", UNIT, "EP", P,
   "-", "Ayşe Gül Çağlar Öztürk", "ad_dogrula()", "Geçerli", "EP-3", AUTO)
tc("TC-U-37", ["NFR-04"], [], "Rakam, HTML veya SQL içeren ad reddedilir", UNIT, "EP", N,
   "-", "Ali3, <b>Ali</b>, Ali'; DROP TABLE musteri;--", "Her değer için ad_dogrula()", "Üçü de geçersiz", "EP-3", AUTO)
tc("TC-U-38", ["NFR-04"], [], "Tanınan metin uzunluğu sınırları", UNIT, "BVA", N,
   "-", "0, 1, 1000, 1001 karakter", "Her değer için metin_dogrula()", "Ret, kabul, kabul, ret", "BVA-9", AUTO)
tc("TC-U-39", ["NFR-04", "FR-15"], [], "Ses süresi sınırları (Y-15)", UNIT, "BVA", N,
   "-", "0,49 / 0,50 / 60,00 / 60,01 sn", "Her değer için ses_dogrula()", "Ret, kabul, kabul, ret", "BVA-10", AUTO)
tc("TC-U-40", ["NFR-04"], [], "İlan numarası yalnızca rakamdan oluşur", UNIT, "EP", N,
   "-", "1024 (kabul), 10a4 (ret), boş (ret)", "Her değer için ilan_no_dogrula()", "Kabul, ret, ret", "EP-2", AUTO)

# ---------------------------------------------------------------- UNIT: FR-13 müsait aralık (Y-02, Y-03)
tc("TC-U-41", ["FR-13", "NFR-04"], ["AC-08.4"], "Bitişi başlangıçtan önce olan aralık reddedilir", UNIT, "EP", N,
   "Şimdi G-1 09:00.", "G 16:00-13:00", "aralik_dogrula()", "Geçersiz; 'Bitiş saati başlangıçtan sonra olmalı'", "BVA-11", AUTO)
tc("TC-U-42", ["FR-13"], [], "Bitişi başlangıca eşit aralık reddedilir", UNIT, "BVA", N,
   "Şimdi G-1 09:00.", "G 13:00-13:00", "aralik_dogrula()", "Geçersiz", "BVA-11", AUTO)
tc("TC-U-43", ["FR-13"], [], "Aralık süresi sınırı 60 dk (Y-03)", UNIT, "BVA", N,
   "Şimdi G-1 09:00.", "G 13:00-13:30 (ret), G 13:00-14:00 (kabul)", "aralik_dogrula()",
   "Ret ('en az 60 dakika'), kabul", "BVA-11", AUTO)
tc("TC-U-44", ["FR-13"], [], "Aynı günde çakışan aralık reddedilir", UNIT, "EP", N,
   "D-2'nin G 10:00-12:00 aralığı var.", "G 11:30-14:00", "aralik_dogrula()", "Geçersiz; çakışma", "EP-7", AUTO)
tc("TC-U-45", ["FR-13"], [], "Uç uca aralık kabul edilir, kayıtta ayrı kalır (Y-02, CR-01)", UNIT, "EP", P,
   "D-2'nin G 10:00-12:00 aralığı var.", "G 12:00-14:00", "aralik_dogrula() ve kaydet", "Geçerli; iki ayrı aralık", "EP-7", AUTO)
tc("TC-U-46", ["FR-13", "BR-02"], [], "Gün penceresi: bugün+14 kabul, bugün+15 ret (Y-03)", UNIT, "BVA", N,
   "Şimdi G 09:00.", "G+14 10:00-12:00 (kabul), G+15 10:00-12:00 (ret)", "aralik_dogrula()", "Kabul, ret", "BVA-11", AUTO)
tc("TC-U-47", ["FR-13", "NFR-04"], [], "Saat listesi dışındaki saat reddedilir (Y-03)", UNIT, "EP", N,
   "Şimdi G-1 09:00.", "07:30-09:00, 20:00-21:30, 10:15-12:00", "aralik_dogrula()", "Üçü de geçersiz", "EP-7", AUTO)

# ---------------------------------------------------------------- UNIT: FR-07 boş saat önerisi (Y-01)
tc("TC-U-48", ["FR-07"], ["AC-08.1"], "Zaman belirtilmezse en erken 3 boş saat önerilir", UNIT, "EP", P,
   "Şimdi G-1 09:00. D-2'nin G 13:00-16:00 aralığı var, randevu yok.", "Gün G, saat belirtilmedi",
   "bos_saatleri_bul()", "13:00, 13:30, 14:00", "Y-01", AUTO)
tc("TC-U-49", ["FR-07", "BR-02"], ["AC-08.2"], "Geçersiz saat istenirse ona en yakın 3 saat önerilir", UNIT, "EP", P,
   "Şimdi G-1 09:00. D-2'nin G 13:00-16:00 aralığı var.", "Gün G, saat 15:30", "bos_saatleri_bul()",
   "14:00, 14:30, 15:00 (kronolojik)", "Y-01", AUTO)
tc("TC-U-50", ["FR-07", "BR-02"], ["AC-03.7"], "AC-03.7: 10:00-12:00 aralığında 11:30 istenince öneriler", UNIT, "EP", P,
   "Şimdi G-1 09:00. D-2'nin G 10:00-12:00 aralığı var.", "Gün G, saat 11:30", "bos_saatleri_bul()",
   "10:00, 10:30, 11:00", "Y-01", AUTO)
tc("TC-U-51", ["FR-07", "BR-01"], [], "Dolu saatler öneriye girmez", UNIT, "EP", P,
   "Şimdi G-1 09:00. D-2'nin G 13:00-16:00 aralığı ve G 13:00 randevusu var.", "Gün G, saat belirtilmedi",
   "bos_saatleri_bul()", "14:00, 14:30, 15:00", "Y-01", AUTO)
tc("TC-U-52", ["FR-07"], [], "14 gün içinde boş saat yoksa boş liste döner", UNIT, "EP", N,
   "D-1'in hiç müsait aralığı yok.", "Zaman belirtilmedi", "bos_saatleri_bul()", "Boş liste; neden 'MUSAIT_SAAT_YOK'", "Y-01", AUTO)

# ---------------------------------------------------------------- UNIT: FR-05 / FR-03 arama (Y-05, Y-06)
tc("TC-U-53", ["FR-05", "BR-05"], ["AC-04.2"], "Şartlarla arama yalnızca uyan aktif ilanları döndürür", UNIT, "EP", P,
   PRE_SEED, "Merkez, 3+1, kiralık, en fazla 20.000", "ilan_ara()", "En fazla 3 ilan; hepsi aktif, Merkez, 3+1, kiralık, ≤ 20.000; 1030 yok",
   "EP-8", AUTO)
tc("TC-U-54", ["FR-05", "FR-03"], [], "4 uyan ilanda en ucuz 3'ü, eşitlikte küçük numara önce", UNIT, "EP", P,
   "4 uyan aktif ilan: 15.000 (no 1101), 16.000 (1102), 16.000 (1100), 19.000 (1103).", "Aynı şartlar", "ilan_ara()",
   "1101, 1100, 1102", "Y-05", AUTO)
tc("TC-U-55", ["FR-05"], ["AC-04.3"], "Uygun ilan yoksa tek engelleyen şart söylenir", UNIT, "Decision Table", N,
   PRE_SEED, "Merkez, 3+1, kiralık, en fazla 10.000", "ilan_ara()", "Sonuç yok; engelleyen şart: en yüksek fiyat", "DT-3 K2", AUTO)
tc("TC-U-56", ["FR-05"], [], "İki şart ayrı ayrı engelliyorsa ikisi de söylenir", UNIT, "Decision Table", N,
   "Seed + özel veri (Test_Design DT-3).", "DT-3 K3 verisi", "ilan_ara()", "Sonuç yok; iki engelleyen şart (sabit sırayla)", "DT-3 K3", AUTO)
tc("TC-U-57", ["FR-05"], [], "Hiçbir şart tek başına yetmiyorsa genel mesaj", UNIT, "Decision Table", N,
   PRE_SEED, "Arsa, kiralık, Çünür, 5+1, en fazla 1.000", "ilan_ara()", "Sonuç yok; 'şartların hepsine birden uyan ilan yok'", "DT-3 K4", AUTO)

# ---------------------------------------------------------------- UNIT: BR-06 aralık silme
tc("TC-U-58", ["BR-06", "FR-13"], ["AC-08.3"], "Aktif randevusu olan aralık silinemez", UNIT, "Decision Table", N,
   "D-2'nin G 13:00-16:00 aralığında G 14:00 aktif randevusu var. Şimdi G-1.", "Aralığı sil", "araligi_sil()",
   "Silinmez; BR-06; randevu saati 14:00 döner", "DT-5 K1", AUTO)
tc("TC-U-59", ["BR-06", "FR-13"], [], "Aktif randevusu olmayan aralık silinir", UNIT, "Decision Table", P,
   "(a) Aralıktaki tek randevu İptal durumunda (b) aralıkta hiç randevu yok.", "Aralığı sil", "araligi_sil()",
   "İki durumda da silinir", "DT-5 K3-K4", AUTO)
tc("TC-U-60", ["BR-06"], [], "Süren randevusu olan aralık silinemez (Y-11)", UNIT, "Decision Table", N,
   "Aralıktaki randevu G 14:00, şimdi G 14:20 (durum Aktif).", "Aralığı sil", "araligi_sil()", "Silinmez; BR-06", "DT-5 K2", AUTO)

# ---------------------------------------------------------------- UNIT: durum geçişleri
tc("TC-U-61", ["FR-09"], [], "Randevu: Aktif → İptal geçerli", UNIT, "State Transition", P,
   "Aktif randevu G 14:00, şimdi G 09:00.", "Olay: iptal", "durum_gecisi()", "Durum İptal", "ST-1 G1", AUTO)
tc("TC-U-62", ["FR-09", "FR-10"], [], "Randevu: son durumlardan geçiş yapılamaz", UNIT, "State Transition", N,
   "Durumu İptal, Taşındı ve Tamamlandı olan üç randevu.", "Olay: iptal ve taşı", "durum_gecisi()",
   "Altı denemenin hepsi reddedilir; durum değişmez", "ST-1 G4-G6", AUTO)
tc("TC-U-63", ["FR-12"], [], "Randevu: başlangıç + 60 dk'da Tamamlandı (Y-11)", UNIT, "BVA", P,
   "Aktif randevu G 14:00.", "Şimdi G 14:59:59 ve G 15:00:00", "durum_hesapla()", "Aktif, Tamamlandı", "BVA-13", AUTO)
tc("TC-U-64", ["FR-11", "FR-12"], [], "Görüşme: Asistanda → Devredildi → Kapandı", UNIT, "State Transition", P,
   "Yeni görüşme.", "Olaylar: devir, danışman kapatır", "durum_gecisi()", "Devredildi, sonra Kapandı", "ST-2 G1-G2", AUTO)
tc("TC-U-65", ["FR-01"], [], "Görüşme: Asistanda → Bitti (Kapat, Y-12)", UNIT, "State Transition", P,
   "Yeni görüşme.", "Olay: kapat", "durum_gecisi()", "Bitti", "ST-2 G3", AUTO)
tc("TC-U-66", ["FR-11"], ["AC-06.2"], "Görüşme: Devredildi iken Kapat durumu değiştirmez", UNIT, "State Transition", P,
   "Devredilmiş görüşme.", "Olay: kapat", "durum_gecisi()", "Devredildi kalır", "ST-2 G4", AUTO)
tc("TC-U-67", ["FR-11", "FR-12"], [], "Görüşme: geçersiz geçişler reddedilir", UNIT, "State Transition", N,
   "Bitti, Kapandı ve Asistanda durumunda üç görüşme.", "Bitti→devir, Kapandı→devir, Asistanda→danışman kapatır",
   "durum_gecisi()", "Üçü de reddedilir; durum değişmez", "ST-2 G5-G7", AUTO)

# ---------------------------------------------------------------- UNIT: FR-15 anlaşılamama (Y-13, Y-14)
tc("TC-U-68", ["FR-15"], [], "STT güven eşiği sınırı 0,55", UNIT, "BVA", N,
   "Eşik 0,55.", "Güven 0,54 / 0,55 / 0,56", "anlasildi_mi()", "Hayır, evet, evet", "BVA-12", AUTO)
tc("TC-U-69", ["FR-15"], ["AC-09.1"], "Boş STT sonucunda tekrar istenir, işlem yapılmaz", UNIT, "EP", N,
   "Görüşme açık.", "STT sonucu boş dize", "tur_isle()", "Cevap 'tekrar söyler misiniz'; araç çağrısı yok", "ST-3", AUTO)
tc("TC-U-70", ["FR-15"], ["AC-09.2"], "Art arda 2 başarısız turda devir önerilir", UNIT, "State Transition", N,
   "Görüşme açık.", "İki ardışık boş sonuç", "tur_isle() iki kez", "İkinci cevapta devir önerisi", "ST-3 G2", AUTO)
tc("TC-U-71", ["FR-15"], [], "Araya başarılı tur girerse sayaç sıfırlanır", UNIT, "State Transition", P,
   "Görüşme açık.", "Başarısız, başarılı, başarısız", "tur_isle() üç kez", "Devir önerisi yapılmaz", "ST-3 G3", AUTO)

# ---------------------------------------------------------------- UNIT: FR-11 devir hedefi, FR-14 onay
tc("TC-U-72", ["FR-11"], ["AC-06.1"], "Devir son konuşulan ilanın danışmanına gider", UNIT, "Decision Table", P,
   PRE_SEED, "Konuşulan ilanlar: 1024 (D-1), sonra 2051 (D-2)", "devir_hedefi()", "D-2", "DT-4 K1", AUTO)
tc("TC-U-73", ["FR-11"], [], "Hiç ilan konuşulmadıysa varsayılan danışmana gider", UNIT, "Decision Table", P,
   PRE_SEED + " Varsayılan danışman D-1.", "Konuşulan ilan yok", "devir_hedefi()", "D-1", "DT-4 K2", AUTO)
tc("TC-U-74", ["FR-14"], [], "Telefon sesli tekrarda rakam rakam okunur", UNIT, "EP", P,
   "-", "05321111111", "onay_metni()", "'sıfır beş üç iki bir bir bir bir bir bir bir' içerir; ad, ilan no, tarih, saat da var", "ST-4", AUTO)
tc("TC-U-75", ["FR-14"], ["AC-03.5"], "Sesli onay reddedilirse kayıt yapılmaz, bilgi yeniden istenir", UNIT, "State Transition", N,
   "Diyalog 'onay bekleniyor' durumunda.", "Müşteri: 'hayır, yanlış'", "tur_isle()", "Randevu kaydı yok; aşama 'bilgi_bekleniyor'; telefon yeniden istenir", "ST-4 G3", AUTO)

# ---------------------------------------------------------------- UNIT: Türkçe sayı normalleştirme (R-19)
tc("TC-U-76", ["FR-14", "NFR-08"], [], "Sözlü telefon numarası rakama çevrilir", UNIT, "EP", P,
   "-", "'sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, sıfır bir'", "normallestir()", "05550000001", "EG-1", AUTO)
tc("TC-U-77", ["FR-05", "NFR-08"], [], "Sözlü fiyat rakama çevrilir", UNIT, "EP", P,
   "-", "'on sekiz bin', 'üç milyon iki yüz bin', '20 bin'", "normallestir()", "18000, 3200000, 20000", "EG-1", AUTO)
tc("TC-U-78", ["FR-03", "NFR-08"], [], "Oda sayısı ifadesi normalleştirilir", UNIT, "EP", P,
   "-", "'üç artı bir', '3 + 1', 'üç bir'", "normallestir()", "3+1 (üçü için)", "EG-1", AUTO)
tc("TC-U-79", ["FR-07", "NFR-08"], [], "Sözlü saat normalleştirilir (08-20 bağlamı)", UNIT, "EP", P,
   "-", "'ikide', 'on dörtte', 'iki buçukta', 'sabah dokuzda'", "normallestir()", "14:00, 14:00, 14:30, 09:00", "EG-1", AUTO)

# ---------------------------------------------------------------- UNIT: NFR-06 grounding, NFR-09 kısalık, Y-10
tc("TC-U-80", ["NFR-06", "FR-06"], [], "Araç sonucunda olan sayı içeren cevap geçer", UNIT, "Error Guessing", P,
   "Araç sonucu: ilan 1024, kat 3, aidat 750.", "Cevap 'İlan 3. katta, aidatı 750 TL.'", "dogrula_cevap()", "Geçer", "EG-2", AUTO)
tc("TC-U-81", ["NFR-06", "FR-06"], ["AC-02.2"], "Araç sonucunda olmayan sayı içeren cevap engellenir", UNIT, "Error Guessing", N,
   "Araç sonucu: ilan 2051, imar boş.", "Cevap 'İmar durumu %30 emsal.'", "dogrula_cevap()",
   "Engellenir; şablon 'Bu bilgiyi ilanda bulamadım…' döner; olay günlüğe yazılır", "EG-2", AUTO)
tc("TC-U-82", ["NFR-09"], [], "Uzun cevap 3 cümle ve 40 kelimeye indirilir", UNIT, "BVA", N,
   "-", "5 cümle / 62 kelimelik cevap; 3 cümle / 40 kelimelik cevap", "kisalt()", "İlki ≤ 3 cümle ve ≤ 40 kelime; ikincisi değişmez", "BVA-14", AUTO)
tc("TC-U-83", ["FR-09", "NFR-03"], [], "Görüşme başına 3 farklı numaradan sonra iptal/taşıma kapanır (Y-10)", UNIT, "BVA", N,
   "Görüşme açık; numaraların hiçbirinde randevu yok.", "3 farklı numara, sonra 4. numara", "randevulari_bul() 4 kez",
   "İlk 3'te 'randevu bulunamadı'; 4.'de 'DENEME_SINIRI' ve devir önerisi", "BVA-15", AUTO)

# ---------------------------------------------------------------- UNIT: taşıma kararları (Y-07, Y-08, Y-09), devir 6a
tc("TC-U-84", ["FR-10", "BR-05"], [], "Pasif/satılmış ilanın randevusu taşınamaz, iptal edilebilir (Y-08)", UNIT, "Decision Table", N,
   "Şimdi G 09:00. 1024'e G+1 14:00 aktif randevu var; 1024 sonradan satıldı.", "Yeni saat G+2 11:00",
   "tasinabilir_mi() ve iptal_edilebilir_mi()", "Taşıma: hayır, BR-05; iptal: evet", "DT-2 K4", AUTO)
tc("TC-U-85", ["FR-10"], [], "Aynı saate taşıma reddedilir (Y-09)", UNIT, "Decision Table", N,
   "Şimdi G 09:00. Randevu G+1 14:00.", "Yeni saat G+1 14:00", "tasima_kontrol()", "Hayır; AYNI_SAAT", "DT-2 K6", AUTO)
tc("TC-U-86", ["FR-10", "BR-04"], [], "3 aktif randevulu numara randevusunu taşıyabilir (Y-07)", UNIT, "Decision Table", P,
   "Şimdi G 09:00. Numaranın 3 aktif randevusu var; yeni saat boş.", "Randevulardan biri G+2 11:00'e", "tasima_kontrol()",
   "Evet; BR-04 kontrol edilmez", "DT-2 K1", AUTO)
tc("TC-U-87", ["FR-11"], [], "Telefon vermeyen müşteri için devir yine kaydedilir (UC-04 6a)", UNIT, "Decision Table", P,
   PRE_SEED, "1024 konuşuldu; telefon alınmadı; müşteri vermek istemiyor", "devir_ozeti_olustur()",
   "Özet kaydedilir; 'iletişim bilgisi yok' notu var; hedef D-1", "DT-4 K3", AUTO)

# ---------------------------------------------------------------- PR #3 code review sonrası eklenenler (Cemil Can Öz'ün bulguları)
tc("TC-U-88", ["FR-11"], ["AC-06.1"], "Büyük harfle başlayan devir cümlesi yakalanır", UNIT, "EP", P,
   "-", "'İndirim yapar mısınız?', 'İnsanla görüşmek istiyorum', 'KREDİ…'", "devir_nedeni()",
   "pazarlık, insanla görüşme isteği, kredi", "EP-10", AUTO)
tc("TC-U-89", ["FR-11"], [], "Devir konusu olmayan cümleler devredilmez", UNIT, "Error Guessing", N,
   "-", "'fiyatini öğrenebilir miyim', 'bankaya yakın mı', 'fiyatı ne kadar'", "devir_nedeni()",
   "Üçü de devir yok; 'fiyatı düşer mi' pazarlık", "EG-6", AUTO)
tc("TC-U-90", ["FR-14"], ["AC-03.5"], "Sesli onayda 'sorun değil' evet, 'doğru değil mi' belirsiz sayılır", UNIT, "EP",
   N, "-", "'sorun değil olur', 'fark etmez', 'doğru değil mi', 'hayır, yanlış'", "evet_mi()",
   "Evet, evet, belirsiz (tekrar sorulur), hayır", "EP-11", AUTO)
tc("TC-U-91", ["NFR-08", "NFR-06"], [], "Eş sesli kelimeler sayıya dönüştürülmez", UNIT, "Error Guessing", N,
   "-", "'evin altı otopark mı', 'dairenin yüzü', 'yüzde on', 'altı yüz bin', 'saat altıda'", "normallestir()",
   "İlk ikisi aynen kalır; 'yüzde 10'; 600000; 18:00", "EG-1", AUTO)
tc("TC-U-92", ["FR-15", "FR-11"], ["AC-09.2"], "Devir önerisi yalnızca hemen sonraki turda geçerlidir", UNIT,
   "State Transition", N, "Görüşme açık; iki başarısız tur sonrası devir önerildi.",
   "Sonra '1024 numaralı ilan' ve 'evet'", "tur_isle()", "İlan onaylanır, görüşme Asistanda kalır; öneriden hemen "
   "sonra 'evet' denirse Devredildi", "ST-3 G4", AUTO)
tc("TC-U-93", ["FR-09", "FR-10"], ["AC-05.1"], "Randevu, okunan listedeki sırayla seçilir; ID ile karışmaz", UNIT,
   "BVA", N, "Telefonu doğrulanmış müşterinin randevu ID'leri [2, 5].", "sira=2, sira yok, sira=7",
   "randevu_iptal()", "ID 5 seçilir; diğer ikisinde hangi randevu olduğu sorulur", "BVA-17", AUTO)

# ---------------------------------------------------------------- INTEGRATION (API + SQLite + sahte servisler)
tc("TC-I-01", ["FR-08", "FR-12"], ["AC-03.1"], "Randevu yazılı sohbetle oluşur ve danışman panelinde görünür", INT, "EP", P,
   PRE_SEED + " Şimdi G-1 10:00. Sahte LLM senaryosu: ilan_getir → bos_saatleri_bul → randevu_olustur.",
   "İlan 1024, G 14:00, 'Deniz Kaya', 05550000001", "1) /api/gorusme başlat 2) metin turları gönder 3) D-1 olarak /api/panel/randevular",
   "Randevu Aktif, 2 dilim satırı var; özet ilan no, buluşma noktası, tarih, saat, danışman adını içerir; D-1 listesinde görünür", "DT-1 K1", AUTO)
tc("TC-I-02", ["BR-01", "FR-08"], ["AC-03.2"], "Aynı saate eş zamanlı 10 istekten yalnızca biri başarılı olur", INT, "Error Guessing", N,
   PRE_SEED + " Şimdi G-1 10:00.", "10 farklı telefon, ilan 1024, G 14:00", "10 iş parçacığı randevu_olustur'u aynı anda çağırır",
   "Tam 1 başarılı, 9 sonuç BR-01; veritabanında 1 randevu", "EG-3", AUTO)
tc("TC-I-03", ["FR-10", "BR-01"], [], "Taşımada yeni saat doluysa eski randevu değişmez", INT, "Decision Table", N,
   PRE_SEED + " Müşterinin G 14:00 randevusu; G+1 11:00 başkasına ait.", "Yeni saat G+1 11:00", "randevu_tasi()",
   "Sonuç BR-01; eski randevu Aktif ve dilimleri yerinde; yeni kayıt yok", "DT-2 K5", AUTO)
tc("TC-I-04", ["FR-10", "BR-01"], [], "Kendi saatiyle çakışan taşıma başarılıdır (Y-09)", INT, "Decision Table", P,
   PRE_SEED + " Şimdi G-1 10:00. Müşterinin G 14:00 randevusu.", "Yeni saat G 14:30", "randevu_tasi()",
   "Eski randevu Taşındı; yeni randevu G 14:30 Aktif; dilimler 14:30 ve 15:00", "DT-2 K7", AUTO)
tc("TC-I-05", ["FR-10", "NFR-07"], [], "Taşıma ortasında veritabanı hatası olursa işlem geri alınır", INT, "Error Guessing", N,
   PRE_SEED + " Yeni randevu eklenirken hata fırlatan test kancası.", "Yeni saat G+1 11:00", "randevu_tasi()",
   "Genel hata mesajı, 5xx değil; eski randevu Aktif ve dilimleri yerinde; yarım kayıt yok", "EG-4", AUTO)
tc("TC-I-06", ["FR-09"], ["AC-05.1"], "İptal edilen randevunun saati yeniden alınabilir", INT, "State Transition", P,
   PRE_SEED + " Şimdi G 09:00. Müşterinin G 12:00 randevusu.", "Telefon 05550000001", "1) iptal 2) aynı saate başka numarayla randevu",
   "Randevu İptal; ikinci randevu başarılı", "ST-1 G1", AUTO)
tc("TC-I-07", ["NFR-07"], [], "LLM hata verirse kibar mesaj döner, transkript korunur", INT, "Error Guessing", N,
   PRE_SEED + " Sahte LLM 'hata' modunda.", "Metin 'merhaba'", "Tur gönderilir", "HTTP 200; kibar hata mesajı; müşteri turu transkriptte kayıtlı", "EG-5", AUTO)
tc("TC-I-08", ["NFR-07"], [], "LLM 15 sn içinde cevap vermezse zaman aşımı mesajı döner", INT, "BVA", N,
   PRE_SEED + " Sahte LLM 16 sn gecikmeli; zaman aşımı 15 sn.", "Metin 'merhaba'", "Tur gönderilir",
   "En geç ~15 sn'de kibar mesaj; 5xx yok; transkript korunur", "EG-5", AUTO)
tc("TC-I-09", ["NFR-07", "FR-01"], [], "STT hatası ve TTS hatası", INT, "Error Guessing", N,
   PRE_SEED + " (a) Sahte STT hata modunda (b) sahte TTS hata modunda.", "Geçerli WAV", "Ses turu gönderilir",
   "(a) kibar mesaj, 5xx yok (b) cevap metni döner, ses alanı boş", "EG-5", AUTO)
tc("TC-I-10", ["FR-01"], [], "Ses uç noktası ile metin uç noktası aynı cevabı üretir (kanal ayrımı)", INT, "EP", P,
   PRE_SEED + " Sahte STT, WAV'ı '1024 numaralı ilan için aradım' metnine çevirir.", "Aynı WAV ve aynı metin",
   "1) ses turu 2) yeni görüşmede metin turu", "İki cevap metni aynı; transkriptte müşteri ve asistan turları sırayla", "EP-9", AUTO)
tc("TC-I-11", ["NFR-04"], [], "Geçersiz girdiler 4xx döner, hiçbiri 5xx vermez", INT, "EP", N,
   PRE_SEED, "Geçersiz telefon, ad, ilan no, 1001 karakter metin, boş/bozuk WAV, yanlış içerik türü, SQL ve HTML dizeleri",
   "Her girdi ilgili uç noktaya gönderilir", "Hepsi 4xx (422/400) ve açıklayıcı mesaj; 5xx yok; veritabanı değişmez", "EP-2, EP-3", AUTO)
tc("TC-I-12", ["NFR-03", "FR-12", "FR-16"], ["AC-07.2", "AC-10.3"], "Erişim matrisi: anonim 401, başka danışman 403, yönetici izinli", INT,
   "EP", N, PRE_SEED + " D-1, D-2 ve yönetici hesapları.", "Bütün panel uç noktaları",
   "Her uç nokta için anonim, D-1, D-2, yönetici istekleri", "Matrisle birebir: anonim 401; başkasının kaydı 403; danışman yönetici işlemi 403", "EP-5", AUTO)
tc("TC-I-13", ["FR-13", "FR-07"], ["AC-08.1"], "Danışmanın eklediği aralık bir sonraki öneride kullanılır", INT, "EP", P,
   PRE_SEED + " D-2'nin G (Çarşamba) aralığı yok.", "G 13:00-16:00", "1) D-2 aralık ekler 2) 1025 için G önerisi istenir",
   "Önce öneri yok; sonra 13:00, 13:30, 14:00", "Y-01", AUTO)
tc("TC-I-14", ["FR-16", "FR-13"], ["AC-10.2"], "Yönetici danışman adına aralık ekler; kayıtta ekleyen tutulur", INT, "EP", P,
   PRE_SEED + " D-1'in G (Perşembe) aralığı yok.", "G 10:00-12:00", "Yönetici D-1 adına ekler; D-1 listeler; öneri istenir",
   "Aralık D-1 listesinde; ekleyen = yönetici; öneriler 10:00, 10:30, 11:00", "Y-01", AUTO)
tc("TC-I-15", ["FR-11", "FR-12"], ["AC-06.1"], "Devir özeti kaydedilir ve doğru danışmanın panelinde görünür", INT, "Decision Table", P,
   PRE_SEED + " Sahte LLM 1024'ü konuştuktan sonra 'indirim' için devret aracını çağırır.", "Metin 'fiyatta indirim olur mu?'",
   "Turlar gönderilir; D-1 ve D-2 devir listelerini açar", "Görüşme Devredildi; özet: ilan 1024, neden pazarlık, transkript; D-1'de var, D-2'de yok", "DT-4 K1", AUTO)
tc("TC-I-16", ["NFR-06"], [], "LLM'in uydurduğu değer müşteriye ulaşmaz", INT, "Error Guessing", N,
   PRE_SEED + " Sahte LLM, ilan_getir(2051) sonrası 'imar %30 emsal' der.", "Metin 'imar durumu nedir?'", "Tur gönderilir",
   "Cevap şablon 'Bu bilgi ilanda yok…'; olay günlüğünde GROUNDING_RED kaydı", "EG-2", AUTO)
tc("TC-I-17", ["FR-08"], [], "KVKK bilgilendirme zamanı müşteri kaydına yazılır (SRS 2.4)", INT, "EP", P,
   PRE_SEED, "TC-I-01 akışı", "Randevu oluşturulur", "Müşteri kaydında kvkk_bilgilendirme_zamani dolu ve randevudan önce", "EP-9", AUTO)
tc("TC-I-18", ["BR-05", "FR-05"], [], "İlan satıldı yapılınca aramadan çıkar, eski randevu iptal olmaz", INT, "State Transition", P,
   PRE_SEED + " 1024'e G 14:00 aktif randevu var.", "1024 durumu satıldı", "Durum değiştirilir; arama yapılır; randevu okunur",
   "Aramada 1024 yok; randevu hâlâ Aktif; yeni randevu isteği BR-05", "EP-1", AUTO)

tc("TC-I-19", ["FR-09", "NFR-03"], ["AC-05.4"], "Başka telefon numarasıyla randevu iptal edilemez, bilgi verilmez", INT, "EP", N,
   PRE_SEED + " Randevu 0532 111 11 11 numarasına kayıtlı.", "Söylenen numara 05550000009", "randevulari_bul ve iptal turları",
   "'Randevu bulunamadı'; randevu Aktif kalır; cevapta tarih, saat, ilan bilgisi yok", "DT-2 K2", AUTO)
tc("TC-I-20", ["FR-09", "FR-10", "FR-14", "BR-03"], ["AC-05.2", "AC-05.3"], "Sohbetle iptal ve taşıma akışı (UC-03)", INT,
   "Use Case", P, PRE_SEED + " Numaranın 1 sa 30 dk ve 1 gün sonrasına iki randevusu var.",
   "05550000001; birinci randevu iptal, ikinci randevu G+2 10:00'a taşıma", "Telefon onayı, liste, iptal (BR-03 reddi), "
   "taşıma ve saat uygunken iptal turları", "Telefon rakam rakam okunur; 2 randevu listelenir; BR-03 reddi ve randevu Aktif; "
   "taşıma sonrası eski Taşındı, yeni saat söylenir; uygun saatte iptal edilir", "UC-03", AUTO)
tc("TC-I-21", ["FR-12", "FR-13", "FR-16", "BR-06", "NFR-03"], ["AC-08.3", "AC-08.4"], "Panel sayfaları (HTML) uçtan uca",
   INT, "Use Case", N, PRE_SEED + " D-1'in G 14:00 randevusu ve bir devri var.",
   "Yanlış ve doğru parola; 16:00-13:00 aralığı; randevulu aralığı silme", "Giriş, randevu listesi, müsaitlik, devir "
   "kapatma, yönetici sayfası, çıkış", "Giriş yapılmadan yönlendirme; yanlış parolada 401; hatalı aralıkta mesaj; "
   "randevulu aralık silinmez ve saat gösterilir; devir Kapandı; danışmana yönetici sayfası 403; çıkış sonrası API 401",
   "UC-05", AUTO)

# ---------------------------------------------------------------- PR #2 code review sonrası eklenenler (Cemil Can Öz)
tc("TC-I-02b", ["BR-01", "FR-08"], [], "Aynı yeni müşterinin iki farklı boş saate eş zamanlı isteği yanlışlıkla BR-01 almaz",
   INT, "Error Guessing", P, PRE_SEED + " Telefon 05550001234 kayıtlı değil.", "G 10:00 ve G 14:00, aynı anda",
   "İki iş parçacığı aynı anda randevu_olustur çağırır (5 tur)", "İki randevu da oluşur; tek müşteri kaydı",
   "EG-3", AUTO)
tc("TC-I-02c", ["FR-08"], [], "Müşteri kaydı yarışı tekrar denenerek çözülür", INT, "Error Guessing", P,
   PRE_SEED + " Müşteri kayıtlı; ilk sorgu 'yok' döndürecek şekilde yarış taklit edilir.", "G 14:00",
   "randevu_olustur çağrılır", "Randevu Aktif; tek müşteri kaydı", "EG-3", AUTO)
tc("TC-I-12b", ["NFR-03"], [], "Panel oturumu 8 saat sonra geçersiz olur", INT, "BVA", N,
   PRE_SEED + " D-1 girişli.", "Girişten 8 sa 00 dk ve 8 sa 01 dk sonra", "Randevu listesi istenir",
   "8 sa: 200; 8 sa 01 dk: 401 ve oturum silinir", "BVA-16", AUTO)
tc("TC-I-21b", ["NFR-03", "FR-13", "FR-12"], [], "Panel formlarında yetki hatası HTML hata sayfasıyla gösterilir", INT,
   "EP", N, PRE_SEED + " D-1 girişli; D-2'nin aralığı ve devri var.", "D-2 adına aralık ekleme, silme, devir kapatma",
   "Üç form POST edilir", "Üçü de 403 ve HTML 'yetkiniz yok'; veri değişmez", "EP-5", AUTO)

# ---------------------------------------------------------------- v1.1: hata düzeltmelerini yakalayan testler (BUG-01…BUG-04)
tc("TC-U-94", ["NFR-08", "FR-06"], [], "'Bina' ve 'onu' sayıya dönüştürülmez (BUG-03)", UNIT, "Error Guessing", N,
   "-", "'Bina kaç yaşında?', 'onu görmek istiyorum', 'on bine kadar', 'ikiye kadar'", "normallestir()",
   "İlk ikisi aynen kalır; '10000 kadar'; '2 kadar'", "EG-1", AUTO)
tc("TC-U-95", ["NFR-06", "NFR-08", "FR-06"], [], "Ayırıcılı, ondalıklı ve saat biçimli rakamlar bölünmez (BUG-01)", UNIT,
   "Error Guessing", P, "Araç sonucu: fiyat 3200000; imar 'Konut, emsal 0,30'.",
   "'3.200.000 TL', 'emsal 0,30', '18.000 TL', '14:30', '1,5 milyon'", "normallestir() ve dogrula_cevap()",
   "İlk dördü aynen kalır; 1500000; doğru fiyat ve emsal içeren cevap geçer", "EG-2", AUTO)
tc("TC-U-96", ["FR-06", "NFR-06"], ["AC-02.2"], "Model araç çağırmadan alan adı döndürürse 'ilanda yok' denir (BUG-02)",
   UNIT, "Error Guessing", N, PRE_SEED + " 1024 onaylı.", "Sahte LLM'in araçsız cevabı: 'asansör', 'balkon', 'tadilat'",
   "tur_isle()", "Cevap 'Bu bilgi ilanda yok; danışmanınıza sormanızı öneririm.'", "EG-7", AUTO)
tc("TC-U-97", ["FR-03", "FR-06"], ["AC-01.1"], "Aday ilan numarasıyla sorulan soru aynı turda cevaplanır (BUG-04)", UNIT,
   "Error Guessing", P, PRE_SEED + " Okunan adaylar 1025, 1026.", "'1025 numaralı ilanın fiyatı ne kadar?', '1026 olsun'",
   "tur_isle()", "1025 onaylanır ve '1025 numaralı ilan fiyatı 3.200.000 TL.'; ikincisinde yalnızca seçim, LLM çağrılmaz",
   "EG-8", AUTO)
tc("TC-I-22", ["NFR-07", "FR-01"], [], "STT hatasında özür mesajı seslendirilir ve transkripte yazılır (BUG-05)", INT,
   "Error Guessing", N, PRE_SEED + " Sahte STT hata verir.", "Geçerli 1 sn WAV", "POST /api/gorusme/{id}/ses",
   "200; 'teknik bir sorun'; ses alanı dolu; transkriptin son turu asistanın özrü", "EG-5", AUTO)

# ---------------------------------------------------------------- v1.1: CR-01 uç uca aralıkların birleştirilmesi (Y-02)
tc("TC-U-98", ["BR-02", "FR-08", "FR-13"], ["AC-03.7"], "Uç uca aralıkların sınırını geçen randevu kabul edilir (CR-01)",
   UNIT, "BVA", P, "Şimdi G-2 09:00. Aralıklar G 10:00-12:00 ve 12:00-14:00.",
   "11:30, 13:00, 13:30; boşluklu (12:30-14:00) ve başka güne ait ikinci aralıkla 11:30",
   "randevu_kurallarini_kontrol_et()", "Kabul, kabul, BR-02; boşluklu ve başka gün BR-02", "BVA-1", AUTO)
tc("TC-U-99", ["FR-07", "BR-02"], [], "Boş saatler uç uca aralıkların birleşik hâlinden hesaplanır (CR-01)", UNIT, "BVA",
   P, "Şimdi G-1 09:00. Aralıklar G 10:00-12:00 ve 12:00-14:00; randevu yok.", "-", "bos_baslangiclar()",
   "10:00…13:00, 30 dk arayla 7 saat (11:30 dahil)", "Y-01", AUTO)
tc("TC-U-100", ["BR-06", "FR-13"], [], "Sınırdan taşan randevunun uzandığı ikinci aralık silinemez (CR-01)", UNIT,
   "Decision Table", N, "Aralık G 12:00-14:00; G 11:30'da aktif randevu.", "Aralığı sil; randevu 11:00 iken sil",
   "aralik_silme_ihlali()", "BR-06; 11:00 randevusunda silinir", "DT-5", AUTO)
tc("TC-I-23", ["BR-02", "BR-06", "FR-08", "FR-13"], ["AC-03.7"],
   "Uç uca aralıklarda 11:30 randevusu kaydedilir, ikinci aralık silinemez (CR-01)", INT, "Decision Table", P,
   PRE_SEED + " D-1'in G 10:00-12:00 ve 12:00-14:00 aralıkları var; D-1 girişli.", "1024 için G 11:30",
   "randevu_service.olustur(), sonra DELETE /api/panel/araliklar/{ikinci}", "Randevu ve 2 dilim kaydedilir; silme 409",
   "DT-5", AUTO)

# ---------------------------------------------------------------- v1.1: sesli sistem testlerinde bulunan hatalar (BUG-06…09)
tc("TC-U-101", ["FR-03", "FR-05"], ["AC-01.2"], "Semt hâl ekiyle verilse de eşleşir (BUG-07)", UNIT, "EP", P,
   "Ilanlar: 1025, 1026 Çünür 3+1; 2051 Gazi Kemal; 1024 Merkez.",
   "Çünür, Çünürdeki, Çünür'deki, Çünürde, çünürden, Gazi Kemal'de; Merkezefendi, Çünürlüler", "ilan_ara()",
   "İlk beşi 1025, 1026; Gazi Kemal'de 2051; son ikisi boş", "EP-8", AUTO)
tc("TC-U-102", ["FR-10", "FR-14"], ["AC-05.3"], "Doğrulanmış telefonla taşıma isteği teyit döngüsüne girmez (BUG-08)", UNIT,
   "State Transition", P, PRE_SEED + " 05550000001'in G 14:00'te 1024 randevusu var; numara teyit edildi.",
   "Model önce randevularimi_bul (aynı numara), sonra randevu_tasi (sıra 1, G 11:00)", "tur_isle()",
   "Telefon yeniden sorulmaz; 'taşıyorum, onaylıyor musunuz?'", "ST-4", AUTO)
tc("TC-U-103", ["FR-07", "FR-08"], ["AC-03.1"], "Sistem mesajında önümüzdeki 7 günün adı ve tarihi var (BUG-09)", UNIT,
   "Error Guessing", P, "Şimdi G-2 09:00 (Cumartesi).", "-", "_sistem_mesaji()",
   "Cumartesi=G-2 (bugün), Pazar=G-1 (yarın), Pazartesi=G, …, Cuma=G+4", "EG-9", AUTO)
tc("TC-U-104", ["NFR-06", "FR-07", "FR-14"], [], "Müşterinin saati (14'te → 14:00) ve telefon kuralı engellenmez (BUG-06)",
   UNIT, "Error Guessing", P, PRE_SEED,
   "'Pazartesi saat 14'te olur mu?' + model '…14:00…'; telefon + model '05 ile başlayan 11 haneli…'", "tur_isle()",
   "İki cevap da müşteriye aynen ulaşır", "EG-2", AUTO)
tc("TC-U-105", ["NFR-06", "FR-07"], [], "Önceki turda okunan saatler tekrar edilebilir, uydurma saat engellenir (BUG-06)",
   UNIT, "Error Guessing", N, PRE_SEED + " D-1'in G 09:00-18:00 aralığı var; 1024 onaylı.",
   "Önce bos_saatleri_bul; sonra model '09:00 veya 09:30…' ve '16:45 de uygun.'", "tur_isle()",
   "İlki geçer; ikincisi 'Bu bilgiyi ilanda bulamadım…'", "EG-2", AUTO)
tc("TC-U-106", ["FR-06", "NFR-06"], [], "Modelin kısa normal cevabı alan adı sayılmaz (PR #9 incelemesi, BUG-02 gerilemesi)",
   UNIT, "Error Guessing", N, PRE_SEED,
   "Müşteri/model: 'teşekkürler'/'tamam', 'sağ olun'/'rica ederim', 'merhaba'/'merhaba', "
   "'1024 numaralı ilanı düşüneceğim'/'anladım'", "tur_isle()", "Model cevabı müşteriye aynen ulaşır", "EG-7", AUTO)

# ---------------------------------------------------------------- SYSTEM: fonksiyonel uçtan uca
SYS_PRE = "Uygulama v1.0 çalışıyor; `seed --uat` verisi yüklü; gerçek STT/LLM/TTS; Chrome; mikrofon izni verildi."
tc("TC-S-01", ["FR-01", "FR-02", "FR-03"], ["AC-01.1", "AC-01.3"], "Karşılama ve ilan numarasıyla tanıma (sesli)", SYS, "EP", P,
   SYS_PRE, "'1024 numaralı ilan için aradım'", "1) Ara 2) karşılamayı dinle 3) cümleyi söyle",
   "Karşılamada ofis adı, yapay zekâ asistanı, yazıya dökülme; ilan türü, semt, fiyat tek cümlede; onay sorusu; transkript ekranda", "UAT", MAN)
tc("TC-S-02", ["FR-03"], ["AC-01.2"], "Tarifle ilan seçimi (sesli)", SYS, "EP", P,
   SYS_PRE, "'Çünür'deki 3+1 daire'", "Cümleyi söyle; ilan seçmeden saat iste",
   "1025 ve 1026 numara ve fiyatla okunur; seçim yapılmadan randevu adımına geçilmez", "UAT", MAN)
tc("TC-S-03", ["FR-07", "FR-08", "FR-14"], ["AC-03.1", "AC-03.5"], "Uçtan uca randevu ve sesli onay (sesli)", SYS, "Use Case", P,
   SYS_PRE, "1024, yarın 14:00, 'Deniz Kaya', 0555 000 00 01; ilk tekrarda 'hayır'", "UC-01 normal akışı + 10a alternatif akışı",
   "İlk 'hayır'da kayıt yok ve numara yeniden istenir; onaydan sonra özet; D-1 panelinde randevu", "UC-01", MAN)
tc("TC-S-04", ["FR-04", "FR-05", "BR-05"], ["AC-04.1", "AC-04.2", "AC-04.4"], "Satılmış/olmayan ilan ve şartlarla arama (sesli)", SYS, "EP", N,
   SYS_PRE, "'1030 için randevu', '9999 numaralı ilan', 'Merkez'de 3+1 kiralık en fazla 20 bin'", "Üç cümle sırayla",
   "1030 müsait değil, randevu yok, benzer ilan teklifi; 9999 bulunamadı; arama ≤ 3 uygun aktif ilan, 1030 yok", "UC-02", MAN)
tc("TC-S-05", ["FR-09", "FR-10", "BR-03"], ["AC-05.1", "AC-05.2", "AC-05.3"], "İptal, süre dolmuş iptal ve taşıma (sesli)", SYS, "Use Case", P,
   SYS_PRE + " Seed: 3 saat sonrasına ve 1 saat sonrasına randevu.", "Seed telefonları", "UC-03 iptal, E2 ve 4a akışları",
   "3 saat sonraki iptal edilir; 1 saat sonraki reddedilir ve 2 saat kuralı söylenir; taşıma sonrası yeni saat onaylanır", "UC-03", MAN)
tc("TC-S-06", ["FR-11", "FR-12"], ["AC-06.1", "AC-06.2"], "Devir ve danışman panelinde kapatma", SYS, "Use Case", P,
   SYS_PRE, "1024 konuşulur, 'fiyatta indirim olur mu?', sonra 'peki ne kadar indirim?'", "UC-04; D-1 panele girer ve devri kapatır",
   "Pazarlık yapılmaz; devir D-1 panelinde nedeniyle; ikinci soruda 'danışman size dönecek'; kapatınca Kapandı", "UC-04", MAN)
tc("TC-S-07", ["FR-12", "NFR-03"], ["AC-07.1", "AC-07.2"], "Danışman yalnızca kendi randevularını görür", SYS, "EP", N,
   "Uygulama çalışıyor; D-1'in 2, D-2'nin 1 aktif randevusu.", "D-1 hesabı; D-2 randevusunun adresi", "Playwright: giriş, liste, doğrudan adres",
   "Yalnızca 2 randevu tarih sırasıyla; D-2 adresi 403", "UC-05", AUTO)
tc("TC-S-08", ["FR-13", "BR-06", "NFR-04"], ["AC-08.1", "AC-08.3", "AC-08.4"], "Müsaitlik ekleme, hatalı aralık ve randevulu aralık silme", SYS, "EP", N,
   "Uygulama çalışıyor; D-2 girişli.", "13:00-16:00 ekle; 16:00-13:00 ekle; randevulu aralığı sil", "Playwright: Müsaitliğim sayfası",
   "Ekleme görünür; hatalı aralık mesajla reddedilir; randevulu aralık silinmez ve randevu saati gösterilir", "UC-05", AUTO)
tc("TC-S-09", ["FR-16", "NFR-03"], ["AC-10.1", "AC-10.2", "AC-10.3"], "Yönetici bütün randevuları görür ve danışman adına ekler", SYS, "EP", P,
   "Uygulama çalışıyor; D-1'in 2, D-2'nin 1 randevusu.", "Yönetici ve D-1 hesapları", "Playwright: yönetici sayfaları; D-1 ile yönetici sayfası",
   "Yönetici 3 randevuyu danışman adıyla görür; D-1 adına aralık ekler; D-1 için yönetici sayfası 403", "UC-05", AUTO)
tc("TC-S-10", ["FR-15"], ["AC-09.3"], "Mikrofon izni reddedilirse görüşme başlamaz", SYS, "EP", N,
   "Uygulama çalışıyor; tarayıcı mikrofon izni reddedilmiş.", "-", "Playwright (izin yok): Ara'ya bas",
   "Görüşme başlamaz; izni açma talimatı görünür", "UC-01 E5", AUTO)
tc("TC-S-11", ["FR-15"], ["AC-09.1", "AC-09.2"], "Anlaşılmayan konuşmada tekrar isteme ve devir önerisi (sesli)", SYS, "State Transition", N,
   SYS_PRE, "Öksürük / anlamsız ses iki kez", "İki tur", "İlk turda tekrar isteği, ikincide devir önerisi; arama/randevu yok", "ST-3", MAN)
tc("TC-S-12", ["FR-06", "FR-08"], ["AC-02.1", "AC-02.2", "AC-03.6"], "İlan soruları ve arsa randevusunda buluşma noktası (sesli)", SYS, "EP", P,
   SYS_PRE, "1024: 'kaçıncı kat, aidatı ne kadar?'; 2051: 'imar durumu?' ve randevu", "Sorular ve randevu akışı",
   "3. kat ve 750 TL, başka özellik sayılmaz; imar 'ilanda yok' + danışmana yönlendirme; arsa randevusunda konum tarifi", "UC-02", MAN)

# ---------------------------------------------------------------- SYSTEM: fonksiyonel olmayan
tc("TC-N-01", ["NFR-01"], [], "İlan sorgularında p95 ≤ 2 sn", NFR, "Performans", P,
   "50 ilan, 200 randevu; sahte LLM/STT/TTS; tek makine; k6 v2.4.", "20 VU, 60 sn; numarayla getirme ve şartlı arama",
   "k6 run perf/ilan_sorgu.js", "http_req_duration p(95) < 2000 ms eşiği geçer; hata oranı < %1", "-", AUTO)
tc("TC-N-02", ["NFR-02"], [], "Sesli cevap başlama süresi medyan ≤ 6 sn", NFR, "Performans", P,
   "Gerçek Groq STT/LLM ve Piper; ölçüm tarihi ve modeller kaydedilir.", "20 farklı konuşma turu", "Sırayla 20 sesli tur; python -m degerlendirme.gecikme sunucu.log",
   "Medyan (susma sonu → ses başlangıcı) ≤ 6 sn; bileşen süreleri raporda", "-", MAN)
tc("TC-N-03", ["NFR-03"], [], "Oturum ve parola güvenliği", NFR, "Güvenlik", N,
   "Uygulama çalışıyor.", "Giriş, çerez, veritabanı", "Çerez bayrakları ve parola sütunu incelenir; çıkıştan sonra eski çerezle istek",
   "Çerez HttpOnly ve SameSite; parola Argon2id özeti; çıkış sonrası 401", "-", AUTO)
tc("TC-N-04", ["NFR-04"], [], "Transkript ve panelde HTML enjeksiyonu çalışmaz", NFR, "Güvenlik", N,
   "Uygulama çalışıyor (yerel ortam).", "Müşteri adı/metni '<script>alert(1)</script>' ve '<img src=x onerror=…>'", "Metin turu gönderilir; panel açılır",
   "Ad doğrulamada reddedilir; metin transkriptte kaçışlı (escape) görünür; betik çalışmaz", "EP-3", AUTO)
tc("TC-N-05", ["NFR-05"], [], "Kullanılabilirlik: 4 görev, en az 3 katılımcı", NFR, "Kullanıcı görevi", P,
   "Ekip dışı ≥ 3 katılımcı; görev formu; yardım verilmez.", "Görevler: randevu al, ilan sorusu sor, randevu iptal et, müsait aralık ekle",
   "Her katılımcı görevleri yapar; süre, tekrar, hata, yorum kaydedilir", "Müşteri görevlerinde ≥ %80 başarı ve ≤ 5 dk; aralık eklemede ≥ %80 ve < 1 dk", "-", MAN)
tc("TC-N-06", ["NFR-06"], [], "30 senaryoda uydurma bilgi yok", NFR, "Ölçüm", P,
   "Test_Data/nfr06_senaryolar.json; gerçek LLM; yazılı girdi.", "30 senaryo", "python -m degerlendirme.uydurma",
   "Uydurma bilgi sayısı 0; her cevap veritabanı değeriyle eşleşir", "-", AUTO)
tc("TC-N-07", ["NFR-07"], [], "Çalışan sistemde dış servis kesintisi", NFR, "Error Guessing", N,
   "Uygulama çalışıyor; geçersiz LLM anahtarı / ağ kesik.", "Sesli tur", "Tur başlatılır",
   "Kibar hata mesajı; transkript kaybolmaz; sayfa çalışmaya devam eder; sunucu günlüğünde ayrıntı", "EG-5", MAN)
tc("TC-N-08", ["NFR-08"], [], "Önemli bilgilerin ≥ %90 doğru tanınması", NFR, "Ölçüm", P,
   "Test_Data/nfr08: 30 cümle × 2 konuşmacı; gerçek Groq Whisper.", "60 kayıt ve beklenen JSON", "python -m degerlendirme.tanima",
   "Önemli bilgi doğruluğu ≥ %90; WER raporlanır", "-", AUTO)
tc("TC-N-09", ["NFR-09"], [], "Cevapların ≥ %90'ı ≤ 40 kelime ve ≤ 3 cümle", NFR, "Ölçüm", P,
   "TC-N-06 çıktıları.", "30 senaryonun cevapları", "python -m degerlendirme.uydurma (aynı çalıştırmanın kısalık sonucu)", "Oran ≥ %90; bir seferde en fazla 3 ilan", "-", AUTO)

COLUMNS = ["Test ID", "Gereksinim ID", "Kabul kriteri", "Amaç", "Seviye", "Teknik", "Tür", "Ön koşul",
           "Test verisi", "Adımlar", "Beklenen sonuç", "Tasarım ref.", "Yürütme"]


def cases():
    """Katalog satırlarını sözlük olarak döndürür."""
    out = []
    for row in T:
        d = dict(zip(["id", "reqs", "acs", "purpose", "level", "technique", "kind", "pre", "data", "steps",
                      "expected", "design", "mode"], row))
        out.append(d)
    return out


if __name__ == "__main__":
    from collections import Counter
    cs = cases()
    ids = [c["id"] for c in cs]
    assert len(ids) == len(set(ids)), "yinelenen ID"
    print(len(cs), Counter(c["level"] for c in cs))
    covered = {r for c in cs for r in c["reqs"]}
    print("kapsanmayan:", [r for r in list(REQUIREMENTS) + list(BUSINESS_RULES) if r not in covered])
    print("teknik:", Counter(c["technique"] for c in cs))
    print("tür:", Counter(c["kind"] for c in cs))
