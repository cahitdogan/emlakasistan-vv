# v1.0 test çıktıları (etiket v1.0 = b9de491)

Ham araç çıktılarıdır; elle düzenlenmez. Yürütme kaydı: `02_Test_Planning/executions.csv` → `Test_Cases.xlsx`.

| Dosya | Araç | İçerik |
|---|---|---|
| `junit_unit_integration.xml`, `pytest_unit_integration.txt` | pytest 9.2 | 126 birim + entegrasyon testi |
| `../Coverage_Report/v1.0_coverage.xml`, `../Coverage_Report/v1.0_html/`, `kapsam_esigi.txt` | coverage.py 7.18 (branch) | Deyim %91,8 (1728/1882), dal %82,1 (345/420) |
| `junit_system.xml`, `pytest_system.txt` | pytest-playwright 0.10, Chromium | 6 sistem testi (TC-S-07…10, TC-N-03, TC-N-04) |
| `k6_ilan_sorgu.txt`, `k6_ilan_sorgu_ozet.json` | k6 2.4.0 | NFR-01: 20 VU, 60 sn, p95 134,57 ms, hata %0 |
| `nfr06_nfr09_sonuc.json`, `nfr06_nfr09_konsol.txt` | `degerlendirme.uydurma`, Groq gpt-oss-120b | NFR-06 **Fail** (17/30 işaret; BUG-01, BUG-02), NFR-09 Pass (%100) |

Ortam: macOS 26.3 (Apple Silicon), Python 3.13.2, SQLite 3, sahte LLM/STT/TTS. Testler `git worktree` ile v1.0 etiketinin
temiz kopyasında koşuldu. Çalıştırma komutları `03_Application/README.md` içindedir.

Elle yürütülecek testler (gerçek Groq servisleri ve katılımcı gerektirir) henüz koşulmadı: TC-S-01…06, TC-S-11, TC-S-12,
TC-N-02, TC-N-05, TC-N-07, TC-N-08. Yürütme kaydında Not Run olarak görünürler.
