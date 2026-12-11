import pytest
from app.importers.parsing import (
    parse_time, parse_day, parse_duration, parse_class_code,
    check_date, parse_dates, parse_semester
)


# ---- parse_time ----
def test_time():
    assert parse_time("08:00") == 480
    assert parse_time("9:30") == 570
    assert parse_time("00:00") == 0
    assert parse_time("23:59") == 1439


def test_time_bad():
    for bad in ["", "  ", "abc", "25:00", "9:75", "9:30:15", "-1:00", "0930"]:
        with pytest.raises(ValueError):
            parse_time(bad)


# ---- parse_day ----
def test_day():
    assert parse_day("Mon") == 0
    assert parse_day("thu") == 3
    assert parse_day(" FRIDAY ") == 4
    assert parse_day("Sunday") == 6


def test_day_bad():
    for bad in ["", "  ", "Funday", "Th", "7"]:
        with pytest.raises(ValueError):
            parse_day(bad)


# ---- parse_duration ----
def test_duration():
    assert parse_duration("1 hr") == 60
    assert parse_duration("2 hrs") == 120
    assert parse_duration("3 hours") == 180
    assert parse_duration("1.5 hrs") == 90
    assert parse_duration("90 mins") == 90
    assert parse_duration("50 minutes") == 50
    assert parse_duration("2 HRS") == 120


def test_duration_bad():
    for bad in ["", "  ", "abc", "2", "hrs", "-1 hrs", "1 hr 30 mins"]:
        with pytest.raises(ValueError):
            parse_duration(bad)


def test_duration_limits():
    with pytest.raises(ValueError):
        parse_duration("0 hrs")
    with pytest.raises(ValueError):
        parse_duration("20 hrs")
    with pytest.raises(ValueError):
        parse_duration("2 hrs", max_minutes=90)   # custom max respected
    assert parse_duration("10 mins", min_minutes=5) == 10


# ---- parse_class_code ----
def test_class_code():
    assert parse_class_code("SOFT2412-S2C-ND-CC") == {
        "unit": "SOFT2412", "session": "S2C", "mode": "ND", "campus_code": "CC",
    }
    assert parse_class_code(" SOFT2412-S2C-ND-CC ")["unit"] == "SOFT2412"


def test_class_code_bad():
    for bad in ["", "  ", None, "SOFT2412", "A-B-C", "A-B-C-D-E", "A--C-D"]:
        with pytest.raises(ValueError):
            parse_class_code(bad)


# ---- check_date ----
def test_check_date():
    assert check_date(6, 8) == (8, 6)       # returns (month, day)
    assert check_date(29, 2) == (2, 29)     # leap day allowed (data has no year)


def test_check_date_bad():
    for day, month in [(31, 4), (30, 2), (0, 5), (32, 1), (5, 13), (5, 0)]:
        with pytest.raises(ValueError):
            check_date(day, month)


# ---- parse_dates ----
def test_dates():
    assert parse_dates("6/8-24/9, 8/10-5/11") == "6/8-24/9,8/10-5/11"
    assert parse_dates("8/10") == "8/10"
    assert parse_dates("8/10, 15/10, 22/10-5/11") == "8/10,15/10,22/10-5/11"
    assert parse_dates("29/2") == "29/2"
    assert parse_dates("5/11-5/11") == "5/11-5/11"   # same-day range is allowed


def test_dates_bad():
    for bad in ["", "  ", "abc", "32/1", "5/13", "31/4", "30/2", "0/5",
                "24/9-6/8", "6/8-", "-6/8", "6/8,,8/10", "6/8-24/9,"]:
        with pytest.raises(ValueError):
            parse_dates(bad)

def test_semester():
    assert parse_semester("S1C") == 1
    assert parse_semester("s2c") == 2


def test_semester_bad():
    for bad in ["", "X2C", "SC"]:
        with pytest.raises(ValueError):
            parse_semester(bad)

def test_dates_none():
    with pytest.raises(ValueError):
        parse_dates(None)  # type: ignore[arg-type]
