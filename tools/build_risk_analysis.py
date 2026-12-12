#!/usr/bin/env python3
"""02_Test_Planning/Risk_Analysis.xlsx dosyasını üretir.

Kullanım:
    .venv/bin/python tools/build_risk_analysis.py

Risk skoru ve seviyesi Excel formülüyle hesaplanır (olasılık × etki).
Seviye: 12 ve üzeri Yüksek, 6-11 Orta, 5 ve altı Düşük.
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "02_Test_Planning" / "Risk_Analysis.xlsx"

S1, S2 = "Cahit DOĞAN", "Cemil Can Öz"

# (ID, risk, kategori, ilgili gereksinim, olasılık, etki, önlem, sorumlu, ilgili karar)
RISKS = [
    ("R-01", "Sessizlik algılama turu erken bitirir veya hiç bitirmez; asistanın sesi müşteri konuşması sanılır.",
     "Ürün / teknik", "FR-01, FR-15", 3, 4,
     "Tarayıcıda Silero VAD (@ricky0123/vad-web); asistan konuşurken VAD duraklatılır; 60 sn üst sınır istemci ve sunucuda; "
     "VAD yüklenemezse enerji eşiği yedeği. Sistem testinde gerçek mikrofonla 3 tarayıcıda denenir.", S1, "TD 4.1"),
    ("R-02", "Konuşma tanıma doğruluğu önemli bilgilerde %90'ın altında kalır.",
     "Ürün / teknik", "NFR-08, FR-14", 4, 4,
     "Groq Whisper Large v3 Turbo; prompt ile alan sözlüğü; Türkçe sayı normalleştirici; FR-14 sesli onay ikinci katman; "
     "60 kayıtla otomatik ölçüm ve WER. Tutmazsa Fail olarak raporlanır.", S1, "TD 4.2, Y-13"),
    ("R-03", "LLM veritabanında olmayan fiyat, adres, m² veya saat söyler (uydurma bilgi).",
     "Ürün / teknik", "NFR-06, FR-06, FR-08", 3, 5,
     "Kritik cümleler şablonla üretilir; LLM bilgiyi yalnızca araç sonucundan alır; cevaptaki sayılar araç sonuçlarıyla "
     "karşılaştırılır (grounding check), uyuşmazsa şablon cevap. 30 senaryoluk değerlendirme seti.", S1, "TD 4.3"),
    ("R-04", "Aynı anda gelen iki istekle aynı danışmana çakışan iki randevu oluşur.",
     "Ürün / teknik", "BR-01, FR-08, FR-10", 3, 5,
     "Yarım saatlik dilim tablosu ve (danışman, dilim) UNIQUE kısıtı; randevu ve dilimler tek işlemde; "
     "10 paralel istekle entegrasyon testi.", S2, "TD 4.4"),
    ("R-05", "Danışmanın müsait aralığı dışına veya sınırına taşan randevu verilir.",
     "Ürün / teknik", "BR-02 a, FR-07, FR-13", 3, 5,
     "Kural sunucuda domain modülünde; araç kayıt anında yeniden kontrol eder; sınır değer ve karar tablosu testleri "
     "(10:00-12:00 aralığında 11:00 kabul, 11:30 ret).", S2, "Y-01, Y-02, Y-03"),
    ("R-06", "Zamana bağlı kurallar yanlış sınırla uygulanır (2 saat, 14 gün, 60 dakika).",
     "Ürün / teknik", "BR-02 c/d, BR-03, SRS 5.1", 3, 4,
     "Enjekte edilebilir Clock; testlerde sabit saatle saniye hassasiyetinde sınır değerler; Europe/Istanbul.", S2, "Y-04, TD 4.5"),
    ("R-07", "LLM yanlış aracı çağırır veya hatalı parametre üretir (ör. yanlış semt, yanlış ilan no).",
     "Ürün / teknik", "FR-03, FR-05, FR-11", 4, 3,
     "Araç parametreleri sunucuda şema ve iş kurallarıyla doğrulanır; geçersizse netleştirici soru (FR-05); "
     "ilan ve randevu müşteri onayı olmadan işlenmez (FR-03, FR-14).", S1, "TD 3"),
    ("R-08", "Ücretsiz LLM/STT kotası test veya UAT sırasında tükenir.",
     "Proje / maliyet", "NFR-02, NFR-06, NFR-09, UAT", 3, 3,
     "İstem ve araç tanımları 1.500 token altında; değerlendirme iki güne bölünür; sağlayıcı ortam değişkeniyle değişir "
     "(OpenRouter yedeği); gerekirse Groq ücretli kademe (tüm proje 2 $ altı).", S1, "TD 4.3"),
    ("R-09", "Dış servis hata verir veya 15 sn içinde cevap vermez; istek 5xx ile biter veya transkript kaybolur.",
     "Ürün / teknik", "NFR-07", 3, 3,
     "Her dış çağrıda 15 sn zaman aşımı; kibar hata mesajı; transkript her turda önce kaydedilir; "
     "sahte servislerin hata ve zaman aşımı modlarıyla testler.", S1, "TD 3"),
    ("R-10", "Sesli cevabın başlama süresi medyan 6 saniyeyi aşar.",
     "Ürün / performans", "NFR-02 (Should)", 3, 2,
     "Hızlı çıkarım (Groq), yerel Piper TTS; STT, LLM ve TTS süreleri ayrı günlüğe yazılır; darboğaz ölçümle bulunur.", S1, "TD 4.6"),
    ("R-11", "Danışman başka danışmanın randevusunu, devrini veya aralığını görür ya da değiştirir.",
     "Ürün / güvenlik", "NFR-03, FR-12, FR-16", 2, 5,
     "Kimlik ve sahiplik kontrolü tek bir ortak bağımlılıkta; her korumalı uç nokta için 401/403 matrisi testi.", S2, "TD 4.7"),
    ("R-12", "Telefon numarasını bilen üçüncü kişi randevuyu iptal eder veya bilgisini öğrenir.",
     "Ürün / güvenlik", "FR-09, FR-10", 2, 3,
     "Kabul edilen risk (SRS tasarımı). Azaltma: bilgi sesli onaydan sonra ve en az düzeyde okunur; "
     "görüşme başına 3 farklı numara denemesi sınırı.", S2, "Y-10"),
    ("R-13", "Taşıma yarım kalır: yeni randevu oluşur ama eski değişmez veya tersi.",
     "Ürün / teknik", "FR-10, NFR-07", 2, 4,
     "Dilim silme, yeni randevu ve durum güncellemesi tek veritabanı işleminde; işlem ortasında hata fırlatan test.", S2, "Y-09, TD 4.4"),
    ("R-14", "Kullanılabilirlik testi için yeterli katılımcı bulunamaz.",
     "Proje", "NFR-05", 3, 3,
     "Aynı katılımcı iki rolü de üstlenir (en az 3 kişi); uzaktan ekran paylaşımı; görev formu önceden hazırlanır.", S2, "TD 4.7"),
    ("R-15", "API anahtarı, parola veya gerçek kişisel veri depoya girer.",
     "Proje / güvenlik", "SRS 2.4", 2, 4,
     "Anahtarlar .env'de, .env .gitignore'da; depoda yalnızca .env.example; örnek veride uydurma ad ve telefon; "
     "commit öncesi kontrol ve CI'da gitleaks taraması.", S2, "TD 4.8"),
    ("R-16", "Mikrofon veya VAD bazı tarayıcılarda çalışmaz.",
     "Ürün / uyumluluk", "FR-01, FR-15, SRS 2.3", 3, 3,
     "Chrome, Edge, Firefox ve Safari'de sistem testi; izin reddinde FR-15 mesajı; enerji eşiği yedeği.", S1, "TD 4.1"),
    ("R-17", "Must önceliğindeki gereksinimlerin tamamı v1.0'a yetişmez.",
     "Proje / kapsam", "Tüm Must FR/NFR", 3, 4,
     "Geliştirme ve test sırası risk skoruna göre; Should gereksinimler (NFR-02, NFR-09) en sona; "
     "yetişmeyen kısım raporda açıkça Not Run / eksik olarak yazılır.", S1, "STP"),
    ("R-18", "UAT'de değerlendirici grup, SRS'in açık bıraktığı noktada bizden farklı davranış bekler.",
     "Proje / gereksinim", "Y-01…Y-18", 3, 3,
     "Yorumlar kod yazılmadan önce Technical_Decisions belgesinde kayıt altında; farklılık Change Request ile ele alınır.", S1, "TD 1"),
    ("R-19", "Türkçe sayı normalleştirme telefon, fiyat veya saati yanlış çevirir.",
     "Ürün / teknik", "FR-03, FR-05, FR-14, NFR-04, NFR-08", 4, 4,
     "Normalleştirici ayrı modül; eşdeğerlik sınıfı ve sınır değerli birim testleri; FR-14 rakam rakam sesli onay.", S1, "TD 4.2"),
]

# (gereksinim, kısa ad, olasılık, etki, ilgili risk, test seviyeleri, teknikler)
REQS = [
    ("FR-01", "Sesli görüşme, tur ve transkript", 4, 4, "R-01, R-16", "Birim, Sistem", "Durum geçişi, Error guessing"),
    ("FR-02", "Karşılama cümlesi", 1, 2, "-", "Sistem", "EP"),
    ("FR-03", "İlanı numara veya tarifle tanıma", 3, 4, "R-07, R-19", "Birim, Entegrasyon", "EP, Karar tablosu"),
    ("FR-04", "Olmayan veya aktif olmayan ilan", 2, 5, "R-05", "Birim", "EP"),
    ("FR-05", "Şartlarla arama ve sebep söyleme", 3, 3, "R-07", "Birim, Entegrasyon", "Karar tablosu, EP"),
    ("FR-06", "İlan sorularına veritabanından cevap", 3, 5, "R-03", "Entegrasyon, LLM değerlendirme", "Error guessing"),
    ("FR-07", "Boş randevu saatlerini bulma", 3, 5, "R-05", "Birim", "BVA, EP"),
    ("FR-08", "Randevu oluşturma ve kayıt öncesi kontrol", 3, 5, "R-04, R-05, R-06", "Birim, Entegrasyon, Sistem", "Karar tablosu, BVA"),
    ("FR-09", "Randevu iptali", 2, 4, "R-06, R-12", "Birim, Sistem", "BVA, Durum geçişi"),
    ("FR-10", "Randevu taşıma (tek işlem)", 3, 4, "R-13", "Birim, Entegrasyon", "Karar tablosu, Durum geçişi"),
    ("FR-11", "İnsan danışmana devir", 3, 3, "R-07", "Entegrasyon, Sistem", "Durum geçişi"),
    ("FR-12", "Danışman paneli", 2, 3, "R-11", "Sistem", "EP"),
    ("FR-13", "Müsait aralık ekleme ve silme", 3, 4, "R-05", "Birim, Sistem", "BVA, EP"),
    ("FR-14", "Sesli tekrar ve onay", 3, 4, "R-19", "Birim, Sistem", "Durum geçişi, EP"),
    ("FR-15", "Anlaşılamama ve mikrofon izni", 3, 3, "R-01, R-16", "Birim, Entegrasyon", "BVA, Durum geçişi"),
    ("FR-16", "Yönetici paneli ve danışman adına aralık", 2, 3, "R-11", "Sistem", "EP"),
    ("NFR-01", "İlan sorguları p95 ≤ 2 sn", 2, 3, "-", "Sistem (k6)", "Performans"),
    ("NFR-02", "Sesli cevap medyan ≤ 6 sn (Should)", 3, 2, "R-10", "Sistem", "Performans"),
    ("NFR-03", "Erişim kontrolü 401/403", 2, 5, "R-11", "Entegrasyon, Sistem", "EP, Güvenlik"),
    ("NFR-04", "Girdi doğrulama", 3, 4, "R-19", "Birim, Entegrasyon", "EP, BVA, Güvenlik"),
    ("NFR-05", "Kullanılabilirlik görevleri", 3, 3, "R-14", "Sistem (kullanılabilirlik)", "Kullanıcı görevi"),
    ("NFR-06", "Uydurma bilgi sıfır", 3, 5, "R-03", "LLM değerlendirme", "Error guessing"),
    ("NFR-07", "Dış servis hatalarına dayanıklılık", 3, 3, "R-09, R-13", "Entegrasyon", "Error guessing"),
    ("NFR-08", "Önemli bilgi tanıma ≥ %90", 4, 4, "R-02, R-19", "Sistem (ses seti)", "Ölçüm"),
    ("NFR-09", "Cevap kısalığı (Should)", 3, 2, "R-03", "LLM değerlendirme", "Ölçüm"),
    ("BR-01", "Çakışma yasağı", 3, 5, "R-04", "Birim, Entegrasyon", "BVA, Eş zamanlılık"),
    ("BR-02", "Randevu zamanı (aralık, :00/:30, 2 sa, 14 gün)", 3, 5, "R-05, R-06", "Birim", "BVA, Karar tablosu"),
    ("BR-03", "İptal ve taşıma süresi", 3, 4, "R-06", "Birim", "BVA"),
    ("BR-04", "Kişi başı 3 aktif randevu", 2, 3, "-", "Birim", "BVA"),
    ("BR-05", "İlan durumu", 2, 5, "-", "Birim", "EP, Karar tablosu"),
    ("BR-06", "Randevusu olan aralık silinemez", 2, 4, "R-05", "Birim, Sistem", "EP, Durum"),
]

HEADER_FILL = PatternFill("solid", fgColor="0B3D63")
HEADER_FONT = Font(bold=True, color="FFFFFF")
THIN = Side(style="thin", color="B8C4CE")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="top")
LEVEL = 'IF({s}>=12,"Yüksek",IF({s}>=6,"Orta","Düşük"))'


def style_sheet(ws, widths, header_row=1):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for cell in ws[header_row]:
        cell.fill, cell.font, cell.border = HEADER_FILL, HEADER_FONT, BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for row in ws.iter_rows(min_row=header_row + 1):
        for cell in row:
            cell.border, cell.alignment = BORDER, WRAP
    ws.freeze_panes = ws.cell(row=header_row + 1, column=2)
    ws.auto_filter.ref = ws.dimensions


def add_level_colors(ws, col, first, last):
    rng = f"{col}{first}:{col}{last}"
    for text, color in (("Yüksek", "F8D7DA"), ("Orta", "FFF3CD"), ("Düşük", "D4EDDA")):
        ws.conditional_formatting.add(
            rng, FormulaRule(formula=[f'{col}{first}="{text}"'], fill=PatternFill("solid", fgColor=color)))


def add_scale_validation(ws, cols, first, last):
    dv = DataValidation(type="whole", operator="between", formula1="1", formula2="5",
                        error="1 ile 5 arasında bir tam sayı girin.", showErrorMessage=True)
    ws.add_data_validation(dv)
    for col in cols:
        dv.add(f"{col}{first}:{col}{last}")


def build_risks(wb):
    ws = wb.active
    ws.title = "Risk Tablosu"
    ws.append(["Risk ID", "Risk", "Kategori", "İlgili gereksinim", "Olasılık (1-5)", "Etki (1-5)",
               "Risk skoru (O × E)", "Seviye", "Önlem", "Sorumlu", "İlgili karar", "Durum"])
    for i, (rid, risk, cat, req, p, e, mit, owner, ref) in enumerate(RISKS, start=2):
        ws.append([rid, risk, cat, req, p, e, f"=E{i}*F{i}", "=" + LEVEL.format(s=f"G{i}"), mit, owner, ref, "Açık"])
        for col in "EFGH":
            ws[f"{col}{i}"].alignment = CENTER
    last = len(RISKS) + 1
    style_sheet(ws, [8, 42, 15, 20, 10, 9, 11, 10, 60, 13, 16, 9])
    for i in range(2, last + 1):
        for col in "EFGH":
            ws[f"{col}{i}"].alignment = CENTER
    add_level_colors(ws, "H", 2, last)
    add_scale_validation(ws, "EF", 2, last)


def build_requirements(wb):
    ws = wb.create_sheet("Gereksinim Önceliği")
    ws.append(["Gereksinim", "Kısa tanım", "Hata olasılığı (1-5)", "Etki (1-5)", "Skor (O × E)",
               "Test önceliği", "İlgili risk", "Test seviyeleri", "Test teknikleri"])
    for i, (rid, name, p, e, risk, levels, tech) in enumerate(REQS, start=2):
        ws.append([rid, name, p, e, f"=C{i}*D{i}", "=" + LEVEL.format(s=f"E{i}"), risk, levels, tech])
    last = len(REQS) + 1
    style_sheet(ws, [11, 40, 12, 9, 10, 11, 14, 26, 26])
    for i in range(2, last + 1):
        for col in "CDEF":
            ws[f"{col}{i}"].alignment = CENTER
    add_level_colors(ws, "F", 2, last)
    add_scale_validation(ws, "CD", 2, last)


def build_legend(wb):
    ws = wb.create_sheet("Ölçek ve Açıklama")
    rows = [
        ("Proje", "EmlakAsistan — Geliştirici ve QA ekibi risk analizi"),
        ("Sürüm / tarih", "1.0 / 12.12.2026"),
        ("Hazırlayan", f"{S1}, {S2}"),
        ("Dayanak", "SRS v2, User Stories v1.0, Technical_Decisions.pdf (TD), Software Test Plan"),
        ("", ""),
        ("Olasılık", "1 Çok düşük · 2 Düşük · 3 Orta · 4 Yüksek · 5 Çok yüksek"),
        ("Etki", "1 Önemsiz · 2 Küçük (kozmetik) · 3 Orta (işlev kısmen bozulur) · "
                 "4 Büyük (ana akış veya kural bozulur) · 5 Kritik (çift randevu, yanlış bilgi, yetkisiz erişim)"),
        ("Risk skoru", "Olasılık × Etki (1-25)"),
        ("Seviye", "Yüksek: skor ≥ 12 · Orta: 6-11 · Düşük: ≤ 5"),
        ("Test önceliği", "Yüksek skorlu gereksinimler önce tasarlanır ve yürütülür; her test seviyesinde ilk sırada koşulur. "
                          "Yüksek riskliler için en az bir pozitif ve bir negatif test zorunludur."),
        ("Güncelleme", "Risk durumu (Açık / Azaltıldı / Gerçekleşti / Kapandı) her test turundan sonra güncellenir."),
        ("İlgili karar", "Y-xx: Technical_Decisions bölüm 2 gereksinim yorumu · TD x.y: Technical_Decisions bölümü"),
    ]
    for r in rows:
        ws.append(r)
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 110
    for row in ws.iter_rows():
        row[0].font = Font(bold=True)
        for cell in row:
            cell.alignment = WRAP


def main():
    wb = Workbook()
    build_risks(wb)
    build_requirements(wb)
    build_legend(wb)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print(f"  xlsx: {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
