"""TC-N-08 (NFR-08: önemli bilgilerin ≥ %90'ı doğru tanınır) ve WER.

Kullanım: python -m degerlendirme.tanima
02_Test_Planning/Test_Data/nfr08/K<konuşmacı>_S<no>.wav kayıtları gerçek Groq Whisper'a gönderilir, çıktı
normalleştirilir ve cumleler.json'daki beklenen bilgilerle karşılaştırılır.
"""
import json
import re
import time

import jiwer

from emlakasistan.adapters.stt import GroqWhisperSTT, STTHatasi
from emlakasistan.chat.normalize import normallestir, tr_kucuk

from .ortak import TEST_DATA, ayarlar, kaydet


def main() -> None:
    settings = ayarlar()
    stt = GroqWhisperSTT(settings.stt_base_url, settings.groq_api_key, settings.stt_model, settings.service_timeout_s)
    cumleler = {c["id"]: c for c in json.loads((TEST_DATA / "nfr08" / "cumleler.json").read_text("utf-8"))["cumleler"]}
    kayitlar = sorted((TEST_DATA / "nfr08").glob("K*_S*.wav"))
    if not kayitlar:
        raise SystemExit("Kayıt yok: Test_Data/nfr08/KAYIT.md talimatına göre K1_S01.wav … dosyalarını ekleyin.")
    satirlar, dogru, toplam, refs, hyps = [], 0, 0, [], []
    for wav in kayitlar:
        sid = wav.stem.split("_")[1]
        c = cumleler[sid]
        for deneme in range(3):
            try:
                sonuc = stt.tani(wav.read_bytes())
                break
            except STTHatasi as e:
                print(f"  {wav.name}: {e}; bekleniyor", flush=True)
                time.sleep(15 * (deneme + 1))
        else:
            raise SystemExit(f"{wav.name} tanınamadı")
        normal = tr_kucuk(normallestir(sonuc.metin))
        eslesen = {k: tr_kucuk(str(v)) in normal for k, v in c["beklenen"].items()}
        dogru += sum(eslesen.values())
        toplam += len(eslesen)
        refs.append(" ".join(re.sub(r"[^\w\s]", " ", tr_kucuk(c["metin"])).split()))
        hyps.append(" ".join(re.sub(r"[^\w\s]", " ", tr_kucuk(sonuc.metin)).split()))
        satirlar.append({"kayit": wav.name, "beklenen": c["beklenen"], "taninan": sonuc.metin, "normal": normal,
                         "guven": round(sonuc.guven, 3), "eslesen": eslesen})
        print(f"{wav.name} {sum(eslesen.values())}/{len(eslesen)} guven={sonuc.guven:.2f} | {sonuc.metin}", flush=True)
    oran = 100 * dogru / toplam
    ozet = {"model": settings.stt_model, "kayit": len(kayitlar), "onemli_bilgi": toplam, "dogru": dogru,
            "dogruluk_yuzde": round(oran, 1), "NFR-08": "Pass" if oran >= 90 else "Fail",
            "WER_yuzde": round(100 * jiwer.wer(refs, hyps), 1)}
    print(json.dumps(ozet, ensure_ascii=False))
    print("Kaydedildi:", kaydet("nfr08", {"ozet": ozet, "kayitlar": satirlar}))


if __name__ == "__main__":
    main()
