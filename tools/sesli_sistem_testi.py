#!/usr/bin/env python3
"""Sesli sistem testlerini (TC-S-01…06, TC-S-11, TC-S-12) görüşme ekranı üzerinden yapay sesle yürütür.

Görüşme sayfası gerçek Chromium'da açılır; `navigator.mediaDevices.getUserMedia` bir Web Audio akışıyla değiştirilir
ve müşteri cümleleri (Piper ile sese çevrilmiş) bu sanal mikrofona çalınır. Sayfanın kendi VAD'ı (Silero) konuşmanın
bittiğini algılar ve sesi `/api/gorusme/{id}/ses` uç noktasına gönderir; STT, LLM ve TTS gerçek servislerdir.
SRS 2.4 konuşma tanıma testlerinde yapay sese izin verir. Fiziksel mikrofon ve insan sesi kullanılmaz; bu fark
raporda sınırlılık olarak belirtilir.

Kullanım (03_Application içinde, sunucu `python -m emlakasistan --port 8790 2>&1 | tee sunucu.log` ile, taze
`seed --uat` verisiyle çalışırken):
    python ../tools/sesli_sistem_testi.py --url http://127.0.0.1:8790 --cikti <klasör> [TC-S-01 ...]
Her test için <klasör>/<TC>/ altına her turdan sonraki ekran görüntüsü, görüşme dökümü ve tarayıcı konsolu yazılır.
"""
import argparse
import base64
import io
import math
import os
import random
import struct
import time
import wave
from pathlib import Path

from emlakasistan.adapters.tts import PiperTTS
from emlakasistan.config import Settings, load_dotenv
from playwright.sync_api import Page, sync_playwright

SAHTE_MIKROFON = """
(() => {
  const ctx = new AudioContext();
  const hedef = ctx.createMediaStreamDestination();
  navigator.mediaDevices.getUserMedia = async () => { await ctx.resume(); return hedef.stream; };
  window.__konus = async (b64) => {
    await ctx.resume();
    const bayt = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
    const tampon = await ctx.decodeAudioData(bayt.buffer);
    const kaynak = ctx.createBufferSource(); kaynak.buffer = tampon; kaynak.connect(hedef);
    return new Promise((bitti) => { kaynak.onended = () => bitti(tampon.duration); kaynak.start(); });
  };
})();
"""

TEL_11 = "sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, on bir"
TEL_12 = "sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, on iki"
TEL_D2 = "sıfır beş yüz otuz iki, yüz on bir, on bir, on bir"
TEL_01 = "sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, sıfır bir"
TEL_02 = "sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, sıfır iki"

