# Sesli sistem testleri — 1. koşu (katı betik), v1.0 (`b9de491`)

`tools/sesli_sistem_testi.py`'nin ilk sürümüyle (`b120e96`) yapılan koşu. Müşteri cümleleri sabit sırayla söylendi;
asistan numarayı yeniden istediğinde veya cümleyi anlamadığında betik tekrar etmedi, bu yüzden TC-S-03, 05 ve 12'nin
akışı kaydı ve TC-S-11 zaman aşımına uğradı (sentetik gürültü/mırıltı VAD tarafından konuşma sayılmadı). Bu koşu
**test sonucu olarak kullanılmadı**; sonuçlar uyarlamalı 2. koşudadır (`../sesli_sistem/`). Gerçek bulgular içerdiği
için saklanır:

- TC-S-02: STT "Çünürdeki" yazınca semt araması boş döndü (BUG-07 adayı; 2. koşuda yeniden gözlenirse kaydedilir).
- TC-S-03, 05, 12: telefon biçimini açıklayan cevaplar ("11 haneli, 05 ile başlayan") uydurma denetimine takıldı;
  sunucu günlüklerinde GROUNDING_RED.
- TC-S-04: "9.999" → "999 numaralı bir ilan bulamadım" (BUG-01'in sesli akıştaki görünümü).
- Kısa "Evet." birkaç kez düşük STT güveniyle "Sizi anlayamadım" aldı; Piper'ın "Hayır." telaffuzu "Hırır." tanındı.
- TC-S-01, 02, 04, 06 ve 12'nin bir kısmında Silero VAD modeli ağ hatası yüzünden yüklenemedi ve sayfa yedek enerji
  eşiğine düştü (dökümlerdeki konsol uyarıları).
