import contextlib
import io

import pytest

import hava_asistani_v3_3 as hava
import yol_asistani_v4_1 as yol


@pytest.fixture(scope="module")
def asistan():
    return hava.WeatherAssistant()


@pytest.mark.parametrize("soru, yer", [
    ("İstanbul'da hava nasıl?", "İstanbul"),
    ("Yarın İzmir'de hava nasıl olacak?", "İzmir"),
    ("İzmir hava durumu", "İzmir"),
    ("ankarada yarın yağmurlumu", "Ankara"),
    ("Galata Kulesi'nde hava nasıl?", "Galata Kulesi"),
    ("Bugün hava güzel mi?", None),
    ("Hava çok soğuk değil mi?", None),
])
def test_hava_yer_bulma(asistan, soru, yer):
    assert asistan.extract_location(soru) == yer


def test_evet_hayir_sorusu():
    assert hava.is_yes_no_question("Ankara'da yağmur var mı?")
    assert hava.is_yes_no_question("yarın yağmurlumu")
    assert not hava.is_yes_no_question("Yarın İzmir'de hava nasıl olacak?")


def test_hava_sorusu_mu():
    assert hava.is_weather_related("ankarada yarın yağmurlumu")
    assert not hava.is_weather_related("Karaköy'e nasıl giderim?")


def test_yer_eki():
    assert hava.yer_eki("Kadıköy") == "Kadıköy'de"
    assert hava.yer_eki("Beşiktaş") == "Beşiktaş'ta"
    assert hava.yer_eki("Ankara") == "Ankara'da"
    assert hava.yer_eki("Galata Kulesi") == "Galata Kulesi'nde"


@pytest.mark.parametrize("soru, beklenen", [
    ("Taksim'den Kadıköy'e nasıl giderim?", ("Taksim", "Kadıköy")),
    ("Kadıköy'e Taksim'den nasıl giderim?", ("Taksim", "Kadıköy")),
    ("Sirkeci'den Bostancı'ya", ("Sirkeci", "Bostancı")),
    ("Saat 9'da Şişli'den Mecidiyeköy'e", ("Şişli", "Mecidiyeköy")),
    ("İTÜ Ayazağa'dan Akı Sokak'a", ("İTÜ Ayazağa", "Akı Sokak")),
    ("Bakırköy'den Sabiha Gökçen Havalimanı'na nasıl gidilir?", ("Bakırköy", "Sabiha Gökçen Havalimanı")),
    ("taksimden kadıköye", ("Taksim", "Kadıköy")),
    ("eminönünden taksime nasıl giderim", ("Eminönü", "Taksim")),
    ("Kadıköye nasıl giderim?", (None, "Kadıköy")),
    ("Taksim Kadıköy", ("Taksim", "Kadıköy")),
])
def test_yol_yer_bulma(soru, beklenen):
    with contextlib.redirect_stdout(io.StringIO()):
        assert yol.extract_locations(soru) == beklenen


def test_zaman_bul():
    assert yol.zaman_bul("Yarın sabah Maslak'tan Kartal'a") == ("08:00", "tomorrow")
    assert yol.zaman_bul("Akşam 7'de Taksim'den Kadıköy'e") == ("19:00", "today")
    assert yol.zaman_bul("Taksim'den Kadıköy'e 15:45") == ("15:45", "today")
    assert yol.zaman_bul("Taksim'den Kadıköy'e") == (None, "today")
