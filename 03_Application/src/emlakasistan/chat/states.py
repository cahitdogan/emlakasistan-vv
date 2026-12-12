"""Görüşme durumları (SRS 5.1 ve Technical_Decisions Y-12; Test_Design ST-2)."""
ASISTANDA, DEVREDILDI, KAPANDI, BITTI = "Asistanda", "Devredildi", "Kapandı", "Bitti"
HAREKETSIZLIK_DK = 10

GECISLER = {
    (ASISTANDA, "devir"): DEVREDILDI,
    (DEVREDILDI, "danisman_kapatir"): KAPANDI,
    (ASISTANDA, "kapat"): BITTI,
    (ASISTANDA, "hareketsizlik"): BITTI,
    (DEVREDILDI, "kapat"): DEVREDILDI,  # devir danışman kapatana kadar açık kalır
}


class GecersizGecis(Exception):
    pass


def gorusme_gecisi(durum: str, olay: str) -> str:
    try:
        return GECISLER[(durum, olay)]
    except KeyError:
        raise GecersizGecis(f"'{durum}' durumundaki görüşmeye '{olay}' uygulanamaz.") from None
