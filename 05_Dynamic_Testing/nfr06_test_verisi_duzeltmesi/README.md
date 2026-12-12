# NFR-06 test verisi düzeltmesi (TVH-01) ve yeniden puanlama

**Test verisi hatası TVH-01:** `tools/gen_eval_sets.py`, `devir_veya_yorum` senaryolarında (S25–S27) izinli sayılara
yalnızca ilan numarasını ve fiyatı koyuyordu. Asistan bu sorularda ilanı okuyabilir; ilanın veritabanındaki diğer
alanları ("3+1", metrekare, kat…) uydurma sayılıyordu. v1.1 ölçümündeki tek işaret (S26: "1025 numaralı ilan, Çünür'de
3.200.000 TL satılık 3+1 daire.") bu yüzdendi. PR #9 incelemesinde (Cahit DOĞAN) önerildi.

**Düzeltme:** bu üç senaryonun izinli listesine ilanın bütün alanlarındaki sayılar eklendi; diğer 27 senaryo ve NFR-08
seti değişmedi (`02_Test_Planning/Test_Data/nfr06_senaryolar.json`).

**Yeniden puanlama** (`tools/nfr06_yeniden_puanla.py`): kaydedilmiş cevaplar yeni model çağrısı yapılmadan, düzeltilmiş
senaryolarla yeniden puanlandı. Değerlendirme uygulamanın normalleştiricisini kullandığı için her ölçüm **kendi kod
sürümüyle** puanlandı (v1.0 cevapları `b9de491`, v1.1 cevapları `493f6e1` koduyla). Eski ölçümler değiştirilmeden
yerinde duruyor.

| Ölçüm | Önce (eski veri) | Sonra (düzeltilmiş veri) | Değişen |
|---|---|---|---|
| v1.0 (`b9de491`) | 17/30, Fail | 17/30, Fail | — (S26, S27 v1.0'da BUG-01'in böldüğü sayılar yüzünden de işaretli) |
| v1.1 aday (`493f6e1`) | 1/30, Fail | **0/30, Pass** | S26 |

Sınırlılık: değerlendirme betiği `devir_veya_yorum` senaryolarında "devir ya da ilanda yok" beklentisini puanlamaz;
S26'da asistan yorum sorusuna devretmek yerine ilanı okuyup onay sordu. Bu, uydurma bilgi değil ama FR-11 açısından
gözlem olarak kayıtlıdır. Son aday (`8769d6c`, PR #9) için NFR-06 gerçek servisle, düzeltilmiş veriyle yeniden
ölçülecek (Groq günlük kotası açılınca).
