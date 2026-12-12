# Sesli sistem testleri — v1.1 aday (`493f6e1`), yapay ses

Yöntem `../../v1.0/sesli_sistem/README.md` ile aynı; sunucu bu dalın uygulama kodundan çalıştırıldı.

| Test | Sonuç | Not |
|---|---|---|
| TC-S-01 | Pass | |
| TC-S-02 | Fail | STT "Çünürdeki" yazınca arama boş döndü (BUG-07 tekrarlandı) |
| TC-S-03, TC-S-04 | Blocked | Groq günlük token kotası (200.000) doldu; her turda 429, asistan "teknik sorun" dedi |
| TC-S-05, 06, 11, 12 | Blocked | Aynı kota nedeniyle koşu durduruldu, yürütülmedi |

Kota kayan 24 saatlik pencereyle açılır; Blocked testler kota açılınca yeniden yürütülecek. Bu sırada uygulama
dış servis hatasında beklendiği gibi davrandı (NFR-07: kibar mesaj, 5xx yok, transkript korunuyor).
