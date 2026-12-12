// EmlakAsistan görüşme ekranı (FR-01, FR-15, NFR-07).
// Sessizlik algılama: @ricky0123/vad-web (Silero VAD). Yüklenemezse Web Audio enerji eşiği yedeği kullanılır.
"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const HZ = 16000, MAX_SN = 60, SESSIZLIK_MS = 1200, ENERJI_ESIGI = 0.02;
  let gorusmeId = null, akis = null, vad = null, yedek = null, mesgul = false, acik = false;

  function durum(metin, sinif) { const d = $("durum"); d.textContent = metin; d.className = "durum " + (sinif || ""); }
  function yaz(konusan, metin) {
    if (!metin) return;
    const p = document.createElement("div"); p.className = "mesaj " + konusan;
    const s = document.createElement("span"); s.textContent = metin; p.appendChild(s);
    $("transkript").appendChild(p); $("transkript").scrollTop = $("transkript").scrollHeight;
  }
  function kartlar(liste) {
    for (const k of liste || []) {
      if (document.querySelector(`[data-ilan="${k.ilan_no}"]`)) continue;
      const d = document.createElement("div"); d.className = "kart"; d.dataset.ilan = k.ilan_no;
      const b = document.createElement("b"); b.textContent = `İlan ${k.ilan_no}`; d.appendChild(b);
      d.appendChild(document.createTextNode(`${k.tur}, ${k.semt}, ${k.fiyat}`));
      $("kartlar").appendChild(d);
    }
  }

  function wav(ornekler) {
    const buf = new ArrayBuffer(44 + ornekler.length * 2), v = new DataView(buf);
    const str = (o, s) => [...s].forEach((c, i) => v.setUint8(o + i, c.charCodeAt(0)));
    str(0, "RIFF"); v.setUint32(4, 36 + ornekler.length * 2, true); str(8, "WAVEfmt ");
    v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
    v.setUint32(24, HZ, true); v.setUint32(28, HZ * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true);
    str(36, "data"); v.setUint32(40, ornekler.length * 2, true);
    ornekler.forEach((x, i) => v.setInt16(44 + i * 2, Math.max(-1, Math.min(1, x)) * 0x7fff, true));
    return new Blob([buf], { type: "audio/wav" });
  }

  function oku(cevap, sesB64) {
    return new Promise((bitti) => {
      if ($("ses-kapali").checked) return bitti();
      durum("Konuşuyor…", "konusuyor");
      if (sesB64) {
        const a = new Audio("data:audio/wav;base64," + sesB64);
        a.onended = a.onerror = () => bitti(); a.play().catch(() => bitti());
      } else if ("speechSynthesis" in window) {  // NFR-07: sunucu sesi yoksa tarayıcı sesi; o da yoksa yalnız yazı
        const u = new SpeechSynthesisUtterance(cevap); u.lang = "tr-TR"; u.onend = u.onerror = () => bitti();
        speechSynthesis.speak(u);
      } else bitti();
    });
  }

  async function isle(yanit) {
    let veri;
    try { veri = await yanit.json(); } catch { veri = {}; }
    if (!yanit.ok) {
      // 422: kısa/uzun/bozuk kayıt (Y-15) — müşteriye tekrar söylemesi söylenir
      const m = yanit.status === 422 ? "Sizi duyamadım, tekrar söyler misiniz?" : (veri.mesaj || "Bir sorun oluştu.");
      yaz("asistan", m); await oku(m, null); return;
    }
    if (veri.taninan) yaz("musteri", veri.taninan);
    kartlar(veri.kartlar); yaz("asistan", veri.cevap);
    await oku(veri.cevap, veri.ses);
    if (veri.durum === "Bitti" || veri.durum === "Kapandı") bitir(false);
  }

  async function gonder(ornekler) {
    if (!acik || mesgul) return;
    mesgul = true; dinlemeyiDurdur(); durum("Düşünüyor…", "dusunuyor");
    const form = new FormData(); form.append("ses", wav(ornekler), "tur.wav");
    try { await isle(await fetch(`/api/gorusme/${gorusmeId}/ses`, { method: "POST", body: form })); }
    catch { const m = "Bağlantı sorunu oluştu, tekrar dener misiniz?"; yaz("asistan", m); }
    mesgul = false; if (acik) dinle();
  }

  async function dinle() {
    durum("Dinliyor…", "dinliyor");
    if (vad) return vad.start();
    if (window.vad && window.vad.MicVAD) {
      try {
        vad = await window.vad.MicVAD.new({
          stream: akis, positiveSpeechThreshold: 0.6, redemptionFrames: 10,
          baseAssetPath: "https://cdn.jsdelivr.net/npm/@ricky0123/vad-web@0.0.24/dist/",
          onnxWASMBasePath: "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.22.0/dist/",
          onSpeechEnd: (ornekler) => gonder(ornekler),
        });
        return vad.start();
      } catch (e) { console.warn("VAD yüklenemedi, enerji eşiği kullanılacak", e); vad = null; }
    }
    enerjiIleDinle();
  }

  function enerjiIleDinle() {
    if (!yedek) {
      const ctx = new AudioContext({ sampleRate: HZ });
      const kaynak = ctx.createMediaStreamSource(akis), islemci = ctx.createScriptProcessor(4096, 1, 1);
      yedek = { ctx, islemci, kayit: [], konusuyor: false, sessizBas: 0, aktif: false };
      islemci.onaudioprocess = (e) => {
        if (!yedek.aktif) return;
        const x = e.inputBuffer.getChannelData(0);
        const rms = Math.sqrt(x.reduce((t, v) => t + v * v, 0) / x.length), simdi = performance.now();
        if (rms > ENERJI_ESIGI) { yedek.konusuyor = true; yedek.sessizBas = simdi; }
        if (yedek.konusuyor) yedek.kayit.push(...x);
        const sure = yedek.kayit.length / HZ;
        if (yedek.konusuyor && (simdi - yedek.sessizBas > SESSIZLIK_MS || sure > MAX_SN + 0.5)) {
          const ornekler = yedek.kayit; yedek.kayit = []; yedek.konusuyor = false; gonder(ornekler);
        }
      };
      kaynak.connect(islemci); islemci.connect(ctx.destination);
    }
    yedek.aktif = true;
  }

  function dinlemeyiDurdur() { if (vad) vad.pause(); if (yedek) yedek.aktif = false; }

  async function ara() {
    $("izin-mesaji").hidden = true;
    try { akis = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true } }); }
    catch { $("izin-mesaji").hidden = false; durum("Mikrofon izni yok"); return; }  // FR-15, AC-09.3
    $("ara").disabled = true; $("kapat").disabled = false; $("transkript").innerHTML = ""; $("kartlar").innerHTML = "";
    durum("Bağlanıyor…", "dusunuyor");
    const yanit = await fetch("/api/gorusme", { method: "POST" });
    const veri = await yanit.json(); gorusmeId = veri.gorusme_id; acik = true;
    yaz("asistan", veri.cevap); await oku(veri.cevap, veri.ses);
    if (acik) dinle();
  }

  function bitir(sunucuya = true) {
    acik = false; dinlemeyiDurdur();
    if (sunucuya && gorusmeId) fetch(`/api/gorusme/${gorusmeId}/kapat`, { method: "POST" });
    if (akis) akis.getTracks().forEach((t) => t.stop());
    if (vad) { vad.destroy(); vad = null; }
    if (yedek) { yedek.ctx.close(); yedek = null; }
    $("ara").disabled = false; $("kapat").disabled = true; durum("Görüşme bitti");
  }

  async function yazili(e) {
    e.preventDefault();
    const metin = $("yazili-metin").value.trim(); if (!metin || !gorusmeId || !acik || mesgul) return;
    $("yazili-metin").value = ""; yaz("musteri", metin); mesgul = true; dinlemeyiDurdur(); durum("Düşünüyor…", "dusunuyor");
    await isle(await fetch(`/api/gorusme/${gorusmeId}/metin`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ metin }) }));
    mesgul = false; if (acik) dinle();
  }

  document.addEventListener("DOMContentLoaded", () => {
    $("ara").addEventListener("click", ara);
    $("kapat").addEventListener("click", () => bitir(true));
    $("yazili-form").addEventListener("submit", yazili);
  });
})();
