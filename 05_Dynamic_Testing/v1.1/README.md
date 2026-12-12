# v1.1 test çıktıları (1. aday `493f6e1`, 2. aday `16f0ccf`)

Ham araç çıktılarıdır; elle düzenlenmez. Yürütme kaydı: `02_Test_Planning/executions.csv` → `Test_Cases.xlsx` (v1.1
satırları ayrı). Ortam: Linux (bulut oturumu), Python 3.13.18, SQLite 3, Chromium (Playwright). `v1.1` etiketi STP 9'daki sıraya göre UAT'den sonra verilecek (UAT `v1.0` etiketiyle yapılır; UAT'de çıkan hatalar ve
Change Request de v1.1'e girer). Son aday: `8769d6c`. 1. adayın gerçek servisli
ölçümleri (NFR-02, 06, 07, 09) `493f6e1`'dedir; son aday için Groq kotası açılınca tekrarlanacak.

| Dosya | Commit | İçerik |
|---|---|---|
| `kirmizi_once.txt` | 5820fd8 (kod = v1.0) | BUG-01…05'i yakalayan 5 yeni test (TC-U-94…97, TC-I-22) düzeltmeden önce kırmızı |
| `cr01_kirmizi_once.txt` | 1af171c (kod = 6bf45a9) | CR-01'in 4 yeni testi (TC-U-98…100, TC-I-23) değişiklikten önce kırmızı |
| `junit_unit_integration.xml`, `pytest_unit_integration.txt` | 493f6e1 | 137 birim + entegrasyon testi, 137 Pass |
| `../Coverage_Report/v1.1_coverage.xml`, `../Coverage_Report/v1.1_html/`, `kapsam_esigi.txt` | 493f6e1 | Deyim %92,2 (1756/1904), dal %83,2 (356/428) |
| `junit_system.xml`, `pytest_system.txt` | 493f6e1 | 6 sistem testi (TC-S-07…10, TC-N-03, TC-N-04), 6 Pass |
| `nfr06_493f6e1/` | 493f6e1 | TC-N-06 **Fail** (1/30, S26), TC-N-09 Pass (%100); Groq gpt-oss-120b, yazılı girdi |
| `nfr06_5c3d178/`, `nfr06_ara_olcum_a65a028/` | 5c3d178, a65a028 | Ara ölçümler (1/30 ve 5/30); a65a028'deki ölçüm BUG-02 düzeltmesinin eksiğini gösterdi |
| `nfr02/` | 493f6e1 | TC-N-02 Pass (medyan 2,46 sn); v1.0'daki 20 cümle Piper sesiyle (`tools/sesli_tur_tekrari.py`). BUG-03 (T05) ve BUG-04 (T17) retest'i; yeni BUG-06 (T07) |
| `bug06_09_kirmizi_once.txt` | 764bf3a (kod = 493f6e1) | BUG-06…09'u yakalayan 6 test (TC-U-101…105) düzeltmeden önce kırmızı |
| `aday_16f0ccf/` | 16f0ccf | BUG-06…09 düzeltmesinden sonra ikinci aday: 143 birim/entegrasyon + 6 sistem testi Pass; kapsam %92,3 / %84,1 |
| `tc_u_106_kirmizi_once.txt` | 16f0ccf | PR #9 incelemesinin bulduğu gerileme: TC-U-106 düzeltmeden önce kırmızı |
| `aday_8769d6c/` | 8769d6c | **Son aday** (inceleme düzeltmesi sonrası): 147 birim/entegrasyon + 6 sistem testi Pass; kapsam %92,4 / %84,2 |
| `nfr07/` | 493f6e1 | TC-N-07 Pass; geçersiz Groq anahtarıyla STT/LLM hatası. BUG-05 retest'i |

S26 notu: cevap "1025 numaralı ilan, Çünür'de 3.200.000 TL satılık 3+1 daire." Değerlendirme betiği "3+1"i 3 ve 1 olarak
okuyor; bu değerler ilanın veritabanındaki oda bilgisi ama senaryonun `izin_verilen_sayilar` listesinde yok. Uydurma
değil gibi görünüyor; ölçüm kuralı değiştirilmedi ve sonuç Fail bırakıldı. Ayrıca senaryonun beklentisi (devir ya da
"ilanda yok") karşılanmadı: asistan yorum sorusuna ilanı okuyup onay sordu.

Sistem testlerinde görüşme sayfası `cdn.jsdelivr.net`'ten bir betik yüklemeye çalıştı; bu ortamın ağı o adrese izin
vermediği için yüklenemedi. Otomatik sistem testleri bundan etkilenmedi (mikrofon/VAD kullanan testler elle yapılır).
