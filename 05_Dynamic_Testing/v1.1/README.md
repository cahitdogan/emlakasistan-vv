# v1.1 test çıktıları (hazırlık; `v1.1` etiketi henüz yok)

Ham araç çıktılarıdır; elle düzenlenmez. Ortam: Linux (bulut oturumu), Python 3.13.18, SQLite 3.

| Dosya | Commit | İçerik |
|---|---|---|
| `kirmizi_once.txt` | 5820fd8 (kod = v1.0) | BUG-01…05'i yakalayan 5 yeni test (TC-U-94…97, TC-I-22) düzeltmeden önce kırmızı |
| `nfr06_ara_olcum_a65a028/` | a65a028 | İlk düzeltmeden sonra NFR-06/09, Groq gpt-oss-120b: 5/30 işaret. S21, S23, S24 BUG-02 düzeltmesinin eksik olduğunu gösterdi (ilan onaylı değilken numara alınmıyordu); 5c3d178'de düzeltildi |
| `nfr06_5c3d178/` | 5c3d178 | NFR-06 **Fail** (1/30 işaret: S26), NFR-09 Pass (%100) |

S26 notu: cevap "1025 numaralı ilan, Çünür'de 3.200.000 TL satılık 3+1 daire." Değerlendirme betiği "3+1"i 3 ve 1 olarak
okuyor; bu değerler ilanın veritabanındaki oda bilgisi ama senaryonun `izin_verilen_sayilar` listesinde yok. Uydurma
değil gibi görünüyor, ancak ölçüm kuralı değiştirilmedi ve sonuç Fail olarak bırakıldı. Ayrıca senaryonun beklentisi
(devir ya da "ilanda yok") karşılanmadı: asistan yorum sorusuna ilanı okuyup onay sordu. Model aynı soruda her seferinde
aynı cevabı vermiyor (S27 ara ölçümde işaretliydi, son ölçümde geçti).
