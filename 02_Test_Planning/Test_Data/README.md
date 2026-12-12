# Test_Data

| Dosya | İçerik | Kullanan testler | Üreten |
|---|---|---|---|
| `seed_ortak.json` | 50 ilan (User Stories ortak verisi dahil), 2 danışman, 1 yönetici. Parola içermez; seed betiği `.env` içindeki `SEED_*_PAROLA` değişkenlerini kullanır. | Integration, System, UAT | `tools/gen_seed.py` |
| `nfr06_senaryolar.json` | NFR-06/09 için 30 yazılı senaryo ve izin verilen değerler | TC-N-06, TC-N-09 | `tools/gen_eval_sets.py` |
| `nfr08/cumleler.json` | NFR-08 için 30 cümle ve beklenen önemli bilgiler | TC-N-08 | `tools/gen_eval_sets.py` |
| `nfr08/*.wav` | 30 cümle × 2 konuşmacı kayıt (kayıt talimatı: `nfr08/KAYIT.md`) | TC-N-08 | Ekip üyeleri |
| `usability/` | Kullanılabilirlik görev formu, onay metni ve sonuç tablosu | TC-N-05 | Ekip |

Performans verisi (50 ilan, 200 randevu) `seed --perf` komutuyla `seed_ortak.json`'dan üretilir.

Gerçek kişisel veri kullanılmaz. Ad, telefon ve adresler uydurmadır.
