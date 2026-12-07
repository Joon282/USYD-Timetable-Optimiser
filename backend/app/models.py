from sqlalchemy import ForeignKey, String, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db import Base


class Unit(Base):
    __tablename__ = "units"
    __table_args__ = (UniqueConstraint("code", "year"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(10), index=True)
    name: Mapped[str] = mapped_column(String(200))
    year: Mapped[int]

    activities: Mapped[list["Activity"]] = relationship(
        back_populates="unit", cascade="all, delete-orphan"
    )


class Activity(Base):
    __tablename__ = "activities"
    __table_args__ = (
        UniqueConstraint(
            "unit_id", "session", "mode", "campus_code", "group_name", "activity_code",
            name="uq_activity_identity",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id"), index=True)
    type: Mapped[str] = mapped_column(String(20))            # "Tutorial"
    group_name: Mapped[str] = mapped_column(String(20))      # "Tutorial"
    activity_code: Mapped[str] = mapped_column(String(10))   # "01" (string keeps leading zero)
    session: Mapped[str] = mapped_column(String(10))         # "S2C"
    semester: Mapped[int]                                    # 2
    mode: Mapped[str] = mapped_column(String(10))            # "ND"
    campus_code: Mapped[str] = mapped_column(String(10))     # "CC"
    campus: Mapped[str] = mapped_column(String(50))          # "Camperdown/Darlington, Sydney"

    unit: Mapped["Unit"] = relationship(back_populates="activities")
    timeslots: Mapped[list["Timeslot"]] = relationship(
        back_populates="activity", cascade="all, delete-orphan"
    )


class Timeslot(Base):
    __tablename__ = "timeslots"
    __table_args__ = (
        CheckConstraint("end_minute > start_minute", name="ck_timeslot_times"),
        CheckConstraint("day BETWEEN 0 AND 6", name="ck_timeslot_day"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id"), index=True)
    day: Mapped[int]                 # 0 = Mon ... 6 = Sun
    start_minute: Mapped[int]        # minutes since midnight, 08:00 = 480
    end_minute: Mapped[int]          # start + duration
    location: Mapped[str | None] = mapped_column(String(200))
    dates: Mapped[str | None] = mapped_column(String(200))   # raw text, e.g. "6/8-24/9, 8/10-5/11"

    activity: Mapped["Activity"] = relationship(back_populates="timeslots")