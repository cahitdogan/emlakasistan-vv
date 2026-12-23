// İlan listesi: süzme ve "Tüm ilanları göster"
"use strict";
(() => {
  const ILK = 6, form = document.getElementById("suzgec"), ilanlar = [...document.querySelectorAll(".ilan")];
  let hepsi = false;
  function suz() {
    const s = Object.fromEntries(new FormData(form)), secim = Object.values(s).some(Boolean);
    const uyan = ilanlar.filter((i) => Object.entries(s).every(([ad, deger]) => !deger || i.dataset[ad] === deger));
    for (const i of ilanlar) i.hidden = true;
    for (const i of secim || hepsi ? uyan : uyan.slice(0, ILK)) i.hidden = false;
    document.getElementById("sonuc").textContent = `${uyan.length} ilan`;
    document.getElementById("bos").hidden = uyan.length > 0;
    document.getElementById("tumu").hidden = secim || hepsi;
  }
  form.addEventListener("change", suz);
  form.addEventListener("submit", (e) => { e.preventDefault(); suz(); document.getElementById("ilanlar").scrollIntoView(); });
  document.getElementById("tumu").addEventListener("click", () => { hepsi = true; suz(); });
  suz();  // geri tuşuyla dönünce tarayıcının hatırladığı seçim uygulansın
})();
