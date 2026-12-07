import pytest
from sqlalchemy import select, func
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


def make_activity(**overrides):
    fields = dict(
        type="Tutorial",
        group_name="Tutorial",
        activity_code="01",
        session="S2C",
        semester=2,
        mode="ND",
        campus_code="CC",
        campus="Camperdown/Darlington, Sydney",
    )
    fields.update(overrides)
    return Activity(**fields)


def make_timeslot(**overrides):
    fields = dict(
        day=3,
        start_minute=480,
        end_minute=600,
        location="J12.04.457-VR.The School of Information Technologies.SIT Computer Lab 457-VR",
        dates="6/8-24/9, 8/10-5/11",
    )
    fields.update(overrides)
    return Timeslot(**fields)


def test_roundtrip(db):
    unit = make_unit()
    activity = make_activity()
    activity.timeslots.append(make_timeslot())
    unit.activities.append(activity)

    db.add(unit)
    db.flush()
    db.expire_all()

    loaded = db.get(Unit, unit.id)
    slot = loaded.activities[0].timeslots[0]
    assert loaded.activities[0].activity_code == "01"
    assert slot.start_minute == 480
    assert slot.dates == "6/8-24/9, 8/10-5/11"
    assert slot.activity.unit.code == "TEST1001"


def test_end_before_start(db):
    unit = make_unit()
    activity = make_activity()
    activity.timeslots.append(make_timeslot(start_minute=600, end_minute=540))
    unit.activities.append(activity)
    db.add(unit)

    with pytest.raises(IntegrityError):
        db.flush()


def test_zero_length(db):
    unit = make_unit()
    activity = make_activity()
    activity.timeslots.append(make_timeslot(start_minute=540, end_minute=540))
    unit.activities.append(activity)
    db.add(unit)

    with pytest.raises(IntegrityError):
        db.flush()


def test_bad_day(db):
    unit = make_unit()
    activity = make_activity()
    activity.timeslots.append(make_timeslot(day=9))
    unit.activities.append(activity)
    db.add(unit)

    with pytest.raises(IntegrityError):
        db.flush()


def test_dup_unit(db):
    db.add(make_unit())
    db.flush()
    db.add(make_unit())

    with pytest.raises(IntegrityError):
        db.flush()


def test_unit_other_year(db):
    db.add(make_unit())
    db.add(Unit(code="TEST1001", name="Test Unit", year=2098))
    db.flush()  # should not raise


def test_dup_activity(db):
    unit = make_unit()
    unit.activities.append(make_activity())
    unit.activities.append(make_activity())
    db.add(unit)

    with pytest.raises(IntegrityError):
        db.flush()


def test_other_activity_num(db):
    unit = make_unit()
    unit.activities.append(make_activity(activity_code="01"))
    unit.activities.append(make_activity(activity_code="02"))
    db.add(unit)
    db.flush()  # should not raise


def test_cascade_delete(db):
    unit = make_unit()
    activity = make_activity()
    activity.timeslots.append(make_timeslot())
    unit.activities.append(activity)
    db.add(unit)
    db.flush()

    db.delete(unit)
    db.flush()

    assert db.scalar(select(func.count()).select_from(Activity)) == 0
    assert db.scalar(select(func.count()).select_from(Timeslot)) == 0
