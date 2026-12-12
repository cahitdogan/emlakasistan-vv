# TC-N-02 (NFR-02) ölçümü ve BUG-03/BUG-04 retest'i — v1.1 aday (`493f6e1`)

- Yöntem v1.0 ile aynı (`../../v1.0/nfr02/README.md`): 20 müşteri cümlesi Piper (tr_TR-dfki-medium) ile sese çevrildi
  ve gerçek servislerle (Groq whisper-large-v3-turbo, Groq openai/gpt-oss-120b, yerel Piper) çalışan sunucunun
  `/api/gorusme/{id}/ses` uç noktasına tek görüşmede sırayla gönderildi (turlar arası 8 sn). Veri: `seed --uat`.
- Cümleler (`cumleler.txt`) v1.0 dökümündeki müşteri cümleleridir. v1.0'ın girdi listesi depoda olmadığı için STT
  çıktısından alındı; T08 ve T16'da STT'nin "3-1" yazdığı yer "üç artı bir" olarak okundu.
- Betik: `tools/sesli_tur_tekrari.py`; özet: `python -m degerlendirme.gecikme sunucu_sure_gunlugu.txt`.
- Sonuç (`nfr02_sonuc.json`): medyan 2,46 sn (STT 0,76, LLM 0,81, TTS 0,88), en uzun 3,35 sn → **Pass** (≤ 6 sn).

Retest (`gorusme_dokumu.txt`):

| Tur | Cümle | v1.0 | v1.1 |
|---|---|---|---|
| T05 | "Bina kaç yaşında?" | "1000 numaralı bir ilan bulamadım…" (BUG-03) | "1024 numaralı ilan bina 12 yaşında." |
| T17 | "1025 numaralı ilanın fiyatı ne kadar?" | "Tamam, 1025 numaralı ilan. Görmek için…" (BUG-04) | "1025 numaralı ilan fiyatı 3.200.000 TL." |

Yeni bulgu ve gözlemler:

- T07 "Yarın saat 14'te olur mu?": model araç çağırmadan önceki turda okunan saatleri (09:00, 09:30, 10:00) tekrar
  etti; uydurma denetimi bu turun araç sonucu olmadığı için cevabı engelledi ve "Bu bilgiyi ilanda bulamadım…" okundu
  (`sunucu_sure_gunlugu.txt`, GROUNDING_RED). Kod v1.0'da da aynı; v1.0 ölçümünde model aracı çağırdığı için
  görülmedi. **BUG-06 (#10)**.
- T19 "Ada parsel numarası kaç?": STT "Adaparsen numarası kaç?" yazdı, asistan arama sonucu verdi. Aynı cümle v1.0'da
  doğru tanınmıştı; konuşma tanıma dalgalanması (NFR-08 riski), kod hatası değil.
- T10 "1090 numaralı ilan nasıl?": BUG-04 düzeltmesiyle ilan seçildi ve ilan bilgileri aynı turda okundu (v1.0'da
  yalnızca seçiliyordu).
