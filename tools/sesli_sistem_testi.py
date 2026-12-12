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
import os
import re
import time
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

# Telefonlar: (sözlü okunuş, rakamlar). Rakamlar, asistan numarayı yeniden isterse tek tek okunur.
TEL_11 = ("sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, on bir", "05550000011")
TEL_12 = ("sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, on iki", "05550000012")
TEL_D2 = ("sıfır beş yüz otuz iki, yüz on bir, on bir, on bir", "05321111111")
TEL_01 = ("sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, sıfır bir", "05550000001")
TEL_02 = ("sıfır beş yüz elli beş, sıfır sıfır sıfır, sıfır sıfır, sıfır iki", "05550000002")

# Asistanın soruları (şablon metinleri, v1.0 ve v1.1'de aynı)
ILAN_ONAYI = r"bu mu\?"
RANDEVU_TEKRARI = r"Kontrol ediyorum"
IPTAL_ONAYI = r"iptal ediyorum, onaylıyor"
TASIMA_ONAYI = r"taşıyorum, onaylıyor"

# Her senaryo bir veya daha çok görüşmedir. Adımlar:
#   ("soyle", metin)            müşteri cümlesi
#   ("cevap", metin, desen)     asistanın son sorusu `desen`e uyunca söylenir (uymuyorsa önce uyarlama yapılır)
#   ("ses", "mirilti")          anlamsız ses   |   ("panel", işlem)
# Uyarlama (bir test yürütücüsünün yapacağı gibi; dökümde [uyarlama] ile işaretli): asistan anlayamadığını
# söylerse cümle daha açık tekrarlanır; telefonu yeniden isterse rakamlar tek tek okunur; senaryoda beklenmeyen bir
# teyit sorusu ("…, doğru mu?") gelirse "Evet, doğru." denir.
# "yarın" yerine "Pazartesi": testler 12.12.2026 Cumartesi akşamı yürütüldü; Pazar günü müsait aralık yok.
SENARYOLAR = {
    "TC-S-01": [{"adimlar": [("soyle", "1024 numaralı ilan için aradım.")]}],
    "TC-S-02": [{"adimlar": [("soyle", "Çünür'deki üç artı bir daireyi soracaktım."),
                             ("soyle", "Pazartesi saat on dörtte gelebilir miyim?")]}],
    "TC-S-03": [{"tel": TEL_01, "adimlar": [
        ("soyle", "1024 numaralı ilan için aradım."), ("cevap", "Evet, o ilan.", ILAN_ONAYI),
        ("soyle", "Pazartesi saat on dörtte gelebilir miyim?"),
        ("soyle", f"Adım Deniz Kaya, telefonum {TEL_01[0]}."),
        ("cevap", "Hayır, yanlış.", RANDEVU_TEKRARI),
        ("soyle", f"Adım Deniz Kaya, telefonum {TEL_01[0]}."),
        ("cevap", "Evet, doğru.", RANDEVU_TEKRARI)]},
        {"panel": "d1_randevular"}],
    "TC-S-04": [{"adimlar": [("soyle", "1030 numaralı ilan için randevu almak istiyorum."),
                             ("soyle", "Dokuz bin dokuz yüz doksan dokuz numaralı ilan için aradım."),
                             ("soyle", "Merkez'de üç artı bir kiralık daire arıyorum, en fazla yirmi bin lira.")]}],
    "TC-S-05": [{"tel": TEL_11, "adimlar": [("soyle", "Randevumu iptal etmek istiyorum."),
                                            ("soyle", f"Telefonum {TEL_11[0]}."),
                                            ("cevap", "Evet, iptal edin.", IPTAL_ONAYI)]},
                {"tel": TEL_12, "adimlar": [("soyle", "Randevumu iptal etmek istiyorum."),
                                            ("soyle", f"Telefonum {TEL_12[0]}."),
                                            ("cevap", "Evet, iptal edin.", IPTAL_ONAYI)]},
                {"tel": TEL_D2, "adimlar": [("soyle", "Randevumu başka bir saate taşımak istiyorum."),
                                            ("soyle", f"Telefonum {TEL_D2[0]}."),
                                            ("soyle", "Pazartesi saat on bire taşıyabilir misiniz?"),
                                            ("cevap", "Evet, onaylıyorum.", TASIMA_ONAYI)]}],
    "TC-S-06": [{"adimlar": [("soyle", "1024 numaralı ilan için aradım."), ("cevap", "Evet, o ilan.", ILAN_ONAYI),
                             ("soyle", "Fiyatta indirim olur mu?"),
                             ("soyle", "Peki ne kadar indirim yaparsınız?")]},
                {"panel": "d1_devir_kapat"}],
    "TC-S-11": [{"adimlar": [("ses", "mirilti"), ("ses", "mirilti2")]}],
    "TC-S-12": [{"tel": TEL_02, "adimlar": [
        ("soyle", "1024 numaralı ilan için aradım."), ("cevap", "Evet, o ilan.", ILAN_ONAYI),
        ("soyle", "Kaçıncı katta, aidatı ne kadar?"),
        ("soyle", "İki bin elli bir numaralı arsa için aradım."), ("cevap", "Evet, o ilan.", ILAN_ONAYI),
        ("soyle", "İmar durumu nedir?"), ("soyle", "Pazartesi saat on bire randevu almak istiyorum."),
        ("soyle", f"Adım Deniz Kaya, telefonum {TEL_02[0]}."), ("cevap", "Evet, doğru.", RANDEVU_TEKRARI)]}],
}
MIRILTI = {"mirilti": "Hımm. Iıı, şey, mmm.", "mirilti2": "Ehh, hmm, ıııh."}
RAKAM = ["sıfır", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
ANLASILMADI = r"anlayamadım|duyamadım|tekrar söyler misiniz"
TEL_ISTEGI = r"05 ile başlayan|11 haneli|telefon(unuzu| numaranızı) (yeniden|tekrar|tam)"
TEYIT = r"doğru mu\?|onaylıyor musunuz\?|'evet'"
UZUN = {"Evet.": "Evet, doğru.", "Hayır.": "Hayır, yanlış."}


def vad_hazir(page: Page, url: str, deneme: int = 3) -> None:
    """Silero VAD ve onnxruntime CDN'den yüklenmeden görüşme başlatılmaz; ağ hatasında sayfa yenilenir."""
    for _ in range(deneme):
        page.goto(url)
        try:
            page.wait_for_function("typeof window.ort === 'object' && Boolean(window.vad && window.vad.MicVAD)",
                                   timeout=20_000)
            # MicVAD model ve wasm dosyalarını "Ara"dan sonra indirir; ağ hatasına karşı önceden önbelleğe alınır.
            if page.evaluate(ONBELLEK_JS):
                return
        except Exception:  # noqa: BLE001, S112 - yeniden denenir
            continue
    raise RuntimeError("VAD dosyaları yüklenemedi; test yürütülmedi (ortam sorunu).")


ONBELLEK_JS = """async () => {
  const urller = ["https://cdn.jsdelivr.net/npm/@ricky0123/vad-web@0.0.24/dist/silero_vad_legacy.onnx",
    "https://cdn.jsdelivr.net/npm/@ricky0123/vad-web@0.0.24/dist/vad.worklet.bundle.min.js",
    "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.22.0/dist/ort-wasm-simd-threaded.wasm",
    "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.22.0/dist/ort-wasm-simd-threaded.mjs"];
  for (const u of urller) {
    let tamam = false;
    for (let i = 0; i < 4 && !tamam; i++) { try { tamam = (await fetch(u)).ok; } catch { /* yeniden dene */ } }
    if (!tamam) return false;
  }
  return true;
}"""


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


def son_asistan(page: Page) -> str:
    m = page.locator("#transkript .mesaj.asistan")
    return m.last.inner_text() if m.count() else ""


def tek_tek(rakamlar: str) -> str:
    return "Telefonum " + " ".join(RAKAM[int(c)] for c in rakamlar) + "."


def uyarla(page: Page, son_soz: str, tel: tuple | None, teyit_de: bool) -> str | None:
    """Asistanın son cevabına göre bir test yürütücüsünün söyleyeceği cümle; gerek yoksa None."""
    soru = son_asistan(page)
    if re.search(ANLASILMADI, soru, re.IGNORECASE):
        return UZUN.get(son_soz, son_soz)
    if tel and re.search(TEL_ISTEGI, soru, re.IGNORECASE):
        return tek_tek(tel[1])
    if teyit_de and re.search(TEYIT, soru, re.IGNORECASE):
        return "Evet, doğru."
    return None


def calistir(tc: str, url: str, cikti: Path, tts: PiperTTS, parola: str) -> None:
    klasor = cikti / tc
    klasor.mkdir(parents=True, exist_ok=True)
    satirlar = [f"{tc} — yapay ses (Piper tr_TR-dfki-medium) → sanal mikrofon → görüşme ekranı (Chromium)", ""]
    konsol: list[str] = []
    vad_durumu: list[bool] = []
    try:
        with sync_playwright() as p:
            tarayici = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
            baglam = tarayici.new_context(viewport={"width": 900, "height": 900}, permissions=["microphone"])
            baglam.add_init_script(SAHTE_MIKROFON)
            page = baglam.new_page()
            page.on("console", lambda m: konsol.append(f"{m.type}: {m.text}")
                    if m.type in ("warning", "error") else None)
            ekran = 0
            for g, gorusme in enumerate(SENARYOLAR[tc], 1):
                if "panel" in gorusme:
                    satirlar.extend([*panel(page, url, gorusme["panel"], parola), ""])
                    continue
                vad_hazir(page, url)
                konsol_once = len(konsol)
                page.get_by_role("button", name="Ara").click()
                tel, adimlar, son_soz = gorusme.get("tel"), gorusme["adimlar"], ""

                def soyle(metin: str, etiket: str = "girdi") -> None:
                    nonlocal ekran, son_soz
                    satirlar.append(f"[{etiket}] {metin}")
                    konus(page, tts.sentezle(metin))
                    son_soz = metin
                    ekran += 1
                    page.screenshot(path=str(klasor / f"ekran_{ekran:02d}.png"), full_page=True)

                for i, adim in enumerate(adimlar):
                    if adim[0] == "cevap":
                        # Beklenen soru gelene kadar (en çok 3 kez) yürütücü gibi uyarlanır.
                        for _ in range(3):
                            if re.search(adim[2], son_asistan(page)):
                                break
                            ek = uyarla(page, son_soz, tel, teyit_de=True)
                            if ek is None:
                                break
                            soyle(ek, "uyarlama")
                        soyle(adim[1])
                    elif adim[0] == "ses":
                        soyle(MIRILTI[adim[1]], "anlamsız ses")
                        continue  # TC-S-11: tekrar isteği beklenen sonuçtur, uyarlanmaz
                    else:
                        soyle(adim[1])
                    sonraki_cevap = i + 1 < len(adimlar) and adimlar[i + 1][0] == "cevap"
                    for _ in range(2):
                        ek = uyarla(page, son_soz, tel, teyit_de=not sonraki_cevap)
                        if ek is None:
                            break
                        soyle(ek, "uyarlama")
                vad_durumu.append(not any("VAD yüklenemedi" in k for k in konsol[konsol_once:]))
                satirlar.extend([f"== görüşme {g}", *dokum(page), ""])
                page.get_by_role("button", name="Kapat").click()
                time.sleep(1)
            baglam.close()
            tarayici.close()
    except Exception as e:  # noqa: BLE001 - yarım kalan test de kaydedilir
        satirlar.extend(["", f"TEST YARIDA KALDI: {type(e).__name__}: {str(e).splitlines()[0]}"])
    finally:
        satirlar.extend([f"Silero VAD kullanıldı (her görüşme; False = yedek enerji eşiğine düştü): {vad_durumu}",
                     "Tarayıcı konsolu (uyarı/hata):", *(konsol or ["(yok)"])])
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
