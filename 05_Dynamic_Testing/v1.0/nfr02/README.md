# TC-N-02 (NFR-02) ölçümü — v1.0

- Yöntem: 20 müşteri cümlesi Piper (tr_TR-dfki-medium) ile sese çevrildi ve gerçek servislerle (`SERVISLER=gercek`: Groq
  whisper-large-v3-turbo, Groq openai/gpt-oss-120b, yerel Piper) çalışan sunucunun `/api/gorusme/{id}/ses` uç noktasına
  sırayla gönderildi (turlar arası 8 sn, ücretsiz kota için). SRS 2.4 konuşma tanıma testlerinde yapay sese izin verir.
- Ölçülen: sunucuya ses ulaştıktan sesli cevap hazır olana kadar geçen süre (STT + LLM + TTS), `SURE` günlük satırları.
- Sınırlılık: tarayıcının susmayı algılama gecikmesi (Silero VAD, ~0,4 sn) ve ağ süresi dahil değildir; mikrofonla
  elle yapılan sistem testlerinde (TC-S-01…) gözlemsel olarak kontrol edilir.
- Sonuç: medyan 2,48 sn (STT 0,81, LLM 0,66, TTS 0,77), en uzun 4,59 sn → hedef medyan ≤ 6 sn karşılandı.
- Bu turlarda iki işlevsel hata gözlendi: BUG-03 ("Bina" → 1000) T05, BUG-04 (soru yutuluyor) T17. Bkz. `gorusme_dokumu.txt`.
