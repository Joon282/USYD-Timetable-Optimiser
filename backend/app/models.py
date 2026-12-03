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

    id: Mapped[int] = mapped_column(primary_key=True)
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id"), index=True)
    type: Mapped[str] = mapped_column(String(20))
    activity_code: Mapped[str] = mapped_column(String(20))
    semester: Mapped[int]
    mode: Mapped[str] = mapped_column(String(20))
    campus: Mapped[str] = mapped_column(String(20))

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
    day: Mapped[int]           
    start_minute: Mapped[int]  
    end_minute: Mapped[int]
    location: Mapped[str | None] = mapped_column(String(100))
    weeks: Mapped[str | None] = mapped_column(String(100))

    activity: Mapped["Activity"] = relationship(back_populates="timeslots")