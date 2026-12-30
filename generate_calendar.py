import datetime
from zoneinfo import ZoneInfo
import swisseph as swe

TZ = ZoneInfo("Asia/Kolkata")
FLAGS = swe.FLG_MOSEPH | swe.FLG_SIDEREAL
swe.set_sid_mode(swe.SIDM_LAHIRI)

TARGET_TITHIS = {10: "Shukla Ekadashi", 25: "Krishna Ekadashi"}
TARGET_NAKSHATRAS = {6: "Punarvasu Nakshatram", 14: "Swathi Nakshatram"}


def tithi_angle(jd: float) -> float:
    moon = swe.calc_ut(jd, swe.MOON, swe.FLG_MOSEPH)[0][0]
    sun = swe.calc_ut(jd, swe.SUN, swe.FLG_MOSEPH)[0][0]
    return (moon - sun) % 360.0


def nakshatra_angle(jd: float) -> float:
    return swe.calc_ut(jd, swe.MOON, FLAGS)[0][0] % 360.0


def find_crossing(jd_low: float, jd_high: float, fn, target_deg: float) -> float:
    for _ in range(30):  # < 1 second accuracy
        mid = (jd_low + jd_high) / 2.0
        diff = (fn(mid) - target_deg + 180.0) % 360.0 - 180.0
        if diff < 0:
            jd_low = mid
        else:
            jd_high = mid
    return (jd_low + jd_high) / 2.0


def jd_to_ist(jd: float) -> datetime.datetime:
    y, m, d, hour = swe.revjul(jd)
    utc_dt = datetime.datetime(y, m, d, tzinfo=datetime.timezone.utc) + datetime.timedelta(hours=hour)
    return utc_dt.astimezone(TZ)


def observance_date(start_dt: datetime.datetime, end_dt: datetime.datetime) -> datetime.date:
    """Assigns the Udaya (sunrise ~6:30 AM IST) date, falling back to start date for short windows."""
    for offset in (0, 1):
        day = start_dt.date() + datetime.timedelta(days=offset)
        sunrise_approx = datetime.datetime(day.year, day.month, day.day, 6, 30, tzinfo=TZ)
        if start_dt <= sunrise_approx <= end_dt:
            return day
    return start_dt.date()


def collect_events(years: list[int]):
    events, last_seen = [], {}
    jd = swe.julday(min(years), 1, 1, 0.0) - 1.0
    end_jd = swe.julday(max(years) + 1, 1, 2, 0.0)
    n_span = 360.0 / 27.0

    while jd < end_jd:
        checks = [
            ("T", int(tithi_angle(jd) // 12.0), TARGET_TITHIS, tithi_angle, 12.0),
            ("N", int(nakshatra_angle(jd) // n_span), TARGET_NAKSHATRAS, nakshatra_angle, n_span),
        ]
        for kind, idx, targets, fn, span in checks:
            if idx in targets:
                s_jd = find_crossing(jd - 1.5, jd, fn, idx * span)
                if abs(s_jd - last_seen.get((kind, idx), -999.0)) > 5.0:
                    e_jd = find_crossing(jd, jd + 1.5, fn, ((idx + 1) * span) % 360.0)
                    last_seen[(kind, idx)] = s_jd
                    s_dt, e_dt = jd_to_ist(s_jd), jd_to_ist(e_jd)
                    obs = observance_date(s_dt, e_dt)
                    if obs.year in years:
                        events.append((obs, kind, idx, targets[idx], s_dt, e_dt))
        jd += 0.25  # 6-hour steps never miss a tithi or nakshatram

    return sorted(events, key=lambda x: (x[0], x[4]))


def write_ics(events, path="docs/vratam.ics"):
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Monthly Panchangam Reminders//EN",
        "X-WR-CALNAME:Ekadashi, Punarvasu & Swathi",
        "X-WR-TIMEZONE:Asia/Kolkata",
    ]
    fmt = "%b %d, %I:%M %p IST"
    for obs, kind, idx, name, s_dt, e_dt in events:
        d_start = obs.strftime("%Y%m%d")
        d_end = (obs + datetime.timedelta(days=1)).strftime("%Y%m%d")
        lines += [
            "BEGIN:VEVENT",
            f"UID:{kind}-{idx}-{d_start}@panchangam.auto",
            f"DTSTART;VALUE=DATE:{d_start}",
            f"DTEND;VALUE=DATE:{d_end}",
            f"SUMMARY:{name}",
            f"DESCRIPTION:Starts: {s_dt.strftime(fmt)}\\nEnds: {e_dt.strftime(fmt)}",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            f"DESCRIPTION:{name} tomorrow",
            "TRIGGER:-PT5H",
            "END:VALARM",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            f"DESCRIPTION:{name} today",
            "TRIGGER:PT6H",
            "END:VALARM",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\r\n".join(lines) + "\r\n")


if __name__ == "__main__":
    y = datetime.datetime.now(TZ).year
    write_ics(collect_events([y, y + 1]))