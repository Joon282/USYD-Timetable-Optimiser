import argparse
import csv
from pathlib import Path

from sqlalchemy.orm import Session
from sqlalchemy import select

from app.db import SessionLocal
from app.importers.parsing import (
    parse_class_code, parse_day, parse_dates, parse_duration,
    parse_semester, parse_time,
)
from app.models import Activity, Timeslot, Unit

REQUIRED = (
    "class_code", "unit_name", "year", "activity_type", "group", "activity",
    "day", "start", "duration", "campus", "location", "dates",
)

MAX_LEN = {
    "unit_code": 10, "unit_name": 200, "session": 10, "mode": 10,
    "campus_code": 10, "campus": 50, "activity_type": 20,
    "group_name": 20, "activity_code": 10, "location": 200, "dates": 200,
}


def parse_row(row: dict) -> dict:
    for key in REQUIRED:
        value = row.get(key)
        if value is None or not value.strip():
            raise ValueError(f"missing value for '{key}'")

    code = parse_class_code(row["class_code"])
    try:
        year = int(row["year"])
    except ValueError:
        raise ValueError(f"invalid year: {row['year']!r}")

    start = parse_time(row["start"])
    end = start + parse_duration(row["duration"])
    if end > 24 * 60:
        raise ValueError(f"class ends after midnight (start {row['start']!r}, duration {row['duration']!r})")
    clean = {
        "unit_code": code["unit"],
        "unit_name": row["unit_name"].strip(),
        "year": year,
        "session": code["session"],
        "semester": parse_semester(code["session"]),
        "mode": code["mode"],
        "campus_code": code["campus_code"],
        "campus": row["campus"].strip(),
        "activity_type": row["activity_type"].strip(),
        "group_name": row["group"].strip(),
        "activity_code": row["activity"].strip(),
        "day": parse_day(row["day"]),
        "start_minute": start,
        "end_minute": end,
        "location": row["location"].strip(),
        "dates": parse_dates(row["dates"]),
    }

    for key, limit in MAX_LEN.items():
        if len(clean[key]) > limit:
            raise ValueError(f"'{key}' is too long ({len(clean[key])} > {limit} characters)")
    return clean


def read_rows(csv_path: Path) -> tuple[list[dict], list[str]]:
    rows: list[dict] = []
    errors: list[str] = []

    if not csv_path.is_file():
        errors.append(f"File not found: {csv_path}")
        return rows, errors

    try:
        with open(csv_path, mode="r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            missing = set(REQUIRED) - set(reader.fieldnames or [])
            if missing:
                for m in sorted(missing):
                    errors.append(f"Missing required column: {m}")
                return rows, errors

            for line_number, row in enumerate(reader, start=2):
                if None in row:
                    errors.append(f"Line {line_number}: too many columns")
                    continue
                try:
                    rows.append(parse_row(row))
                except ValueError as e:
                    errors.append(f"Line {line_number}: {e}")
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        errors.append(f"Error reading {csv_path}: {e}")

    return rows, errors


def load_rows(db: Session, rows: list[dict]) -> None:
    for row in rows:
        unit = db.scalar(select(Unit).where(Unit.code == row["unit_code"], Unit.year == row["year"]))
        if unit is None:
            unit = Unit(code=row["unit_code"], name=row["unit_name"], year=row["year"])
            db.add(unit)
            db.flush()
        activity = db.scalar(select(Activity).where(Activity.unit_id == unit.id,
                                                    Activity.group_name == row["group_name"],
                                                    Activity.activity_code == row["activity_code"],
                                                    Activity.session == row["session"],
                                                    Activity.mode == row["mode"],
                                                    Activity.campus_code == row["campus_code"]))
        if activity is None:
            activity = Activity(
                unit_id=unit.id,
                type=row["activity_type"],
                group_name=row["group_name"],
                activity_code=row["activity_code"],
                session=row["session"],
                semester=row["semester"],
                mode=row["mode"],
                campus_code=row["campus_code"],
                campus=row["campus"],
            )
            db.add(activity)
            db.flush()

        timeslot = db.scalar(
        select(Timeslot).where(
            Timeslot.activity_id == activity.id,
            Timeslot.day == row["day"],
            Timeslot.start_minute == row["start_minute"],
            Timeslot.end_minute == row["end_minute"],
            Timeslot.location == row["location"],
            Timeslot.dates == row["dates"],
        ))

        if timeslot is None:
            timeslot = Timeslot(
            activity_id=activity.id,
            day=row["day"],
            start_minute=row["start_minute"],
            end_minute=row["end_minute"],
            location=row["location"],
            dates=row["dates"],
            )
            db.add(timeslot)



def main() -> int:
    parser = argparse.ArgumentParser(description="Import timetable data from a CSV file.")
    parser.add_argument("csv_path", type=Path, help="path to the CSV file")
    args = parser.parse_args()

    if not args.csv_path.is_file():
        parser.error(f"file not found: {args.csv_path}")

    rows, errors = read_rows(args.csv_path)

    for e in errors:
        print(e)
    print(f"{len(rows)} valid rows, {len(errors)} errors")

    if errors:
        return 1

    with SessionLocal() as db:
        load_rows(db, rows)
        db.commit()
    print("Import complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())