# Her senaryo bir veya daha çok görüşmedir; görüşme adımları: ("soyle", metin) | ("ses", "gurultu"/"mirilti")
# | ("panel", işlem). "yarın" yerine "Pazartesi": testler 12.12.2026 Cumartesi akşamı yürütüldü, Pazar günü müsait
# aralık yok (seed --uat Pazar'ı atlar).
SENARYOLAR = {
    "TC-S-01": [[("soyle", "1024 numaralı ilan için aradım.")]],
    "TC-S-02": [[("soyle", "Çünür'deki üç artı bir daireyi soracaktım."),
                 ("soyle", "Pazartesi saat on dörtte gelebilir miyim?")]],
    "TC-S-03": [[("soyle", "1024 numaralı ilan için aradım."), ("soyle", "Evet."),
                 ("soyle", "Pazartesi saat on dörtte gelebilir miyim?"),
                 ("soyle", f"Adım Deniz Kaya, telefonum {TEL_01}."), ("soyle", "Hayır."),
                 ("soyle", f"Adım Deniz Kaya, telefonum {TEL_01}."), ("soyle", "Evet.")],
                [("panel", "d1_randevular")]],
    "TC-S-04": [[("soyle", "1030 numaralı ilan için randevu almak istiyorum."),
                 ("soyle", "9999 numaralı ilan için aradım."),
                 ("soyle", "Merkez'de üç artı bir kiralık daire arıyorum, en fazla yirmi bin lira.")]],
    "TC-S-05": [[("soyle", "Randevumu iptal etmek istiyorum."), ("soyle", f"Telefonum {TEL_11}."),
                 ("soyle", "Evet, iptal edin."), ("soyle", "Evet.")],
                [("soyle", "Randevumu iptal etmek istiyorum."), ("soyle", f"Telefonum {TEL_12}."),
                 ("soyle", "Evet, iptal edin."), ("soyle", "Evet.")],
                [("soyle", "Randevumu başka bir saate taşımak istiyorum."), ("soyle", f"Telefonum {TEL_D2}."),
                 ("soyle", "Pazartesi saat on bire alabilir misiniz?"), ("soyle", "Evet.")]],
    "TC-S-06": [[("soyle", "1024 numaralı ilan için aradım."), ("soyle", "Evet."),
                 ("soyle", "Fiyatta indirim olur mu?"), ("soyle", "Peki ne kadar indirim yaparsınız?")],
                [("panel", "d1_devir_kapat")]],
    "TC-S-11": [[("ses", "gurultu"), ("ses", "mirilti")]],
    "TC-S-12": [[("soyle", "1024 numaralı ilan için aradım."), ("soyle", "Evet."),
                 ("soyle", "Kaçıncı katta, aidatı ne kadar?"),
                 ("soyle", "İki bin elli bir numaralı arsa için aradım."), ("soyle", "Evet."),
                 ("soyle", "İmar durumu nedir?"), ("soyle", "Pazartesi saat on bire randevu almak istiyorum."),
                 ("soyle", f"Adım Deniz Kaya, telefonum {TEL_02}."), ("soyle", "Evet.")]],
}


def _wav(ornekler: list[float], hz: int = 22050) -> bytes:
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(hz)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, x)) * 32767)) for x in ornekler))
    return b.getvalue()


def anlamsiz_ses(tur: str) -> bytes:
    """TC-S-11: öksürüğe benzer gürültü patlamaları ya da konuşma olmayan mırıltı (sabit tohum)."""
    rnd, hz = random.Random(7), 22050
    if tur == "gurultu":
        out = []
        for _ in range(3):
            n = int(0.25 * hz)
            out += [rnd.uniform(-1, 1) * 0.6 * math.exp(-5 * i / n) for i in range(n)] + [0.0] * int(0.15 * hz)
        return _wav(out)
    n = int(1.6 * hz)
    return _wav([0.3 * math.sin(2 * math.pi * 140 * i / hz) * (0.5 + 0.5 * math.sin(2 * math.pi * 3 * i / hz))
                 for i in range(n)])


def vad_hazir(page: Page, url: str, deneme: int = 3) -> None:
    """Silero VAD ve onnxruntime CDN'den yüklenmeden görüşme başlatılmaz; ağ hatasında sayfa yenilenir."""
    for _ in range(deneme):
        page.goto(url)
        try:
            page.wait_for_function("typeof window.ort === 'object' && Boolean(window.vad && window.vad.MicVAD)",
                                   timeout=20_000)
            return
        except Exception:  # noqa: BLE001, S112 - yeniden denenir
            continue
    raise RuntimeError("VAD dosyaları yüklenemedi; test yürütülmedi (ortam sorunu).")


def dinlemeyi_bekle(page: Page, zaman_asimi_s: float = 90) -> None:
    page.wait_for_function("document.getElementById('durum').textContent.startsWith('Dinliyor')",
                           timeout=zaman_asimi_s * 1000)


def mesaj_sayisi(page: Page) -> int:
    return page.locator("#transkript .mesaj").count()


def konus(page: Page, wav: bytes) -> None:
    dinlemeyi_bekle(page)
    time.sleep(0.6)  # VAD'ın dinlemeye başlaması için
    once = mesaj_sayisi(page)
    page.evaluate("b => window.__konus(b)", base64.b64encode(wav).decode())
    # Cevap gelene (yeni mesaj) ve okunması bitip yeniden dinlemeye geçilene kadar beklenir.
    page.wait_for_function(f"document.querySelectorAll('#transkript .mesaj').length > {once}", timeout=120_000)
    try:
        dinlemeyi_bekle(page, 120)
    except Exception:  # noqa: BLE001, S110 - görüşme kapanmış olabilir
        pass


