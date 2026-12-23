# EmlakAsistan uygulaması

Python 3.13, FastAPI, SQLite. Mimari ve teknoloji kararları: `02_Test_Planning/Technical_Decisions.pdf`.

## Kurulum

```bash
cd 03_Application
python3.13 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"            # uygulama + test ve statik analiz araçları
cp .env.example .env               # değerleri doldurun (SECRET_KEY, SEED_*_PAROLA, gerekiyorsa GROQ_API_KEY)
```

## Veri yükleme ve çalıştırma

```bash
python -m emlakasistan.seed --uat  # 50 ilan, D-1, D-2, yönetici + çalıştırıldığı ana göre müsait aralıklar ve UAT randevuları
python -m emlakasistan             # http://127.0.0.1:8000  (görüşme ekranı) ve /panel/giris (danışman/yönetici)
```

- `SERVISLER=fake` iken dış servis kullanılmaz; sesli görüşme denenemez ama panel ve API çalışır.
- Sesli görüşme için `SERVISLER=gercek` ve Groq API anahtarı (`GROQ_API_KEY`, ücretsiz, kredi kartı istemez) gerekir.
- İsteğe bağlı `GEMINI_API_KEY` yazılırsa Groq çalışmadığında konuşma tanıma ve cevap Gemini'ye geçer (`GEMINI_MODEL`, varsayılan `gemini-3.1-flash-lite`).
- Ses: `pip install -e ".[tts]"`. Varsayılan ses `.env` içindeki `SES=ava` (Microsoft nöral ses; cevap metni internete
  gider). 1 saniyede hazır olmazsa bilgisayarda çalışan Supertonic sesi de başlar, hangisi önce hazırsa o okunur; ikisi de
  yoksa Piper'a, sonra tarayıcı sesine düşülür. Metin hiç dışarı çıkmasın isteniyorsa `SES=f1`.
- Yerel ses modeli bir kez indirilir (yaklaşık 400 MB): `python -c "from supertonic import TTS; TTS(auto_download=True)"`
- Ses, hız, ses düzeyi, söz kesme hassasiyeti ve mikrofon, görüşme ekranındaki "Ses ayarları" panelinden değişir;
  tarayıcıda saklanır.
- Asistan bir ilan bilgisini söylerken aynı değer ekrandaki ilanda işaretlenir (`chat/kanit.py`; değerler veritabanından).
  İlan fotoğrafları yapay zekâ ile üretilmiş temsili görsellerdir (`web/static/ilanlar/{ilan_no}.jpg`).
- "Mikrofonu sustur" düğmesi veya M tuşu, ortam konuşmasının dinlenmesini durdurur. Asistan konuşurken söze girilirse
  susar; "Sözü kes" düğmesi veya Esc de okumayı keser.
- İsteğe bağlı ikinci yedek Piper: ses modelini `piper/` klasörüne indirin:
  `tr_TR-dfki-medium.onnx` ve `tr_TR-dfki-medium.onnx.json` (huggingface.co/rhasspy/piper-voices, `tr/tr_TR/dfki/medium`).
  Model yoksa cevaplar yalnızca yazılı gösterilir ve tarayıcının Türkçe sesi kullanılır (NFR-07).
- Mikrofon yalnızca `localhost` veya HTTPS üzerinde çalışır.

## Testler ve statik analiz

```bash
pytest                                   # birim + entegrasyon (gerçek servis kullanmaz)
pytest --cov --cov-report=term           # deyim ve dal kapsamı
python ../tools/kapsam_kontrol.py raporlar/coverage.xml   # (--cov-report=xml:raporlar/coverage.xml ile)
ruff check src tests
radon cc src -s -a && radon mi src -s && radon raw src -s
bandit -r src -ll
```

Test fonksiyonlarının adı `02_Test_Planning/Test_Cases.xlsx` içindeki ID ile başlar (örn. `test_TC_U_01_...`).

## Üçüncü taraf bileşenler ve lisanslar

| Bileşen | Lisans | Kullanım |
|---|---|---|
| FastAPI, Starlette, Pydantic, Uvicorn, httpx | MIT / BSD | Web sunucusu ve HTTP istemcisi |
| SQLAlchemy | MIT | Veritabanı erişimi |
| Jinja2, itsdangerous | BSD-3 | Şablonlar, oturum çerezi imzası |
| argon2-cffi | MIT | Parola özeti |
| Piper (OHF-Voice/piper1-gpl) | GPL-3.0 | Yerel ses sentezi; ayrı süreç olarak çağrılır, isteğe bağlı |
| edge-tts | LGPL-3.0 | Microsoft çevrimiçi nöral sesleri; isteğe bağlı, resmî olmayan istemci |
| supertonic (kod) / Supertonic 3 modeli | MIT / OpenRAIL-M | Yerel nöral ses, işlemcide çalışır; model depoya konmaz |
| Piper Türkçe ses modeli tr_TR-dfki-medium | CC BY-NC-SA 4.0 | Ticari olmayan ders projesi kullanımı; depoya konmaz |
| @ricky0123/vad-web, onnxruntime-web | MIT / MIT | Tarayıcıda sessizlik algılama (CDN) |
| Groq API (whisper-large-v3-turbo, openai/gpt-oss-120b) | Hizmet koşulları | Konuşma tanıma ve dil modeli (yalnızca gerçek servis kipinde) |
