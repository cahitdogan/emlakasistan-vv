"""TC-N-02 (NFR-02: sesli cevabın başlaması medyan ≤ 6 sn). Sunucu günlüğündeki SURE satırlarını özetler.

Kullanım: python -m degerlendirme.gecikme sunucu.log
Uygulama `python -m emlakasistan 2>&1 | tee sunucu.log` ile çalıştırılır, 20 sesli tur yapılır.
Sınırlılık: ölçülen süre sunucuya ses ulaştıktan sonrasıdır; tarayıcının susmayı algılama gecikmesi (~0,4 sn) ve
ağ süresi dahil değildir. Bu fark raporda ayrıca belirtilir.
"""
import json
import re
import statistics
import sys
from pathlib import Path

from .ortak import kaydet

SATIR = re.compile(r"SURE gorusme=\S+ stt_ms=(\d+) llm_ms=(\d+) tts_ms=(\d+) toplam_ms=(\d+)")


def main() -> None:
    olcumler = [tuple(map(int, m.groups())) for m in SATIR.finditer(Path(sys.argv[1]).read_text("utf-8"))]
    if not olcumler:
        raise SystemExit("Günlükte SURE satırı yok.")
    stt, llm, tts, toplam = zip(*olcumler, strict=True)
    ozet = {"tur": len(olcumler), "medyan_toplam_sn": round(statistics.median(toplam) / 1000, 2),
            "medyan_stt_sn": round(statistics.median(stt) / 1000, 2),
            "medyan_llm_sn": round(statistics.median(llm) / 1000, 2),
            "medyan_tts_sn": round(statistics.median(tts) / 1000, 2),
            "en_uzun_sn": round(max(toplam) / 1000, 2)}
    ozet["NFR-02"] = "Pass" if ozet["medyan_toplam_sn"] <= 6 else "Fail"
    print(json.dumps(ozet, ensure_ascii=False))
    print("Kaydedildi:", kaydet("nfr02", {"ozet": ozet, "olcumler": olcumler}))


if __name__ == "__main__":
    main()
