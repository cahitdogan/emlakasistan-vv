"""Testlerde ortak sabitler ve yardımcılar."""
from datetime import date, datetime, time, timedelta

# Referans gün G: bir Pazartesi (Test_Design 1)
G = date(2027, 1, 4)
# Yalnızca test veritabanında kullanılan parolalar (gerçek hesap değildir)
PAROLALAR = {"SEED_D1_PAROLA": "d1-test-parola", "SEED_D2_PAROLA": "d2-test-parola",
             "SEED_YONETICI_PAROLA": "yonetici-test-parola"}
KULLANICILAR = {"d1": "d1-test-parola", "d2": "d2-test-parola", "yonetici": "yonetici-test-parola"}


def dt(gun: date, saat: str, gun_farki: int = 0) -> datetime:
    return datetime.combine(gun + timedelta(days=gun_farki), time.fromisoformat(saat))
