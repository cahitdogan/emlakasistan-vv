"""Görüşme durum geçişleri (ST-2; SRS 5.1, Y-12)."""
import pytest

from emlakasistan.chat.states import BITTI, DEVREDILDI, KAPANDI, GecersizGecis, gorusme_gecisi


def test_TC_U_64_asistanda_devredildi_kapandi():
    assert gorusme_gecisi("Asistanda", "devir") == DEVREDILDI
    assert gorusme_gecisi(DEVREDILDI, "danisman_kapatir") == KAPANDI


def test_TC_U_65_asistanda_kapat_bitti():
    assert gorusme_gecisi("Asistanda", "kapat") == BITTI


def test_TC_U_66_devredildi_iken_kapat_degistirmez():
    assert gorusme_gecisi(DEVREDILDI, "kapat") == DEVREDILDI


def test_TC_U_67_gecersiz_gorusme_gecisleri():
    for durum, olay in ((BITTI, "devir"), (KAPANDI, "devir"), ("Asistanda", "danisman_kapatir")):
        with pytest.raises(GecersizGecis):
            gorusme_gecisi(durum, olay)
