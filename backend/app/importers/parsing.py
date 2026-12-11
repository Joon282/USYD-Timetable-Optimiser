from datetime import date
import re

_DURATION_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(hrs?|hours?|mins?|minutes?)")
_DATE_RE = re.compile(r"(\d{1,2})/(\d{1,2})(?:-(\d{1,2})/(\d{1,2}))?")  # e.g. 6/8-24/9 or 8/10
_SESSION_RE = re.compile(r"S(\d)")

def parse_duration(duration: str, min_minutes: int = 15, max_minutes: int = 480) -> int:
    # 2 hrs' -> 120. '1.5 hrs' -> 90. '50 mins' -> 50.
    if not duration or not duration.strip():
        raise ValueError("Duration string is empty.")
    m = _DURATION_RE.fullmatch(duration.strip().lower())
    if not m:
        raise ValueError(f"Invalid duration: {duration!r}. Expected e.g. '2 hrs' or '90 mins'.")
    value, unit = float(m.group(1)), m.group(2)
    minutes = round(value * 60) if unit.startswith("h") else round(value)
    if not (min_minutes <= minutes <= max_minutes):
        raise ValueError(f"Duration {duration!r} ({minutes} mins) is outside {min_minutes}-{max_minutes} mins.")
    return minutes

def parse_semester(session: str) -> int:
    m = _SESSION_RE.match(session.strip().upper())
    if not m:
        raise ValueError(f"Cannot get semester from session: {session!r}")
    return int(m.group(1))

def parse_time(time : str) -> int:
    if not time:
        raise ValueError("Time string is empty.")
    try:
        hours, minutes = map(int, time.strip().split(':'))
    except ValueError:
        raise ValueError(f"Invalid time format: {time}. Expected format is 'HH:MM'.")
    if (hours < 0 or hours > 23) or (minutes < 0 or minutes > 59):
        raise ValueError(f"Invalid time value: {time}. Hours must be between 0-23 and minutes between 0-59.")
    return hours * 60 + minutes

def parse_day(day : str) -> int:
    if not day:
        raise ValueError("Day string is empty.")
    day = day.strip().lower()
    days = {
        "mon" : 0,
        "tue" : 1,
        "wed" : 2,
        "thu" : 3,
        "fri" : 4,
        "sat" : 5,
        "sun" : 6,
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6
    }
    if day not in days:
        raise ValueError(f"Invalid day: {day}. Expected one of: {', '.join(days.keys())}.")
    return days[day]

def parse_class_code(code: str) -> dict:
    if not code or not code.strip():
        raise ValueError("Class code string is empty.")
    parts = code.strip().split("-")
    if len(parts) != 4 or not all(parts):
        raise ValueError(f"Invalid class code: {code!r}. Expected UNIT-SESSION-MODE-CAMPUS.")
    unit, session, mode, campus_code = parts
    return {"unit": unit, "session": session, "mode": mode, "campus_code": campus_code}

def check_date(day: int, month: int) -> tuple[int, int]:
    try:
        date(2024, month, day)  
    except ValueError:
        raise ValueError(f"Invalid date: {day}/{month}.")
    return month, day


def parse_dates(dates: str) -> str:
    if dates is None or not dates.strip():
        raise ValueError("Dates string is empty.")
    blocks = []
    parts = dates.strip().split(",")
    for part in parts:
        part = part.strip()
        m = _DATE_RE.fullmatch(part)
        if not m:
            raise ValueError(f"Invalid date block: {part!r}. Expected 'D/M' or 'D/M-D/M'.")
        d1, m1, d2, m2 = m.groups()
        start = check_date(int(d1), int(m1))
        if d2 is not None:
            end = check_date(int(d2), int(m2))
            if end < start: 
                raise ValueError(f"Invalid range {part!r}: end is before start.")
        blocks.append(part)
    return ",".join(blocks)
                
