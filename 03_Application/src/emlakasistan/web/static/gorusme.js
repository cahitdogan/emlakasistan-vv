// EmlakAsistan görüşme ekranı (FR-01, FR-15, NFR-07).
// Sessizlik algılama: @ricky0123/vad-web (Silero VAD). Yüklenemezse Web Audio enerji eşiği yedeği kullanılır.
"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const HZ = 16000, MAX_SN = 60, SESSIZLIK_MS = 1200, ENERJI_ESIGI = 0.02;
  let gorusmeId = null, akis = null, vad = null, yedek = null, mesgul = false, acik = false, micKapali = false;

  function durum(metin, sinif) { const d = $("durum"); d.textContent = metin; d.className = "durum " + (sinif || ""); }
  // ---- Ses ayarları: tarayıcıda saklanır, panelden değişir
  const VARSAYILAN = { zeka: "groq", dusunme: true, ses: "", hiz: 1, duzey: 100, kapali: false, kesme: "normal", bekleme: 8, mikrofon: "" };
  const KESME = { kolay: [0.75, 2], normal: [0.85, 3], zor: [0.93, 5], kapali: [2, 1] };  // [eşik, art arda çerçeve (96 ms)]
  let ayar = { ...VARSAYILAN };
  try { ayar = { ...ayar, ...JSON.parse(localStorage.getItem("ea-ses") || "{}") }; } catch { /* bozuk kayıt: varsayılan */ }
  if (ayar.zeka !== "gemini") ayar.zeka = "groq";
  if (!KESME[ayar.kesme]) ayar.kesme = VARSAYILAN.kesme;
  const sesSorgusu = () => `ses=${encodeURIComponent(ayar.ses)}&hiz=${ayar.hiz}`;

  // ---- İlan sahnesi ve kanıt işaretleri
  const ilanlar = new Map();
  let sahnedeki = null, izleme = null;

  function oge(ad, sinif, metin) { const e = document.createElement(ad); if (sinif) e.className = sinif; if (metin) e.textContent = metin; return e; }
  function deger(etiket, alan, metin) { const e = oge(etiket, ""), s = oge("span", "isaret", metin); s.dataset.alan = alan; e.appendChild(s); return e; }

  function yaz(konusan, metin, kanit) {
    if (!metin) return;
    const p = oge("p", "mesaj " + konusan); p.append(oge("b", "", konusan === "asistan" ? "Asistan:" : "Siz:"), " ");
    let son = 0;
    for (const k of kanit || []) {
      if (k.bas < son) continue;
      p.appendChild(document.createTextNode(metin.slice(son, k.bas)));
      const m = oge("mark", "isaret", metin.slice(k.bas, k.son)); m.dataset.sira = kanit.indexOf(k); p.appendChild(m); son = k.son;
    }
    p.appendChild(document.createTextNode(metin.slice(son)));
    $("transkript").appendChild(p); $("transkript").scrollTop = $("transkript").scrollHeight;
  }

  function sahne(no) {
    const k = ilanlar.get(no); if (!k || sahnedeki === no) return;
    sahnedeki = no; $("sesli").dataset.islem = k.islem;
    const kunye = $("kunye"); kunye.replaceChildren(); kunye.hidden = false; $("davet").hidden = true;
    const baslik = oge("p", "baslik", `${k.islem === "kiralık" ? "Kiralık" : "Satılık"} ${k.tur}, `);
    baslik.appendChild(deger("span", "semt", k.semt)); kunye.appendChild(baslik);
    const no_ = oge("p", "no", "İlan "); no_.appendChild(deger("span", "ilan_no", String(no))); kunye.appendChild(no_);
    const fiyat = deger("p", "fiyat", k.fiyat); fiyat.className = "fiyat";
    if (k.islem === "kiralık") fiyat.appendChild(oge("small", "", "aylık"));
    kunye.appendChild(fiyat);
    const dl = oge("dl", "ozellikler"); kunye.appendChild(dl);
    for (const o of k.ozellikler) {
      const d = oge("div"); d.hidden = !o.temel && !k.acilan.has(o.alan); d.dataset.ozellik = o.alan;
      d.append(oge("dt", "", o.etiket), deger("dd", o.alan, o.deger)); dl.appendChild(d);
    }
    const foto = $("foto");
    $("fotosuz").hidden = !!k.foto; $("fotosuz").textContent = k.foto ? "" : `${k.semt}, ${k.tur}`;
    if (k.foto && !foto.src.endsWith(k.foto)) {
      const yeni = new Image(); foto.classList.add("degisiyor");
      yeni.onload = yeni.onerror = () => { if (sahnedeki !== no) return; foto.src = k.foto; foto.classList.remove("degisiyor"); };
      yeni.src = k.foto; foto.alt = `${k.semt}'de ${k.islem} ${k.tur}, temsili görsel`;
    }
    for (const b of $("kartlar").children) b.setAttribute("aria-current", String(Number(b.dataset.ilan) === no));
  }

  function kartlar(liste) {
    for (const k of liste || []) {
      k.acilan = (ilanlar.get(k.ilan_no) || {}).acilan || new Set();
      ilanlar.set(k.ilan_no, k);
      if (k.foto) new Image().src = k.foto;
      const eski = document.querySelector(`#kartlar [data-ilan="${k.ilan_no}"]`); if (eski) eski.remove();
      const b = oge("button", "kart"); b.type = "button"; b.dataset.ilan = k.ilan_no;
      const r = k.foto ? oge("img") : oge("span", "bos"); if (k.foto) { r.src = k.foto; r.alt = ""; }
      b.append(r, `İlan ${k.ilan_no}`); b.addEventListener("click", () => sahne(k.ilan_no)); $("kartlar").appendChild(b);
    }
    while ($("kartlar").children.length > 3) $("kartlar").firstElementChild.remove();
    if (liste && liste.length) { if (sahnedeki === liste[0].ilan_no) sahnedeki = null; sahne(liste[0].ilan_no); }
  }

  function kanitCiz(k, i) {
    sahne(k.ilan);
    const kart = ilanlar.get(k.ilan); if (kart) kart.acilan.add(k.alan);
    const kutu = document.querySelector(`#kunye [data-ozellik="${k.alan}"]`); if (kutu) kutu.hidden = false;
    for (const e of document.querySelectorAll(`#kunye [data-alan="${k.alan}"], #transkript .mesaj:last-child [data-sira="${i}"]`)) {
      void e.offsetWidth; e.classList.add("cizili");  // yeni açılan alanda da soldan sağa çizilsin
    }
  }
  function kanitBaslat(veri) {
    clearInterval(izleme); izleme = null;
    for (const e of document.querySelectorAll(".cizili")) e.classList.remove("cizili");
    return { liste: veri.kanit || [], boy: veri.okunus_boyu || 1, sira: 0 };
  }
  function kanitIlerle(is, oran) { while (is.sira < is.liste.length && is.liste[is.sira].oran <= oran) { kanitCiz(is.liste[is.sira], is.sira); is.sira++; } }
  let kanitIsi = { liste: [], boy: 1, sira: 0 };
  const HARF_SN = 12;  // ses bitmeden toplam süre bilinmez; okunuşun saniyedeki harf sayısından kestirilir
  function kanitIzle(ses) {
    clearInterval(izleme); const is = kanitIsi, bas = performance.now();
    izleme = setInterval(() => {
      if (calan !== ses) { clearInterval(izleme); return; }
      const sn = ses instanceof Audio ? ses.currentTime : (performance.now() - bas) / 1000;
      const sure = Number.isFinite(ses.duration) && ses.duration < 3600 ? ses.duration : is.boy / (HARF_SN * ayar.hiz);
      kanitIlerle(is, (sn + 0.15) / sure);
    }, 80);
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

  // Yedek ses: yerel Ses Stüdyo (Gemini TTS, 127.0.0.1:8765). Bağlıysa cevaplar oradan seslendirilir;
  // hata olursa mevcut yola (sunucu sesi → tarayıcı sesi) düşülür.
  const STUDYO = "http://127.0.0.1:8765", STUDYO_SES = "Kore";
  let studyoBagli = false;
  function studyoGoster(metin, bagli) {
    $("studyo-durum").textContent = metin;
    $("studyo").textContent = bagli ? "Ses Stüdyo bağlantısını kes" : "Ses Stüdyo'ya bağlan";
    $("studyo").setAttribute("aria-pressed", String(bagli));
  }
  async function studyoBaglan() {
    if (studyoBagli) { studyoBagli = false; return studyoGoster("Yedek ses kapalı", false); }
    studyoGoster("Bağlanıyor…", false);
    try {
      const r = await fetch(`${STUDYO}/api/sesler?limit=1`);
      if (!r.ok) throw new Error(r.status);
      studyoBagli = true; studyoGoster(`Bağlı · Gemini TTS, ses: ${STUDYO_SES}`, true);
    } catch { studyoGoster("Ses Stüdyo açık değil (baslat.bat)", false); }
  }
  async function studyoUrl(cevap) {
    const r = await fetch(`${STUDYO}/api/tts`, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ metin: cevap, ses: STUDYO_SES }) });
    if (!r.ok) throw new Error(r.status);
    return STUDYO + (await r.json()).url;
  }

  // ---- Konuşma: `calan` o an okunan ses, `kesilen` müşteri araya girince duraklatılan ses
  let calan = null, kesilen = null, okumaNo = 0;

  // Tarayıcı, boyu bilinmeyen sesi saniyelerce biriktirip sonra çalıyor. Parçalar geldikçe oynatıcıya elle verilir.
  function akanSes(url) {
    const ses = new Audio();
    if (!window.MediaSource || !MediaSource.isTypeSupported("audio/mpeg")) { ses.src = url; return ses; }
    const kaynak = new MediaSource(), adres = URL.createObjectURL(kaynak); ses.src = adres;
    kaynak.addEventListener("sourceopen", async () => {
      URL.revokeObjectURL(adres);
      try {
        const y = await fetch(url); if (!y.ok) throw new Error(`ses ${y.status}`);
        if (!y.headers.get("content-type").startsWith("audio/mpeg")) {
          ses.src = URL.createObjectURL(await y.blob()); await ses.play(); return;
        }
        const tampon = kaynak.addSourceBuffer("audio/mpeg"), okuyucu = y.body.getReader();
        for (let p = await okuyucu.read(); !p.done; p = await okuyucu.read()) {
          await new Promise((tamam, hata) => { tampon.onupdateend = tamam; tampon.onerror = hata; tampon.appendBuffer(p.value); });
        }
        kaynak.endOfStream();
      } catch (e) { console.warn("Ses akışı:", e); if (kaynak.readyState === "open") kaynak.endOfStream("network"); }
    }, { once: true });
    return ses;
  }

  // ---- Düşünme sesleri: cevap gecikirse "bir saniye" gibi kısa bir söz. Görüşme başında indirilir, baştaki ve
  // sondaki sessizlik ölçülüp atlanır; cevap hazır olunca söz bitmeden kesilmez.
  const DUSUNME_MS = 500, DUSUNME_UZUN_MS = 4500;
  let dusunmeler = [], dusunmeAnahtari = "", dusunen = null, dusunmeSaatleri = [], sonDusunme = -1, dusunmeyeDenk = false;
  async function dusunmeleriYukle() {
    if (!ayar.dusunme || ayar.kapali || !dusunmeSayisi || dusunmeAnahtari === sesSorgusu()) return;
    const anahtar = dusunmeAnahtari = sesSorgusu(), liste = []; dusunmeler = liste;
    const ctx = new OfflineAudioContext(1, 1, 44100);
    for (let i = 0; i < dusunmeSayisi && dusunmeAnahtari === anahtar; i++) {
      try {
        const y = await fetch(`/api/dusunme-sesi/${i}?${anahtar}`); if (!y.ok) continue;
        const veri = await y.blob(), t = await ctx.decodeAudioData(await veri.arrayBuffer()), x = t.getChannelData(0);
        let bas = 0, son = x.length - 1; while (bas < son && Math.abs(x[bas]) < 0.01) bas++; while (son > bas && Math.abs(x[son]) < 0.01) son--;
        liste[i] = { url: URL.createObjectURL(veri), bas: Math.max(0, bas / t.sampleRate - 0.03), son: son / t.sampleRate + 0.08 };
      } catch (e) { console.warn("Düşünme sesi", i, e); }
    }
  }
  function dusunmeSoyle(i) {
    const d = dusunmeler[i]; if (!d || !acik || !mesgul || calan || dusunen || konusan || ayar.kapali || !ayar.dusunme) return;
    const s = new Audio(d.url); let bitir; s.currentTime = d.bas; s.volume = ayar.duzey / 100;
    dusunen = { ses: s, bitti: new Promise((r) => { bitir = r; }), dur() { s.pause(); clearTimeout(this.saat); if (dusunen === this) dusunen = null; bitir(); } };
    const bu = dusunen; bu.saat = setTimeout(() => bu.dur(), 4000);  // çalma hiç başlamazsa cevap bekletilmez
    s.onplaying = () => { clearTimeout(bu.saat); bu.saat = setTimeout(() => bu.dur(), (d.son - d.bas) * 1000); };
    s.onerror = () => bu.dur(); s.play().catch(() => bu.dur());
  }
  function dusunmeBaslat() {
    dusunmeBitir();
    const kisa = dusunmeler.slice(0, -1).map((d, i) => d && i !== sonDusunme ? i : -1).filter((i) => i >= 0);
    if (!kisa.length) return;
    const i = kisa[Math.floor(Math.random() * kisa.length)];
    dusunmeSaatleri = [setTimeout(() => { sonDusunme = i; dusunmeSoyle(i); }, DUSUNME_MS), setTimeout(() => dusunmeSoyle(dusunmeSayisi - 1), DUSUNME_UZUN_MS)];
  }
  function dusunmeBitir() { dusunmeSaatleri.forEach(clearTimeout); dusunmeSaatleri = []; }  // çalan söz tamamlanır
  function dusunmeKes() { dusunmeBitir(); if (dusunen) dusunen.dur(); }

  function cal(ses) {  // ses bitince, kesilince veya susturulunca true; çalınamazsa false
    return new Promise((bitti) => {
      const kapat = (sonuc) => { if (calan === ses) calan = null; bitti(sonuc); };
      ses.kapat = kapat; ses.onended = () => kapat(true); ses.onerror = () => kapat(false);
      calan = ses; $("sustur").disabled = false; if ("volume" in ses) ses.volume = ayar.duzey / 100;
      const basladi = () => { if (calan === ses) { durum("Konuşuyor", "konusuyor"); kanitIzle(ses); } };
      if (ses instanceof Audio) ses.onplaying = basladi; else if (dusunen) dusunen.bitti.then(basladi); else basladi();
      const baslat = () => Promise.resolve(ses.play()).catch((e) => { if (calan === ses && e.name !== "AbortError") kapat(false); });
      if (dusunen) dusunen.bitti.then(() => { if (calan === ses) baslat(); }); else baslat();
    });
  }

  function tarayiciSesi(metin) {  // NFR-07: sunucu sesi yoksa tarayıcı sesi; speechSynthesis'i Audio gibi sarar
    const u = new SpeechSynthesisUtterance(metin); u.lang = "tr-TR"; u.rate = ayar.hiz; u.volume = ayar.duzey / 100;
    const s = { play() { u.onend = () => s.onended(); u.onerror = () => s.onerror(); speechSynthesis.speak(u); },
      pause() { u.onend = u.onerror = null; speechSynthesis.cancel(); } };
    return s;
  }

  function sustur() {  // okumayı bitirir, sürdürülmez
    kesilen = null; okumaNo++; dusunmeKes();
    if (calan) { const s = calan; s.pause(); s.kapat(true); }
    $("sustur").disabled = true;
  }

  function sozKes() {  // müşteri araya girdi: duraklat, yanlış alarmsa sozuSurdur() kaldığı yerden devam eder
    dusunmeKes(); dusunmeyeDenk = false;
    const s = calan; if (!s) return;
    s.pause(); s.kapat(true);
    kesilen = s instanceof Audio ? s : null; durum("Dinliyor", "dinliyor");
  }

  async function sozuSurdur() {
    const s = kesilen; kesilen = null;
    if (s && acik && !ayar.kapali) await cal(s);
    dinle();
  }

  async function oku(cevap, sunucudan) {  // okuma sırasında kanıtlar çizilir; doğal bitişte kalan da çizilir
    const no = okumaNo + 1; await okuSesli(cevap, sunucudan);
    if (no === okumaNo && !kesilen) kanitIlerle(kanitIsi, 1);
  }
  async function okuSesli(cevap, sunucudan) {
    kesilen = null; const no = ++okumaNo;
    if (ayar.kapali || !cevap) return kanitIlerle(kanitIsi, 1);
    if (studyoBagli) {
      try { const url = await studyoUrl(cevap); if (no !== okumaNo) return; if (await cal(new Audio(url))) return; }
      catch { studyoGoster("Ses Stüdyo cevap vermedi, normal sese dönüldü", true); }
    }
    if (no !== okumaNo) return;
    if (sunucudan && await cal(akanSes(`/api/gorusme/${gorusmeId}/son-ses?n=${no}&${sesSorgusu()}`))) return;
    if (no === okumaNo && "speechSynthesis" in window) await cal(tarayiciSesi(cevap));
  }

  // ---- Turlar: asistan düşünürken söylenen söz `sirada` bekler, kaybolmaz
  // `konusan`: müşteri şu an konuşuyor; `okunmayan`: bu yüzden seslendirilmeyen cevap (yanlış alarmsa okunur)
  let sirada = null, kesmeli = false, konusan = false, okunmayan = null;

  async function isle(yanit) {
    let veri;
    try { veri = await yanit.json(); } catch { veri = {}; }
    if (veri.yok_say) mesgul = false;
    if (veri.yok_say) return okunmayan ? okunmayaniOku() : sozuSurdur();
    okunmayan = null; dusunmeBitir();
    // 422: kısa/uzun/bozuk kayıt (Y-15) — müşteriye tekrar söylemesi söylenir
    const cevap = yanit.ok ? veri.cevap
      : yanit.status === 422 ? "Sizi duyamadım, tekrar söyler misiniz?" : (veri.mesaj || "Bir sorun oluştu.");
    if (veri.taninan) yaz("musteri", veri.taninan);
    kanitIsi = kanitBaslat(veri); kartlar(veri.kartlar); yaz("asistan", cevap, veri.kanit);
    const bitti = veri.durum === "Bitti" || veri.durum === "Kapandı";
    mesgul = false;
    // Düşünürken gelen söz gürültü ya da yankı çıkarsa bu cevap yine okunur
    if (sirada && !bitti) { const s = sirada; sirada = null; okunmayan = [cevap, yanit.ok]; return gonder(s); }
    // Telefon söylerken rakam grupları arasında duraklanır; diğer cevaplarda daha çabuk karşılık verilir
    if (vad) vad.setOptions({ redemptionFrames: bekleme(cevap) });
    if (konusan && !bitti) { okunmayan = [cevap, yanit.ok]; return; }
    await oku(cevap, yanit.ok);
    if (bitti) bitir(false);
  }

  const bekleme = (cevap) => /telefon/i.test(cevap) ? Math.max(14, ayar.bekleme) : ayar.bekleme;

  async function okunmayaniOku() {
    const o = okunmayan; okunmayan = null;
    if (acik && !mesgul) { await oku(...o); dinle(); }
  }

  async function turGonder(yol, secenek, sozKesildi) {
    mesgul = true; durum("Düşünüyor", "dusunuyor");
    if (!sozKesildi) dusunmeBaslat();  // söz kesme yanlış alarm çıkabilir, o turda ses çıkarılmaz
    if (yedek) yedek.aktif = false;
    const no = gorusmeId;
    try {
      const yanit = await fetch(`/api/gorusme/${no}/${yol}?akis=1&zeka=${ayar.zeka}`, { method: "POST", ...secenek });
      if (!acik || no !== gorusmeId) return;
      await isle(yanit);
    } catch (e) { console.warn(e); yaz("asistan", "Bağlantı sorunu oluştu, tekrar dener misiniz?"); }
    finally { if (no === gorusmeId) { dusunmeBitir(); mesgul = false; dinle(); } }
  }

  function gonder(ornekler) {
    if (!acik || micKapali || calan) return;  // calan: söz kesecek kadar güçlü değildi, gürültü say
    if (mesgul) { sirada = sirada ? birlestir(sirada, ornekler) : ornekler; return; }
    const form = new FormData(); form.append("ses", wav(ornekler), "tur.wav"); const kesme = kesmeli || !!okunmayan; form.append("kesme", String(kesme));
    kesmeli = false;
    return turGonder("ses", { body: form }, kesme);
  }
  function birlestir(a, b) { const c = new Float32Array(a.length + b.length); c.set(a); c.set(b, a.length); return c; }

  // Ortamda başkalarıyla konuşurken asistan dinlemesin: düğme veya M tuşu
  function mikrofonDegistir() {
    if (!acik) return;
    micKapali = !micKapali; mikrofonGoster();
    if (micKapali) { dinlemeyiDurdur(); sirada = null; if (kesilen) return sozuSurdur(); }
    dinle();
  }
  function mikrofonGoster() {
    $("mikrofon").textContent = micKapali ? "Mikrofonu aç" : "Mikrofonu sustur";
    $("mikrofon").setAttribute("aria-pressed", String(micKapali)); $("mikrofon").disabled = !acik;
  }

  // Söz kesme: asistan konuşurken art arda birkaç çerçeve belirgin konuşma (KESME, ses ayarlarından)
  let ustUste = 0, artan = 0;
  async function vadKur() {
    if (!window.vad || !window.vad.MicVAD) return;
    const bu = akis;
    try {
      const v = await window.vad.MicVAD.new({
        stream: akis, positiveSpeechThreshold: 0.6, redemptionFrames: ayar.bekleme,
        preSpeechPadFrames: 5,  // çerçeve 96 ms: ilk hece kesilmesin diye konuşmadan önceki ~0,5 sn de gönderilir
        baseAssetPath: "https://cdn.jsdelivr.net/npm/@ricky0123/vad-web@0.0.24/dist/",
        onnxWASMBasePath: "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.22.0/dist/",
        onFrameProcessed: (p) => {
          ustUste = (calan || dusunen) && p.isSpeech > KESME[ayar.kesme][0] ? ustUste + 1 : 0;
          if (ustUste >= KESME[ayar.kesme][1]) { ustUste = 0; kesmeli = true; sozKes(); }
          // "bir saniye" bittiği hâlde konuşma sürüyorsa yankı değil, müşteridir
          if (dusunmeyeDenk && !dusunen && p.isSpeech > 0.6 && ++artan >= 3) { dusunmeyeDenk = false; kesmeli = true; }
        },
        onSpeechStart: () => { konusan = true; dusunmeyeDenk = !!dusunen; artan = 0; },
        onVADMisfire: () => {
          konusan = false;
          if (okunmayan) return okunmayaniOku();
          if (kesmeli) { kesmeli = false; sozuSurdur(); }
        },
        onSpeechEnd: (ornekler) => {
          konusan = false;
          if (dusunmeyeDenk) { dusunmeyeDenk = false; return okunmayan && okunmayaniOku(); }  // "bir saniye" sözünün yankısı
          gonder(ornekler);
        },
      });
      if (!acik || bu !== akis) { v.destroy(); return; }
      vad = v;
    } catch (e) { console.warn("VAD yüklenemedi, enerji eşiği kullanılacak", e); }
  }

  function dinle() {  // VAD asistan konuşurken ve düşünürken de açıktır; enerji eşiği yedeği yalnız sırası gelince dinler
    if (!acik) return;
    if (!calan) $("sustur").disabled = true;
    if (micKapali) { if (!calan && !mesgul) durum("Mikrofon kapalı"); return; }
    if (vad) { if (!vad.listening) vad.start(); } else if (!calan && !mesgul) enerjiIleDinle();
    if (!calan && !mesgul) durum("Dinliyor", "dinliyor");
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

  function dinlemeyiDurdur() { konusan = false; if (vad) vad.pause(); if (yedek) yedek.aktif = false; }

  async function ara() {
    $("izin-mesaji").hidden = true;
    try { akis = await navigator.mediaDevices.getUserMedia({ audio: {
      channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true,
      ...(ayar.mikrofon && { deviceId: { ideal: ayar.mikrofon } }) } }); }
    catch { $("izin-mesaji").hidden = false; durum("Mikrofon izni yok"); return; }  // FR-15, AC-09.3
    $("ara").disabled = true; $("kapat").disabled = false; $("transkript").replaceChildren(); $("kartlar").replaceChildren();
    ilanlar.clear(); sahnedeki = null; $("kunye").hidden = true; $("davet").hidden = false; mikrofonlar();
    if (secili) sor(secili);
    durum("Bağlanıyor", "dusunuyor");
    acik = true; mesgul = false; sirada = null; okunmayan = null; kesmeli = false; micKapali = false; mikrofonGoster();
    const vadHazir = vadKur(); dusunmeleriYukle();
    let veri;
    try { veri = await (await fetch("/api/gorusme?akis=1", { method: "POST" })).json(); }
    catch { bitir(false); return durum("Sunucuya bağlanılamadı"); }
    if (!acik) return;
    gorusmeId = veri.gorusme_id; kanitIsi = kanitBaslat(veri); yaz("asistan", veri.cevap);
    vadHazir.then(() => { if (vad) dinle(); });
    await oku(veri.cevap, true); await vadHazir;
    if (acik && !mesgul && !konusan && secili && !document.querySelector(".mesaj.musteri")) return seciliniSor();
    dinle();
  }

  // İlan listesinden "sesli sor": ilan sahneye gelir, görüşme açıksa hemen, değilse karşılamadan sonra sorulur
  let secili = null;
  function seciliniSor() { const no = secili; secili = null; metinGonder(`${no} numaralı ilan hakkında bilgi almak istiyorum.`); }
  function sor(no) {
    const k = JSON.parse($("ilan-verisi").textContent).find((x) => x.ilan_no === no); if (!k) return;
    kartlar([k]); secili = no;
    if (acik && gorusmeId && !mesgul) seciliniSor(); else if (!acik) durum("Hazır");
  }

  function bitir(sunucuya = true) {
    acik = false; micKapali = false; mesgul = false; sirada = null; sustur(); dinlemeyiDurdur(); mikrofonGoster();
    if (sunucuya && gorusmeId) fetch(`/api/gorusme/${gorusmeId}/kapat`, { method: "POST" });
    gorusmeId = null;
    if (akis) akis.getTracks().forEach((t) => t.stop());
    if (vad) { vad.destroy(); vad = null; }
    if (yedek) { yedek.ctx.close(); yedek = null; }
    $("ara").disabled = false; $("kapat").disabled = true; durum("Görüşme bitti");
  }

  function yazili(e) {
    e.preventDefault();
    const metin = $("yazili-metin").value.trim(); if (!metin || !gorusmeId || !acik || mesgul) return;
    $("yazili-metin").value = ""; metinGonder(metin);
  }
  function metinGonder(metin) {
    sustur(); yaz("musteri", metin);
    turGonder("metin", { headers: { "Content-Type": "application/json" }, body: JSON.stringify({ metin }) });
  }

  // ---- Ses ayarları paneli
  let sesler = [], kalan = {}, dusunmeSayisi = 0;
  function ayarGoster() {
    $("a-ses").value = ayar.ses; $("a-hiz").value = ayar.hiz; $("a-duzey").value = ayar.duzey; $("ses-kapali").checked = ayar.kapali;
    $("a-kesme").value = ayar.kesme; $("a-bekleme").value = String(ayar.bekleme); $("a-mikrofon").value = ayar.mikrofon;
    $("a-hiz-deger").textContent = ayar.hiz.toFixed(2).replace(".", ",") + " kat"; $("a-duzey-deger").textContent = "%" + ayar.duzey;
    $("a-zeka").value = ayar.zeka; $("a-dusunme").checked = ayar.dusunme;
    const haklar = [["anlama", kalan.anlama], ["cevap", kalan.cevap]].filter((x) => x[1] !== undefined).map((x) => x.join(" "));
    $("a-zeka-not").textContent = ayar.zeka === "gemini" ? "Konuşma kaydı ve yazılar Google'a gider. Gemini çalışmazsa Groq'a geçilir."
      : "Konuşma kaydı ve yazılar Groq'a gider. Groq çalışmazsa Gemini'ye geçilir." + (haklar.length ? ` Groq'ta bugün kalan istek: ${haklar.join(", ")}.` : "");
    const s = sesler.find((x) => x.id === ayar.ses);
    $("a-ses-not").textContent = !s ? "" : s.yerel ? "Bu bilgisayarda üretilir, cevap metni internete gitmez."
      : "Cevap metni seslendirme için internete gider. Bağlantı koparsa yerel sese geçilir.";
  }
  function ayarla(degisen) {
    ayar = { ...ayar, ...degisen };
    try { localStorage.setItem("ea-ses", JSON.stringify(ayar)); } catch { /* saklanamıyorsa bu oturumda geçerli */ }
    ayarGoster();
    if (calan instanceof Audio) calan.volume = ayar.duzey / 100;
    if (vad) vad.setOptions({ redemptionFrames: ayar.bekleme });
    if (ayar.kapali) sustur();
    if (!ayar.dusunme) dusunmeKes();
    if (acik) dusunmeleriYukle();
  }
  async function sesleriYukle() {
    try {
      const v = await (await fetch("/api/sesler")).json(); sesler = v.sesler; VARSAYILAN.ses = v.varsayilan;
      dusunmeSayisi = v.dusunme_sesi; kalan = v.kalan; $("a-zeka-alani").hidden = !v.gemini;
      if (!sesler.some((s) => s.id === ayar.ses)) ayar.ses = v.varsayilan;
      for (const [yerel, ad] of [[false, "En doğal (internet ister)"], [true, "İnternetsiz çalışan"]]) {
        const g = oge("optgroup"); g.label = ad;
        for (const s of sesler.filter((x) => x.yerel === yerel)) { const o = oge("option", "", `${s.ad}, ${s.cinsiyet}`); o.value = s.id; g.appendChild(o); }
        $("a-ses").appendChild(g);
      }
    } catch (e) { console.warn("Ses listesi alınamadı", e); }
    ayarGoster();
  }
  async function kalanYenile() {
    try { kalan = (await (await fetch("/api/sesler")).json()).kalan; ayarGoster(); } catch { /* eski bilgi kalır */ }
  }
  async function mikrofonlar() {  // adlar yalnız izin verildikten sonra görünür
    try {
      const l = (await navigator.mediaDevices.enumerateDevices()).filter((x) => x.kind === "audioinput" && x.deviceId && x.label);
      $("a-mikrofon").replaceChildren(new Option("Tarayıcının seçtiği", ""), ...l.map((x) => new Option(x.label, x.deviceId)));
      if (!l.some((x) => x.deviceId === ayar.mikrofon)) $("a-mikrofon").value = ""; else $("a-mikrofon").value = ayar.mikrofon;
    } catch { /* izin yok: yalnız varsayılan */ }
  }
  let ornek = null;
  function ornekDurdur() { if (ornek) { ornek.pause(); ornek = null; $("a-dinle").textContent = "Dinle"; dinle(); } }
  function ornekCal() {
    if (ornek) return ornekDurdur();
    sustur(); dinlemeyiDurdur();  // örnek ses mikrofona müşteri sözü gibi girmesin
    const s = ornek = akanSes(`/api/ses-ornek?${sesSorgusu()}`); s.volume = ayar.duzey / 100; $("a-dinle").textContent = "Durdur";
    s.onended = () => { if (ornek === s) ornekDurdur(); };
    s.onerror = () => { if (ornek === s) { ornekDurdur(); $("a-ses-not").textContent = "Bu ses şu an üretilemedi. Başka bir ses seçin."; } };
    s.play().catch(() => {});
  }
  function panel(ac) {
    if (ac === $("ayarlar").open) return;
    if (ac) { $("ayarlar").show(); mikrofonlar(); kalanYenile(); } else { ornekDurdur(); $("ayarlar").close(); $("ayar-ac").focus(); }
    $("ayar-ac").setAttribute("aria-expanded", String(ac));
  }

  document.addEventListener("DOMContentLoaded", () => {
    sesleriYukle();
    $("ayar-ac").addEventListener("click", () => panel(!$("ayarlar").open));
    $("ayar-bitti").addEventListener("click", () => panel(false));
    $("a-dinle").addEventListener("click", ornekCal);
    $("a-ses").addEventListener("change", (e) => { ornekDurdur(); ayarla({ ses: e.target.value }); });
    $("a-dusunme").addEventListener("change", (e) => ayarla({ dusunme: e.target.checked }));
    $("a-zeka").addEventListener("change", (e) => ayarla({ zeka: e.target.value }));
    $("a-hiz").addEventListener("input", (e) => ayarla({ hiz: Number(e.target.value) }));
    $("a-duzey").addEventListener("input", (e) => { ayarla({ duzey: Number(e.target.value) }); if (ornek) ornek.volume = ayar.duzey / 100; });
    $("a-kesme").addEventListener("change", (e) => ayarla({ kesme: e.target.value }));
    $("a-bekleme").addEventListener("change", (e) => ayarla({ bekleme: Number(e.target.value) }));
    $("a-mikrofon").addEventListener("change", (e) => ayarla({ mikrofon: e.target.value }));
    $("a-sifirla").addEventListener("click", () => { ornekDurdur(); ayarla({ ...VARSAYILAN }); });
    $("ara").addEventListener("click", ara);
    document.addEventListener("click", (e) => { const a = e.target.closest("[data-sor]"); if (a) sor(Number(a.dataset.sor)); });
    $("kapat").addEventListener("click", () => bitir(true));
    $("mikrofon").addEventListener("click", mikrofonDegistir);
    $("sustur").addEventListener("click", sustur);
    $("ses-kapali").addEventListener("change", (e) => ayarla({ kapali: e.target.checked }));
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") return $("ayarlar").open && !calan ? panel(false) : sustur();
      if (e.key.toLowerCase() === "m" && !e.ctrlKey && !e.metaKey && !e.altKey && !["INPUT", "SELECT"].includes(e.target.tagName)) mikrofonDegistir();
    });
    $("studyo").addEventListener("click", studyoBaglan);
    $("yazili-form").addEventListener("submit", yazili);
  });
})();
