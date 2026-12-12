#!/usr/bin/env python3
"""07_Defect_Management/Bug_Report.xlsx dosyasını üretir (kaynak: bu dosyadaki HATALAR; ayrıntı GitHub Issues).

Kullanım:
    .venv/bin/python tools/build_bug_report.py

Her satır bir GitHub Issue'ya bağlıdır. Durum, sürüm ve retest sonuçları Issue yorumlarıyla aynı tutulur.
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

from build_test_matrices import style

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "07_Defect_Management" / "Bug_Report.xlsx"
REPO = "https://github.com/cahitdogan/emlakasistan-vv"

SUTUNLAR = ["Bug ID", "Issue", "Başlık", "Modül", "Gereksinim", "Bulan test", "Bulunduğu sürüm", "Severity",
            "Priority", "Durum", "Kök neden", "Düzeltme commit", "Düzeltildiği sürüm", "Retest", "Retest sonucu",
            "Regresyon", "Kanıt", "Bulan", "Düzelten"]

V10, V11 = "v1.0 (b9de491)", "v1.1 aday (493f6e1)"
REG = "Regression_Test_Report.pdf, Bölüm 4"
HATALAR = [
    ["BUG-01", 4, "Normalleştirici binlik ayırıcılı ve ondalıklı sayıları bölüyor; doğru cevaplar engelleniyor",
     "chat/normalize.py, chat/grounding.py", "NFR-06, FR-06, NFR-08", "TC-N-06", V10, "High", "P2", "Resolved",
     "KELIME_RE noktalama işaretini ayrı token alıyor; _birlestir noktadan/virgülden sonraki rakam grubunun önüne "
     "boşluk ekliyor; grounding bölünmüş sayıyı izinli kümede bulamıyor",
     "a65a028", "v1.1", "TC-U-95 (yeni); TC-N-06 (bulan test)",
     "TC-U-95 Pass. TC-N-06: v1.0'daki 14 yanlış işaretin hepsi kalktı (17/30 → 1/30); kalan S26 bu hatadan değil",
     REG, "05_Dynamic_Testing/v1.1/kirmizi_once.txt; nfr06_493f6e1/", "Cahit DOĞAN", "Cemil Can Öz"],
    ["BUG-02", 5, "İlanda olmayan özellik sorulunca 'ilanda yok' yerine tek kelime söyleniyor",
     "chat/conversation.py", "FR-06, NFR-06 (AC-02.2)", "TC-N-06", V10, "Medium", "P2", "Resolved",
     "_serbest_cevap araç çağrılmadan gelen tek kelimelik cevabı (araç çağrısı metne kaçmış) yakalamıyor",
     "a65a028, 5c3d178, 8769d6c", "v1.1", "TC-U-96 (yeni); TC-N-06 (S21–S24)",
     "TC-U-96 Pass. TC-N-06'da S21–S24 'Bu bilgi ilanda yok…' dedi. Not: a65a028'deki ilk düzeltme, ilan "
     "onaylı değilken eksikti (ara ölçümde S21, S23, S24); 5c3d178'de tamamlandı. PR #9 incelemesi kısa normal cevapların da alan adı sayıldığı bir gerileme buldu; TC-U-106 ile 8769d6c'de düzeltildi",
     REG, "05_Dynamic_Testing/v1.1/nfr06_ara_olcum_a65a028/; nfr06_493f6e1/", "Cahit DOĞAN", "Cemil Can Öz"],
    ["BUG-03", 6, "'Bina' kelimesi 1000 sayısına çevriliyor; asistan olmayan ilanı arıyor",
     "chat/normalize.py", "FR-06, FR-03, NFR-08", "TC-N-02 (T05)", V10, "High", "P1", "Resolved",
     "_kok 'bina'yı 'bin' + '-a' hâl eki olarak ayırıyor; aynı risk 'onu' için de vardı",
     "a65a028", "v1.1", "TC-U-94 (yeni); TC-N-02 T05 (aynı cümle, Piper sesi)",
     "TC-U-94 Pass. TC-N-02 T05: '1024 numaralı ilan bina 12 yaşında.'",
     REG, "05_Dynamic_Testing/v1.1/nfr02/gorusme_dokumu.txt", "Cahit DOĞAN", "Cemil Can Öz"],
    ["BUG-04", 7, "Okunan ilanlardan birinin numarasıyla soru sorulunca soru cevaplanmıyor, yalnızca ilan seçiliyor",
     "chat/conversation.py", "FR-06, FR-03", "TC-N-02 (T17)", V10, "Medium", "P2", "Resolved",
     "_aday_secimi aday numara geçince ilanı onaylayıp turu bitiriyor; cümlenin soru kısmı LLM'e gitmiyor",
     "a65a028", "v1.1", "TC-U-97 (yeni); TC-N-02 T17 (aynı cümle, Piper sesi)",
     "TC-U-97 Pass. TC-N-02 T17: sonuç Regression_Test_Report.pdf Bölüm 3",
     REG, "05_Dynamic_Testing/v1.1/nfr02/gorusme_dokumu.txt", "Cahit DOĞAN", "Cemil Can Öz"],
    ["BUG-05", 8, "STT hatasında özür mesajı seslendirilmiyor ve transkripte yazılmıyor",
     "web/chat_routes.py, chat/conversation.py", "NFR-07, SRS 6.4", "TC-N-07", V10, "Low", "P4", "Resolved",
     "ses_turu STT hatasında Asistan'ı atlayıp doğrudan TurSonucu döndürüyor; _tur_yaz ve TTS çağrılmıyor",
     "a65a028", "v1.1", "TC-I-22 (yeni); TC-N-07 (aynı senaryo, geçersiz anahtar)",
     "TC-I-22 Pass. TC-N-07: ses alanı dolu, özür transkriptte asistan turu",
     REG, "05_Dynamic_Testing/v1.1/nfr07/sonuc.txt", "Cahit DOĞAN", "Cemil Can Öz"],
    ["BUG-06", 10, "Önceki turda okunan saatleri tekrar eden cevap uydurma denetiminde engelleniyor",
     "chat/conversation.py, chat/grounding.py", "FR-07, NFR-06", "TC-N-02 (v1.1 retest, T07)", V11, "Medium",
     "P3", "Resolved",
     "_serbest_cevap izinli sayıları yalnızca bu turun araç sonuçlarından, ilan alanlarından ve müşteri cümlesinden "
     "alıyor; önceki asistan turunda okunan (zaten denetlenmiş) saatler izinli değil. v1.0'da da var",
     "16f0ccf", "v1.1", "TC-U-104, TC-U-105 (yeni); TC-N-02, TC-N-06, TC-S-02/03/05/12 (bulan testler)",
     "TC-U-104, TC-U-105 Pass; uydurma değer hâlâ engelleniyor (TC-U-81, TC-U-105). Gerçek servisle retest (bulan test) Groq günlük kotası açılınca yapılacak", REG, "05_Dynamic_Testing/v1.1/nfr02/gorusme_dokumu.txt (T07), sunucu_sure_gunlugu.txt; "
     "sesli sistem testlerinde ek görünümler (müşterinin '14'te' dediği saat, telefon kuralı açıklaması): "
     "05_Dynamic_Testing/v1.0/sesli_sistem/sunucu_TC-S-0*.log", "Cemil Can Öz", "—"],
    ["BUG-07", 11, "Semt ekli söylenince ('Çünürdeki') arama boş dönüyor", "domain/search.py", "FR-03, FR-05 (AC-01.2)",
     "TC-S-02 (sesli, 1. koşu v1.0; v1.1'de tekrar)", "v1.0 (b9de491)", "Medium", "P2", "Resolved",
     "_uyar semti birebir eşitlikle karşılaştırıyor; model hâl ekli biçimi ('Çünürdeki', \"Çünür'deki\") verince "
     "eşleşme yok", "16f0ccf", "v1.1", "TC-U-101 (yeni); TC-S-02 (bulan test)",
     "TC-U-101 Pass. Gerçek servisle retest (bulan test) Groq günlük kotası açılınca yapılacak", REG,
     "05_Dynamic_Testing/v1.1/sesli_sistem/TC-S-02/; v1.0/sesli_sistem_kosu1_betikli/TC-S-02/", "Cemil Can Öz", "—"],
    ["BUG-08", 12, "Randevu taşıma isteğinde telefon teyidi döngüye giriyor", "chat/tools.py", "FR-10, FR-14 (AC-05.3)",
     "TC-S-05 (sesli, v1.0)", "v1.0 (b9de491)", "Medium", "P2", "Resolved",
     "Model randevu_tasi yerine randevularimi_bul'u yeniden çağırıyor; randevularimi_bul doğrulanmış numara için de "
     "teyidi baştan istiyor", "16f0ccf", "v1.1", "TC-U-102 (yeni); TC-S-05 (bulan test)",
     "TC-U-102 Pass. Gerçek servisle retest (bulan test) Groq günlük kotası açılınca yapılacak", REG, "05_Dynamic_Testing/v1.0/sesli_sistem/TC-S-05/ (görüşme 3)",
     "Cemil Can Öz", "—"],
    ["BUG-09", 13, "Gün adıyla istenen randevu yanlış güne çevriliyor ('Pazartesi' → yarın)", "chat/conversation.py",
     "FR-07, FR-08 (AC-03.1, AC-03.6)", "TC-S-12 (sesli, v1.0)", "v1.0 (b9de491)", "Medium", "P2", "Resolved",
     "Sistem mesajı yalnızca bugünün ve yarının tarihini veriyor; gün adının tarihe çevrilmesi modele bırakılmış",
     "16f0ccf", "v1.1", "TC-U-103 (yeni); TC-S-12 (bulan test)",
     "TC-U-103 Pass (sistem mesajında gün tablosu). Modelin tabloyu kullanması gerçek serviste doğrulanacak; Gerçek servisle retest (bulan test) Groq günlük kotası açılınca yapılacak", REG, "05_Dynamic_Testing/v1.0/sesli_sistem/TC-S-12/", "Cemil Can Öz", "—"],
]


def main() -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Hatalar"
    ws.append(SUTUNLAR)
    for h in HATALAR:
        ws.append([h[0], f"#{h[1]}", *h[2:]])
        hucre = ws.cell(row=ws.max_row, column=2)
        hucre.hyperlink = f"{REPO}/issues/{h[1]}"
        hucre.font = Font(color="0563C1", underline="single")
    style(ws, [9, 8, 40, 22, 18, 18, 16, 9, 8, 10, 50, 14, 11, 28, 44, 22, 34, 12, 12])

    oz = wb.create_sheet("Özet")
    oz.append(["Ölçü", "Değer"])
    toplam = len(HATALAR)
    duzeltilen = sum(h[9] in ("Resolved", "Closed") for h in HATALAR)
    # Kapanma için hatayı bulan testle (gerçek servis) retest gerekir; bekleyenlerin retest sonucunda "kotası" geçer
    kapanan = sum(h[9] in ("Resolved", "Closed") and "kotası açılınca" not in h[14] for h in HATALAR)
    for sev in ("Critical", "High", "Medium", "Low"):
        oz.append([f"Severity {sev}", sum(h[7] == sev for h in HATALAR)])
    oz.append(["Toplam hata", toplam])
    oz.append(["v1.0'da bulunan", sum(h[6].startswith("v1.0") for h in HATALAR)])
    oz.append(["v1.1 testlerinde bulunan", sum(h[6].startswith("v1.1") for h in HATALAR)])
    oz.append(["Sesli sistem testlerinde bulunan", sum("sesli" in h[5] for h in HATALAR)])
    oz.append(["Düzeltilen (yeni testi geçen, Resolved)", duzeltilen])
    oz.append(["Bulan testle retest'i de geçen", kapanan])
    oz.append(["Açık (düzeltilmemiş)", toplam - duzeltilen])
    oz.append(["Düzeltme oranı %", round(100 * duzeltilen / toplam, 1)])
    oz.append(["Kapanma oranı % (bulan testle retest dahil)", round(100 * kapanan / toplam, 1)])
    oz.append(["Not", "Resolved: düzeltme v1.1 dalında ve yeni testi geçti. BUG-01…05 gerçek servisle de retest edildi; BUG-06…09 için gerçek servisli retest Groq kotası açılınca yapılacak. Issue'lar PR #9 birleşince kapatılır."])
    style(oz, [40, 60])
    wb.save(OUT)
    print(f"{OUT.relative_to(ROOT)}: {toplam} hata")


if __name__ == "__main__":
    main()
