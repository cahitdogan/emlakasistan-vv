// NFR-01 / TC-N-01: ilan sorgularının %95'i 2 sn içinde tamamlanır.
// Ön koşul: SERVISLER=fake, `python -m emlakasistan.seed --perf` (50 ilan, 200 randevu), sunucu çalışıyor.
// Çalıştırma: k6 run perf/ilan_sorgu.js   (BASE_URL ortam değişkeniyle adres değiştirilebilir)
import http from "k6/http";
import { check } from "k6";

const BASE = __ENV.BASE_URL || "http://127.0.0.1:8000";
// seed_ortak.json içindeki 50 ilan numarası (aktif, pasif ve satılmış; hepsi 200 döner)
const NUMARALAR = [
  1024, 1025, 1026, 1030, 1031, 1040, 1041, 1042, 1043, 1044, 1045, 1046, 1047, 1048, 1049, 1050, 1051, 1052, 1053, 1054, 1055, 1056, 1057, 1058, 1059, 1060, 1061, 1062, 1063, 1064, 1065, 1066, 1067, 1068, 1069, 1070, 1071, 1072, 1073, 1074, 1075, 1076, 1090, 1091, 2051, 2052, 2053, 2054, 2055, 2056,
];
const SARTLAR = [
  "semt=Merkez&oda=3%2B1&islem=kiral%C4%B1k&max_fiyat=20000",
  "semt=%C3%87%C3%BCn%C3%BCr&islem=sat%C4%B1l%C4%B1k",
  "tur=arsa&islem=sat%C4%B1l%C4%B1k",
  "oda=2%2B1&max_fiyat=15000",
  "semt=Modernevler",
];

export const options = {
  vus: 20,
  duration: "60s",
  thresholds: {
    http_req_duration: ["p(95)<2000"],
    http_req_failed: ["rate<0.01"],
  },
  summaryTrendStats: ["avg", "min", "med", "p(90)", "p(95)", "max"],
};

export default function () {
  const no = NUMARALAR[Math.floor(Math.random() * NUMARALAR.length)];
  const r1 = http.get(`${BASE}/api/ilanlar/${no}`, { tags: { sorgu: "numara" } });
  check(r1, { "numarayla getirme 200": (r) => r.status === 200 });
  const s = SARTLAR[Math.floor(Math.random() * SARTLAR.length)];
  const r2 = http.get(`${BASE}/api/ilanlar?${s}`, { tags: { sorgu: "arama" } });
  check(r2, { "şartla arama 200": (r) => r.status === 200 });
}
