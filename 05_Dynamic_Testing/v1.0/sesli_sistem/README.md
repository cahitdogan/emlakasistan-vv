# Sesli sistem testleri — v1.0 (`b9de491`), yapay ses

TC-S-01…06, TC-S-11, TC-S-12. Yöntem: `tools/sesli_sistem_testi.py` (uyarlamalı sürüm, `a59f051`). Müşteri cümleleri
Piper (tr_TR-dfki-medium) ile sese çevrilip tarayıcıya **sanal mikrofon** olarak verildi; görüşme ekranı, Silero VAD,
Groq STT (whisper-large-v3-turbo), LLM (openai/gpt-oss-120b) ve Piper TTS gerçek; panel adımları Playwright ile.
Sunucu her test için `v1.0` etiketinin temiz kopyasından ve taze `seed --uat` verisiyle başlatıldı (`sunucu_*.log`).

**Sınırlılık:** İnsan sesi ve fiziksel mikrofon kullanılmadı (SRS 2.4 konuşma tanıma testlerinde yapay sese izin
verir); sonuçlar gerçek kullanıcıyla yapılacak sesli testlerin yerine geçmez. Video yok (ortamdaki ffmpeg uyumsuz);
her turdan sonra ekran görüntüsü (`ekran_NN.png`), görüşme dökümü ve tarayıcı konsolu (`dokum.txt`) var. Test
yürütücüsü gibi yapılan ek turlar dökümde `[uyarlama]` ile işaretli. Testler 12.12.2026 Cumartesi akşamı yapıldığı
için "yarın" yerine "Pazartesi" kullanıldı (Pazar günü müsait aralık yok).

| Test | Sonuç | Not |
|---|---|---|
| TC-S-01 | Pass | |
| TC-S-02 | Pass | Grounding saat önerisini engelledi (BUG-06); 1. koşuda BUG-07 görüldü |
| TC-S-03 | Pass, sonra Fail | `TC-S-03_onceki_deneme/` Pass; `TC-S-03/` STT telefonu yanlış saydı, randevu oluşmadı. STT'ye bağlı değişken |
| TC-S-04 | Fail | "9.999" → "999 numaralı bir ilan bulamadım" (BUG-01) |
| TC-S-05 | Fail | Çok sıfırlı telefonlar tanınmadı; taşımada teyit döngüsü (BUG-08) |
| TC-S-06 | Pass | |
| TC-S-11 | Pass | Öksürük yerine anlamsız heceli konuşma |
| TC-S-12 | Fail | "Pazartesi" yarına çevrildi (BUG-09) + BUG-06 |

Grounding engellemeleri sunucu günlüklerinde `GROUNDING_RED` satırlarıdır.
