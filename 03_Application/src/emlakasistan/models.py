"""Kalıcı veri (SRS 6.3). Randevu çakışması dilim tablosundaki UNIQUE kısıtla da korunur (Technical_Decisions 4.4)."""
from datetime import date, datetime, time

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class Danisman(Base):
    __tablename__ = "danisman"
    id: Mapped[int] = mapped_column(primary_key=True)
    kod: Mapped[str] = mapped_column(String(10), unique=True)
    ad: Mapped[str] = mapped_column(String(80))
    kullanici_adi: Mapped[str] = mapped_column(String(40), unique=True)
    parola_ozeti: Mapped[str] = mapped_column(String(200))
    rol: Mapped[str] = mapped_column(String(10))  # danisman | yonetici
    varsayilan: Mapped[bool] = mapped_column(Boolean, default=False)


class Ilan(Base):
    __tablename__ = "ilan"
    ilan_no: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    tur: Mapped[str] = mapped_column(String(10))  # daire | arsa
    islem: Mapped[str] = mapped_column(String(10))  # kiralık | satılık
    danisman_id: Mapped[int] = mapped_column(ForeignKey("danisman.id"))
    fiyat: Mapped[int] = mapped_column(Integer)
    metrekare: Mapped[int] = mapped_column(Integer)
    semt: Mapped[str] = mapped_column(String(40))
    adres: Mapped[str | None] = mapped_column(String(200))
    bulusma_noktasi: Mapped[str | None] = mapped_column(String(200))
    durum: Mapped[str] = mapped_column(String(10))  # aktif | pasif | satıldı
    aciklama: Mapped[str] = mapped_column(Text, default="")
    oda: Mapped[str | None] = mapped_column(String(5))
    kat: Mapped[int | None] = mapped_column(Integer)
    bina_yasi: Mapped[int | None] = mapped_column(Integer)
    esya: Mapped[str | None] = mapped_column(String(10))
    otopark: Mapped[bool | None] = mapped_column(Boolean)
    aidat: Mapped[int | None] = mapped_column(Integer)
    ada: Mapped[int | None] = mapped_column(Integer)
    parsel: Mapped[int | None] = mapped_column(Integer)
    imar: Mapped[str | None] = mapped_column(String(80))
    danisman: Mapped[Danisman] = relationship()

    @property
    def bulusma(self) -> str:
        """Buluşma noktası: dairede adres, arsada ilandaki konum tarifi (SRS 1.3)."""
        return self.bulusma_noktasi if self.tur == "arsa" else (self.adres or "")


class MusaitAralik(Base):
    __tablename__ = "musait_aralik"
    id: Mapped[int] = mapped_column(primary_key=True)
    danisman_id: Mapped[int] = mapped_column(ForeignKey("danisman.id"), index=True)
    tarih: Mapped[date] = mapped_column(Date, index=True)
    baslangic: Mapped[time] = mapped_column(Time)
    bitis: Mapped[time] = mapped_column(Time)
    ekleyen_id: Mapped[int] = mapped_column(ForeignKey("danisman.id"))
    eklenme_zamani: Mapped[datetime] = mapped_column(DateTime)


class Musteri(Base):
    __tablename__ = "musteri"
    id: Mapped[int] = mapped_column(primary_key=True)
    ad: Mapped[str] = mapped_column(String(50))
    telefon: Mapped[str] = mapped_column(String(11), unique=True)
    kvkk_zamani: Mapped[datetime | None] = mapped_column(DateTime)


class Randevu(Base):
    __tablename__ = "randevu"
    id: Mapped[int] = mapped_column(primary_key=True)
    ilan_no: Mapped[int] = mapped_column(ForeignKey("ilan.ilan_no"))
    danisman_id: Mapped[int] = mapped_column(ForeignKey("danisman.id"), index=True)
    musteri_id: Mapped[int] = mapped_column(ForeignKey("musteri.id"), index=True)
    baslangic: Mapped[datetime] = mapped_column(DateTime, index=True)
    # Saklanan durum: Aktif | İptal | Taşındı. "Tamamlandı" okuma anında hesaplanır (Y-11).
    durum: Mapped[str] = mapped_column(String(12))
    olusturulma: Mapped[datetime] = mapped_column(DateTime)
    onceki_randevu_id: Mapped[int | None] = mapped_column(ForeignKey("randevu.id"))
    ilan: Mapped[Ilan] = relationship()
    danisman: Mapped[Danisman] = relationship()
    musteri: Mapped[Musteri] = relationship()


class RandevuDilimi(Base):
    """Her 60 dakikalık randevu iki yarım saatlik dilim kaplar; aynı danışmanın aynı dilimi iki kez alınamaz (BR-01)."""
    __tablename__ = "randevu_dilimi"
    __table_args__ = (UniqueConstraint("danisman_id", "dilim_baslangic", name="uq_danisman_dilim"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    danisman_id: Mapped[int] = mapped_column(ForeignKey("danisman.id"))
    dilim_baslangic: Mapped[datetime] = mapped_column(DateTime)
    randevu_id: Mapped[int] = mapped_column(ForeignKey("randevu.id"))


class Gorusme(Base):
    __tablename__ = "gorusme"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    baslangic: Mapped[datetime] = mapped_column(DateTime)
    bitis: Mapped[datetime | None] = mapped_column(DateTime)
    son_tur_zamani: Mapped[datetime] = mapped_column(DateTime)
    durum: Mapped[str] = mapped_column(String(12))  # Asistanda | Devredildi | Kapandı | Bitti
    musteri_ad: Mapped[str | None] = mapped_column(String(50))
    musteri_telefon: Mapped[str | None] = mapped_column(String(11))
    kvkk_zamani: Mapped[datetime | None] = mapped_column(DateTime)
    konusulan_ilanlar: Mapped[str] = mapped_column(Text, default="")  # virgülle ayrılmış ilan numaraları
    durum_verisi: Mapped[str] = mapped_column(Text, default="{}")  # diyalog durumu (JSON)
    devir_danisman_id: Mapped[int | None] = mapped_column(ForeignKey("danisman.id"), index=True)
    devir_nedeni: Mapped[str | None] = mapped_column(String(80))
    devir_ozeti: Mapped[str | None] = mapped_column(Text)
    turlar: Mapped[list["Tur"]] = relationship(order_by="Tur.id", cascade="all, delete-orphan")


class Tur(Base):
    __tablename__ = "tur"
    id: Mapped[int] = mapped_column(primary_key=True)
    gorusme_id: Mapped[str] = mapped_column(ForeignKey("gorusme.id"), index=True)
    konusan: Mapped[str] = mapped_column(String(10))  # musteri | asistan
    metin: Mapped[str] = mapped_column(Text)
    zaman: Mapped[datetime] = mapped_column(DateTime)


class Oturum(Base):
    """Sunucu tarafı panel oturumu; çıkışta silinir, böylece eski çerez geçersiz olur (TC-N-03)."""
    __tablename__ = "oturum"
    token: Mapped[str] = mapped_column(String(64), primary_key=True)
    danisman_id: Mapped[int] = mapped_column(ForeignKey("danisman.id"))
    olusturulma: Mapped[datetime] = mapped_column(DateTime)
