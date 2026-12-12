"""NFR-04 girdi doğrulama (Test_Design EP-2, EP-3, BVA-7…BVA-10)."""
import pytest

from emlakasistan.domain.validation import (
    GirdiHatasi,
    ad_dogrula,
    ilan_no_dogrula,
    metin_dogrula,
    ses_dogrula,
    telefon_dogrula,
)


def gecerli_mi(f, deger) -> bool:
    try:
        f(deger)
        return True
    except GirdiHatasi:
        return False


def test_TC_U_31_gecerli_telefon():
    assert telefon_dogrula("05321111111") == "05321111111"


def test_TC_U_32_on_haneli_telefon_ret():
    with pytest.raises(GirdiHatasi) as e:
        telefon_dogrula("0532111111")
    assert "05 ile başlayan 11 haneli" in e.value.mesaj


def test_TC_U_33_on_iki_haneli_telefon_ret():
    assert not gecerli_mi(telefon_dogrula, "053211111111")


def test_TC_U_34_bicim_disi_telefon_ret():
    for deger in ("04321111111", "0532abc1111", ""):
        assert not gecerli_mi(telefon_dogrula, deger), deger


def test_TC_U_35_ad_uzunluk_sinirlari():
    beklenen = {"A": False, "Al": True, "A" * 50: True, "A" * 51: False}
    assert {d: gecerli_mi(ad_dogrula, d) for d in beklenen} == beklenen


def test_TC_U_36_turkce_harfli_ad_kabul():
    assert ad_dogrula("Ayşe Gül Çağlar Öztürk") == "Ayşe Gül Çağlar Öztürk"


def test_TC_U_37_rakam_html_sql_iceren_ad_ret():
    for deger in ("Ali3", "<b>Ali</b>", "Ali'; DROP TABLE musteri;--"):
        assert not gecerli_mi(ad_dogrula, deger), deger


def test_TC_U_38_metin_uzunluk_sinirlari():
    beklenen = {0: False, 1: True, 1000: True, 1001: False}
    assert {n: gecerli_mi(metin_dogrula, "a" * n) for n in beklenen} == beklenen


def test_TC_U_39_ses_suresi_sinirlari():
    beklenen = {0.49: False, 0.50: True, 60.00: True, 60.01: False}
    assert {s: gecerli_mi(ses_dogrula, s) for s in beklenen} == beklenen


def test_TC_U_40_ilan_numarasi_yalnizca_rakam():
    assert ilan_no_dogrula("1024") == 1024
    assert not gecerli_mi(ilan_no_dogrula, "10a4")
    assert not gecerli_mi(ilan_no_dogrula, "")
