"""Entegrasyon testlerinde ortak ön koşullar."""
import pytest

from emlakasistan.services import randevu_service
from tests.yardimci import G, dt


@pytest.fixture
def uat_araliklari(aralik_ekle):
    """D-1 ve D-2 için G-2…G+14 arasındaki Pazartesi-Cumartesi günlerine 09:00-18:00 aralığı."""
    for gun in range(-2, 15):
        g = G.fromordinal(G.toordinal() + gun)
        if g.weekday() != 6:
            aralik_ekle("D-1", g, "09:00", "18:00")
            aralik_ekle("D-2", g, "09:00", "18:00")


@pytest.fixture
def randevu_al(session, clock):
    """Servis üzerinden kural kontrollü randevu oluşturur (ön koşul kurmak için)."""
    def _al(saat, gun_farki=0, tel="05550000001", ilan=1024):
        return randevu_service.olustur(session, clock, ilan_no=ilan, baslangic=dt(G, saat, gun_farki),
                                       ad="Deniz Kaya", telefon=tel)
    return _al
