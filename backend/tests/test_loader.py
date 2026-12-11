import pytest
from sqlalchemy import select

from app.importers.loader import load_rows, parse_row, read_rows
from app.models import Unit

HEADER = "class_code,unit_name,year,activity_type,group,activity,day,start,duration,campus,location,dates"
GOOD = 'TEST1001-S2C-ND-CC,Test Unit,2099,Tutorial,Tutorial,01,Thu,08:00,2 hrs,"Camperdown/Darlington, Sydney",Room 1,"6/8-24/9, 8/10-5/11"'

RAW = dict(
    class_code="TEST1001-S2C-ND-CC", unit_name="Test Unit", year="2099",
    activity_type="Tutorial", group="Tutorial", activity="01", day="Thu",
    start="08:00", duration="2 hrs", campus="Camperdown/Darlington, Sydney",
    location="Room 1", dates="6/8-24/9, 8/10-5/11",
)

ROW = {
    "unit_code": "TEST1001", "unit_name": "Test Unit", "year": 2099,
    "session": "S2C", "semester": 2, "mode": "ND", "campus_code": "CC",
    "campus": "Camperdown/Darlington, Sydney", "activity_type": "Tutorial",
    "group_name": "Tutorial", "activity_code": "01", "day": 3,
    "start_minute": 480, "end_minute": 600, "location": "Room 1",
    "dates": "6/8-24/9,8/10-5/11",
}


def get_unit(db):
    return db.scalars(select(Unit).where(Unit.code == "TEST1001", Unit.year == 2099)).one()


# ---- parse_row ----
def test_parse_row():
    clean = parse_row(RAW)
    assert clean["unit_code"] == "TEST1001"
    assert clean["session"] == "S2C"
    assert clean["semester"] == 2
    assert clean["activity_code"] == "01"
    assert clean["day"] == 3
    assert clean["start_minute"] == 480
    assert clean["end_minute"] == 600
    assert clean["dates"] == "6/8-24/9,8/10-5/11"


@pytest.mark.parametrize("field, value", [
    ("day", "Thx"),
    ("start", "25:00"),
    ("duration", "abc"),
    ("dates", "32/1"),
    ("year", "abc"),
    ("class_code", "BAD"),
    ("location", ""),            # missing value
    ("group", "x" * 21),         # longer than the column allows
])
def test_parse_row_bad(field, value):
    with pytest.raises(ValueError):
        parse_row({**RAW, field: value})


def test_parse_row_midnight():
    with pytest.raises(ValueError):
        parse_row({**RAW, "start": "23:00", "duration": "2 hrs"})


# ---- read_rows ----
def write(tmp_path, *lines):
    f = tmp_path / "t.csv"
    f.write_text("\n".join(lines), encoding="utf-8")
    return f


def test_read_good(tmp_path):
    rows, errors = read_rows(write(tmp_path, HEADER, GOOD))
    assert errors == []
    assert len(rows) == 1
    assert rows[0]["start_minute"] == 480


def test_read_missing_column(tmp_path):
    rows, errors = read_rows(write(tmp_path, HEADER.replace(",dates", ""), GOOD))
    assert rows == []
    assert errors == ["Missing required column: dates"]


def test_read_bad_line(tmp_path):
    bad = GOOD.replace("Thu", "Thx")
    rows, errors = read_rows(write(tmp_path, HEADER, GOOD, bad))
    assert len(rows) == 1
    assert len(errors) == 1
    assert errors[0].startswith("Line 3:")


def test_read_extra_column(tmp_path):
    rows, errors = read_rows(write(tmp_path, HEADER, GOOD + ",extra"))
    assert rows == []
    assert errors == ["Line 2: too many columns"]


def test_read_missing_file(tmp_path):
    rows, errors = read_rows(tmp_path / "nope.csv")
    assert rows == []
    assert len(errors) == 1


# ---- load_rows ----
def test_load_twice(db):
    load_rows(db, [ROW])
    load_rows(db, [ROW])
    db.flush()
    unit = get_unit(db)
    assert len(unit.activities) == 1
    assert len(unit.activities[0].timeslots) == 1


def test_load_second_slot(db):
    load_rows(db, [ROW, {**ROW, "day": 4}])   # same activity, different day
    db.flush()
    unit = get_unit(db)
    assert len(unit.activities) == 1
    assert len(unit.activities[0].timeslots) == 2


def test_load_second_activity(db):
    load_rows(db, [ROW, {**ROW, "activity_code": "02"}])
    db.flush()
    assert len(get_unit(db).activities) == 2


def test_load_reuses_unit(db):
    load_rows(db, [ROW, {**ROW, "activity_code": "02"}])
    db.flush()
    units = db.scalars(select(Unit).where(Unit.code == "TEST1001", Unit.year == 2099)).all()
    assert len(units) == 1
