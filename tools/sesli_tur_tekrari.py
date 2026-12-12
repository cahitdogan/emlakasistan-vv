#!/usr/bin/env python3
"""TC-N-02 (NFR-02) sesli turlarını tekrar oynatır: her müşteri cümlesi Piper ile sese çevrilir ve çalışan sunucunun
/api/gorusme/{id}/ses uç noktasına tek görüşmede sırayla gönderilir (SRS 2.4 yapay sese izin verir).

Kullanım (03_Application içinde, sunucu `python -m emlakasistan 2>&1 | tee sunucu.log` ile çalışırken):
    python ../tools/sesli_tur_tekrari.py cumleler.txt gorusme_dokumu.txt [--url http://127.0.0.1:8000] [--bekle 8]
Süreler sunucu günlüğündeki SURE satırlarından `python -m degerlendirme.gecikme sunucu.log` ile özetlenir.
"""
import argparse
import time
from pathlib import Path

import httpx
from emlakasistan.adapters.tts import PiperTTS
from emlakasistan.config import Settings, load_dotenv


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("cumleler", type=Path)
    p.add_argument("dokum", type=Path)
    p.add_argument("--url", default="http://127.0.0.1:8000")
    p.add_argument("--bekle", type=float, default=8.0, help="turlar arası bekleme (ücretsiz kota için)")
    a = p.parse_args()
    load_dotenv()
    tts = PiperTTS(Settings().piper_model)
    cumleler = [c.strip() for c in a.cumleler.read_text(encoding="utf-8").splitlines() if c.strip()]
    with httpx.Client(base_url=a.url, timeout=60) as c:
        baslangic = c.post("/api/gorusme").json()
        gid = baslangic["gorusme_id"]
        satirlar = [f"Sesli tur tekrarı ({len(cumleler)} tur, Piper sesi -> /api/gorusme/{{id}}/ses)", "",
                    f"== görüşme {gid}", f"ASİSTAN: {baslangic['cevap']}"]
        for i, cumle in enumerate(cumleler, 1):
            r = c.post(f"/api/gorusme/{gid}/ses", files={"ses": ("tur.wav", tts.sentezle(cumle), "audio/wav")})
            j = r.json()
            satirlar += [f"MÜŞTERİ (girdi T{i:02d}): {cumle}", f"MÜŞTERİ (STT): {j.get('taninan')}",
                         f"ASİSTAN: {j.get('cevap')}  [HTTP {r.status_code}, ses: {'var' if j.get('ses') else 'yok'}]"]
            print(satirlar[-3], satirlar[-2], satirlar[-1], sep="\n", flush=True)
            time.sleep(a.bekle)
    a.dokum.write_text("\n".join(satirlar) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
