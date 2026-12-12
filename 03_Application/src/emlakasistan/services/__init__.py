"""Veritabanı üzerinde çalışan uygulama servisleri. Her yazma işlemi tek bir işlemdir (transaction)."""


class KuralIhlali(Exception):
    """Bir iş kuralı veya durum kuralı ihlali. kod örn. BR-03; mesaj kullanıcının anlayacağı açıklama (SRS 6.4)."""

    def __init__(self, kod: str, mesaj: str):
        super().__init__(f"{kod}: {mesaj}")
        self.kod = kod
        self.mesaj = mesaj


class Bulunamadi(Exception):
    def __init__(self, kod: str, mesaj: str):
        super().__init__(mesaj)
        self.kod = kod
        self.mesaj = mesaj


class YetkiYok(Exception):
    """Başka danışmanın kaydına veya yönetici işlemine erişim (NFR-03, 403)."""
