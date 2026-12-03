import pytest
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal
from app.models import Unit, Activity, Timeslot


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()  # nothing is committed, so tests leave no data behind
        session.close()


def make_unit():
    return Unit(code="TEST1001", name="Test Unit", year=2099)


def test_insert_and_read_back(db):
    unit = make_unit()
    activity = Activity(
        type="Tutorial", activity_code="T01", semester=1, mode="ND", campus="Camperdown"
    )
    activity.timeslots.append(
        Timeslot(day=1, start_minute=540, end_minute=600, location="Room 1", weeks="1-13")
    )
    unit.activities.append(activity)

    db.add(unit)
    db.flush()          # sends the SQL to Postgres without committing
    db.expire_all()     # forces the next access to reload from the database

    loaded = db.get(Unit, unit.id)
    assert loaded.activities[0].timeslots[0].start_minute == 540
    assert loaded.activities[0].unit.code == "TEST1001"


def test_rejects_end_before_start(db):
    unit = make_unit()
    activity = Activity(
        type="Lecture", activity_code="L01", semester=1, mode="ND", campus="Camperdown"
    )
    activity.timeslots.append(
        Timeslot(day=0, start_minute=600, end_minute=540)  # ends before it starts
    )
    unit.activities.append(activity)
    db.add(unit)

    with pytest.raises(IntegrityError):
        db.flush()


def test_rejects_invalid_day(db):
    unit = make_unit()
    activity = Activity(
        type="Lecture", activity_code="L01", semester=1, mode="ND", campus="Camperdown"
    )
    activity.timeslots.append(Timeslot(day=9, start_minute=540, end_minute=600))
    unit.activities.append(activity)
    db.add(unit)

    with pytest.raises(IntegrityError):
        db.flush()


def test_rejects_duplicate_unit_code_and_year(db):
    db.add(make_unit())
    db.flush()
    db.add(make_unit())

    with pytest.raises(IntegrityError):
        db.flush()
