from datetime import datetime, timedelta
import pytz
import re
from utils.constants import URGENCY_LEVELS, WEEKDAYS_AZ

BAKU_TZ = pytz.timezone("Asia/Baku")


def now_baku() -> datetime:
    return datetime.now(BAKU_TZ)


def format_datetime(dt, fmt: str = "%d.%m.%Y %H:%M") -> str:
    if dt is None:
        return "—"
    try:
        if hasattr(dt, "to_datetime"):
            dt = dt.to_datetime(BAKU_TZ)
        if hasattr(dt, "tzinfo") and dt.tzinfo is None:
            dt = BAKU_TZ.localize(dt)
        return dt.strftime(fmt)
    except Exception:
        return "—"


def format_date(dt) -> str:
    return format_datetime(dt, "%d.%m.%Y")


def generate_time_slots(start: str, end: str, interval_min: int, breaks: list) -> list:
    def to_minutes(t):
        h, m = map(int, t.split(":"))
        return h * 60 + m

    def to_str(minutes):
        return f"{minutes // 60:02d}:{minutes % 60:02d}"

    start_m      = to_minutes(start)
    end_m        = to_minutes(end)
    break_ranges = [(to_minutes(b["baslama"]), to_minutes(b["bitme"])) for b in breaks]

    slots, current = [], start_m
    while current + interval_min <= end_m:
        if not any(bs <= current < be for bs, be in break_ranges):
            slots.append(to_str(current))
        current += interval_min
    return slots


def truncate_text(text: str, max_len: int = 100) -> str:
    if not text:
        return ""
    return text if len(text) <= max_len else text[:max_len].rstrip() + "..."


def clean_phone(phone: str) -> str:
    return re.sub(r"[\s\-\(\)]", "", phone or "")


def validate_phone(phone: str) -> bool:
    return bool(re.match(r"^\+994[0-9]{9}$", clean_phone(phone)))


def validate_email(email: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email or ""))


def get_urgency_info(level: str) -> dict:
    return URGENCY_LEVELS.get(level, URGENCY_LEVELS["hekim"])


def get_urgency_color(level: str) -> str:
    return get_urgency_info(level)["color"]


def weekday_az(key: str) -> str:
    return WEEKDAYS_AZ.get(key, key)


def get_weekday_key(dt: datetime) -> str:
    keys = ["bazar_ertesi", "cerse", "cersebe", "cemse", "cume", "senbe", "bazar"]
    return keys[dt.weekday()]


DISCLAIMER_TEXT = (
    "Bu tətbiq tibbi diaqnoz qoymur. "
    "Göstərilən məlumatlar yalnız ilkin istiqamətləndirmə məqsədi daşıyır. "
    "Hər hansı sağlamlıq problemi üçün mütləq həkimə müraciət edin."
)