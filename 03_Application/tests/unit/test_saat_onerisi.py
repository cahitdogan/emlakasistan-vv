"""FR-07 boş saat bulma ve önerilecek 3 saat (Technical_Decisions Y-01)."""
from datetime import time

from emlakasistan.domain.rules import Aralik
from emlakasistan.domain.slots import bos_baslangiclar, onerilecek_saatler
from tests.yardimci import G, dt

SIMDI = dt(G, "09:00", -1)
ARALIK_13_16 = [Aralik(G, time(13), time(16))]


def saatler(liste):
    return [t.strftime("%H:%M") for t in liste]


def test_TC_U_48_zaman_belirtilmezse_en_erken_uc():
    bos = bos_baslangiclar(ARALIK_13_16, [], SIMDI)
    assert saatler(onerilecek_saatler(bos, G)) == ["13:00", "13:30", "14:00"]


def test_TC_U_49_gecersiz_saatte_en_yakin_uc_kronolojik():
    bos = bos_baslangiclar(ARALIK_13_16, [], SIMDI)
    assert saatler(onerilecek_saatler(bos, G, time(15, 30))) == ["14:00", "14:30", "15:00"]


def test_TC_U_50_ac_03_7_ornegi():
    bos = bos_baslangiclar([Aralik(G, time(10), time(12))], [], SIMDI)
    assert saatler(onerilecek_saatler(bos, G, time(11, 30))) == ["10:00", "10:30", "11:00"]


def test_TC_U_51_dolu_saatler_oneriye_girmez():
    bos = bos_baslangiclar(ARALIK_13_16, [dt(G, "13:00")], SIMDI)
    assert saatler(onerilecek_saatler(bos, G)) == ["14:00", "14:30", "15:00"]


def test_TC_U_52_bos_saat_yoksa_bos_liste():
    assert onerilecek_saatler(bos_baslangiclar([], [], SIMDI)) == []


def test_TC_U_99_uc_uca_araliklarda_sinir_saati_onerilir():
    """CR-01: boş saatler birleşik aralıktan hesaplanır; 11:30 da önerilir."""
    araliklar = [Aralik(G, time(10), time(12)), Aralik(G, time(12), time(14))]
    assert saatler(bos_baslangiclar(araliklar, [], SIMDI)) == ["10:00", "10:30", "11:00", "11:30", "12:00", "12:30",
                                                                 "13:00"]