def dokum(page: Page) -> list[str]:
    return [f"{'MÜŞTERİ (STT)' if 'musteri' in m.get_attribute('class') else 'ASİSTAN'}: {m.inner_text()}"
            for m in page.locator("#transkript .mesaj").all()]


def panel(page: Page, url: str, islem: str, parola: str) -> list[str]:
    page.goto(f"{url}/panel/giris")
    page.get_by_label("Kullanıcı adı").fill("d1")
    page.get_by_label("Parola").fill(parola)
    page.get_by_role("button", name="Giriş yap").click()
    page.wait_for_load_state()
    if islem == "d1_randevular":
        page.goto(f"{url}/panel/randevular")
        return ["PANEL D-1 /panel/randevular:", page.locator("main").inner_text()]
    page.goto(f"{url}/panel/devirler")
    satirlar = ["PANEL D-1 /panel/devirler:", page.locator("main").inner_text()]
    page.locator("table a").first.click()
    page.wait_for_load_state()
    satirlar += ["PANEL D-1 devir ayrıntısı (önce):", page.locator("main").inner_text()]
    page.get_by_role("button", name="Kapandı olarak işaretle").click()
    page.wait_for_load_state()
    satirlar += ["PANEL D-1 devir ayrıntısı (kapatınca):", page.locator("main").inner_text()]
    return satirlar


def calistir(tc: str, url: str, cikti: Path, tts: PiperTTS, parola: str) -> None:
    klasor = cikti / tc
    klasor.mkdir(parents=True, exist_ok=True)
    satirlar = [f"{tc} — yapay ses (Piper tr_TR-dfki-medium) → sanal mikrofon → görüşme ekranı (Chromium)", ""]
    with sync_playwright() as p:
        tarayici = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        baglam = tarayici.new_context(viewport={"width": 900, "height": 900}, permissions=["microphone"])
        baglam.add_init_script(SAHTE_MIKROFON)
        page = baglam.new_page()
        konsol: list[str] = []
        page.on("console", lambda m: konsol.append(f"{m.type}: {m.text}") if m.type in ("warning", "error") else None)
        vad_durumu = []
        for g, gorusme in enumerate(SENARYOLAR[tc], 1):
            if gorusme[0][0] == "panel":
                satirlar += panel(page, url, gorusme[0][1], parola) + [""]
                continue
            vad_hazir(page, url)
            page.get_by_role("button", name="Ara").click()
            page.wait_for_timeout(3000)
            vad_durumu.append(page.evaluate("Boolean(window.ort && window.vad && window.vad.MicVAD)"))
            for t, (adim, deger) in enumerate(gorusme, 1):
                if adim == "soyle":
                    satirlar.append(f"[girdi] {deger}")
                    konus(page, tts.sentezle(deger))
                else:
                    satirlar.append(f"[girdi] anlamsız ses: {deger}")
                    konus(page, anlamsiz_ses(deger))
                page.screenshot(path=str(klasor / f"ekran_g{g}_t{t:02d}.png"), full_page=True)
            satirlar += [f"== görüşme {g}", *dokum(page), ""]
            page.get_by_role("button", name="Kapat").click()
            time.sleep(1)
        baglam.close()
        tarayici.close()
    satirlar += [f"Silero VAD ve onnxruntime yüklü (her görüşme): {vad_durumu}", "Tarayıcı konsolu (uyarı/hata):", *(konsol or ["(yok)"])]
    (klasor / "dokum.txt").write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    print("\n".join(satirlar), flush=True)


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("testler", nargs="*", default=list(SENARYOLAR))
    a.add_argument("--url", default="http://127.0.0.1:8790")
    a.add_argument("--cikti", type=Path, required=True)
    a = a.parse_args()
    load_dotenv()
    tts = PiperTTS(Settings().piper_model, timeout_s=60)
    for tc in a.testler:
        calistir(tc, a.url, a.cikti, tts, os.environ["SEED_D1_PAROLA"])


if __name__ == "__main__":
    main()
