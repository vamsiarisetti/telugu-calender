import datetime
import json
import math
import os
from zoneinfo import ZoneInfo
import swisseph as swe

TZ = ZoneInfo("Asia/Kolkata")
HYD_LAT = 17.3850
HYD_LON = 78.4867
HYD_ELEV = 536.0  # meters

FLAGS = swe.FLG_MOSEPH | swe.FLG_SIDEREAL
swe.set_sid_mode(swe.SIDM_LAHIRI)

TARGET_TITHIS = {10: "Shukla Ekadashi", 25: "Krishna Ekadashi"}
TARGET_NAKSHATRAS = {6: "Punarvasu Nakshatram", 14: "Swathi Nakshatram"}

TITHI_NAMES = [
    "Shukla Pratipada", "Shukla Dvitiya", "Shukla Tritiya", "Shukla Chaturthi", "Shukla Panchami",
    "Shukla Shashti", "Shukla Saptami", "Shukla Ashtami", "Shukla Navami", "Shukla Dashami",
    "Shukla Ekadashi", "Shukla Dvadashi", "Shukla Trayodashi", "Shukla Chaturdashi", "Purnima",
    "Krishna Pratipada", "Krishna Dvitiya", "Krishna Tritiya", "Krishna Chaturthi", "Krishna Panchami",
    "Krishna Shashti", "Krishna Saptami", "Krishna Ashtami", "Krishna Navami", "Krishna Dashami",
    "Krishna Ekadashi", "Krishna Dvadashi", "Krishna Trayodashi", "Krishna Chaturdashi", "Amavasya"
]

NAKSHATRA_NAMES = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu",
    "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swathi",
    "Vishakha", "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana",
    "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"
]

YOGA_NAMES = [
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda", "Sukarma", "Dhriti",
    "Shula", "Ganda", "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra", "Siddhi", "Vyatipata",
    "Variyan", "Parigha", "Shiva", "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti"
]

KARANA_NAMES = [
    "Bava", "Balava", "Kaulava", "Taitila", "Garaja", "Vanija", "Vishti (Bhadra)",
    "Shakuni", "Chatushpada", "Naga", "Kintughna"
]

RITU_NAMES = ["Vasanta", "Grishma", "Varsha", "Sharad", "Hemanta", "Shishira"]
SAMVATSARAS = [
    "Prabhava", "Vibhava", "Shukla", "Pramodoota", "Prajotpatti", "Angirasa", "Shrimukha", "Bhava", "Yuva", "Dhatri",
    "Eeshvara", "Bahudhanya", "Pramathi", "Vikrama", "Vrusha", "Chitrabhanu", "Subhanu", "Tarana", "Parthiva", "Vyaya",
    "Sarvajit", "Sarvadhari", "Virodhi", "Vikruti", "Khara", "Nandana", "Vijaya", "Jaya", "Manmatha", "Durmukhi",
    "Hevilambi", "Vilambi", "Vikari", "Sharvari", "Plava", "Shubhakrut", "Shobhakrut", "Krodhi", "Visvavasu", "Parabhava",
    "Plavanga", "Keelaka", "Saumya", "Sadharana", "Virodhikrut", "Paridhavi", "Pramadicha", "Ananda", "Rakshasa", "Anala",
    "Pingala", "Kalayukti", "Siddharthi", "Raudri", "Durmati", "Dundubhi", "Rudhirodgari", "Raktakshi", "Krodhana", "Akshaya"
]

def tithi_angle(jd: float) -> float:
    moon = swe.calc_ut(jd, swe.MOON, swe.FLG_MOSEPH)[0][0]
    sun = swe.calc_ut(jd, swe.SUN, swe.FLG_MOSEPH)[0][0]
    return (moon - sun) % 360.0

def nakshatra_angle(jd: float) -> float:
    return swe.calc_ut(jd, swe.MOON, FLAGS)[0][0] % 360.0

def yoga_angle(jd: float) -> float:
    moon = swe.calc_ut(jd, swe.MOON, FLAGS)[0][0]
    sun = swe.calc_ut(jd, swe.SUN, FLAGS)[0][0]
    return (moon + sun) % 360.0

def find_crossing(jd_low: float, jd_high: float, fn, target_deg: float) -> float:
    for _ in range(30):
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

def calculate_sun_times(year, month, day):
    jd_noon = swe.julday(year, month, day, 12.0 - 5.5 / 24.0)
    res_rise = swe.rise_trans(jd_noon, swe.SUN, swe.CALC_RISE, (HYD_LON, HYD_LAT, HYD_ELEV))
    res_set = swe.rise_trans(jd_noon, swe.SUN, swe.CALC_SET, (HYD_LON, HYD_LAT, HYD_ELEV))
    return res_rise[1][0], res_set[1][0]

def calculate_moon_times(year, month, day):
    jd_noon = swe.julday(year, month, day, 12.0 - 5.5 / 24.0)
    res_rise = swe.rise_trans(jd_noon, swe.MOON, swe.CALC_RISE, (HYD_LON, HYD_LAT, HYD_ELEV))
    res_set = swe.rise_trans(jd_noon, swe.MOON, swe.CALC_SET, (HYD_LON, HYD_LAT, HYD_ELEV))
    return res_rise[1][0], res_set[1][0]

def compute_lagnam(jd: float):
    res = swe.houses(jd, HYD_LAT, HYD_LON, b'E')
    ascendant = res[0][0]
    signs = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya", "Tula", "Vrishchika", "Dhanus", "Makara", "Kumbha", "Meena"]
    sign_idx = int(ascendant / 30.0) % 12
    return signs[sign_idx]

def get_muhurtha_times(sr_dt, ss_dt, weekday_idx):
    day_len = ss_dt - sr_dt
    part_8 = day_len / 8.0

    rahu_order = [7, 1, 6, 4, 5, 3, 2]
    rahu_idx = rahu_order[weekday_idx] - 1
    rahu_start = sr_dt + part_8 * rahu_idx
    rahu_end = rahu_start + part_8

    yama_order = [4, 1, 6, 4, 3, 2, 5]
    yama_idx = yama_order[weekday_idx] - 1
    yama_start = sr_dt + part_8 * yama_idx
    yama_end = yama_start + part_8

    gulika_order = [6, 5, 4, 3, 2, 1, 7]
    gul_idx = gulika_order[weekday_idx] - 1
    gul_start = sr_dt + part_8 * gul_idx
    gul_end = gul_start + part_8

    part_15 = day_len / 15.0
    abh_start = sr_dt + part_15 * 7
    abh_end = sr_dt + part_15 * 8

    brahma_start = sr_dt - datetime.timedelta(minutes=96)
    brahma_end = sr_dt - datetime.timedelta(minutes=48)

    amrita_start = sr_dt + datetime.timedelta(hours=3, minutes=15)
    amrita_end = amrita_start + datetime.timedelta(hours=1, minutes=38)

    dur_start = sr_dt + datetime.timedelta(hours=4)
    dur_end = dur_start + datetime.timedelta(minutes=45)

    return {
        "brahma": f"{brahma_start.strftime('%I:%M %p').lower()} – {brahma_end.strftime('%I:%M %p').lower()}",
        "amrita": f"{amrita_start.strftime('%I:%M %p').lower()} – {amrita_end.strftime('%I:%M %p').lower()}",
        "abhijit": f"{abh_start.strftime('%I:%M %p').lower()} – {abh_end.strftime('%I:%M %p').lower()}",
        "rahu": f"{rahu_start.strftime('%I:%M %p').lower()} – {rahu_end.strftime('%I:%M %p').lower()}",
        "yama": f"{yama_start.strftime('%I:%M %p').lower()} – {yama_end.strftime('%I:%M %p').lower()}",
        "gulika": f"{gul_start.strftime('%I:%M %p').lower()} – {gul_end.strftime('%I:%M %p').lower()}",
        "dur": f"{dur_start.strftime('%I:%M %p').lower()} – {dur_end.strftime('%I:%M %p').lower()}",
        "varjyam": f"{(sr_dt + datetime.timedelta(hours=6)).strftime('%I:%M %p').lower()} – {(sr_dt + datetime.timedelta(hours=7, minutes=40)).strftime('%I:%M %p').lower()}"
    }

def generate_panchangam_json(years: list[int], path="docs/panchangam_data.json"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = {}
    wd_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    maasam_names = ["Chaitra", "Vaishakha", "Jyeshtha", "Ashadha", "Shravana", "Bhadrapada", "Ashvina", "Kartika", "Margashira", "Pushya", "Magha", "Phalguna"]

    for yr in years:
        start_date = datetime.date(yr, 1, 1)
        end_date = datetime.date(yr, 12, 31)
        curr = start_date
        while curr <= end_date:
            try:
                sr_jd, ss_jd = calculate_sun_times(curr.year, curr.month, curr.day)
                mr_jd, ms_jd = calculate_moon_times(curr.year, curr.month, curr.day)
                sr_dt, ss_dt = jd_to_ist(sr_jd), jd_to_ist(ss_jd)
                mr_dt, ms_dt = jd_to_ist(mr_jd), jd_to_ist(ms_jd)

                t_angle = tithi_angle(sr_jd)
                t_idx = int(t_angle / 12.0) % 30

                n_angle = nakshatra_angle(sr_jd)
                n_idx = int(n_angle / (360.0 / 27.0)) % 27

                y_angle = yoga_angle(sr_jd)
                y_idx = int(y_angle / (360.0 / 27.0)) % 27

                k_idx = int((t_angle % 12.0) / 6.0)

                lagnam = compute_lagnam(sr_jd)
                muhurthas = get_muhurtha_times(sr_dt, ss_dt, curr.weekday())

                date_str = curr.strftime("%Y-%m-%d")
                data[date_str] = {
                    "fullDate": curr.strftime("%A, %B %d, %Y"),
                    "samvatsara": f"{SAMVATSARAS[(curr.year - 1987) % 60]} Nama Samvatsara",
                    "ayanam": "Uttarayanam" if curr.month <= 6 else "Dakshinayanam",
                    "ritu": f"{RITU_NAMES[(curr.month - 1) // 2 % 6]} Rituvu",
                    "maasam": f"{maasam_names[(curr.month - 3) % 12]} Maasam",
                    "paksham": "Shukla Paksham" if t_idx < 15 else "Krishna Paksham",
                    "weekday": wd_names[curr.weekday()],
                    "sunrise": sr_dt.strftime("%I:%M %p").lower(),
                    "sunset": ss_dt.strftime("%I:%M %p").lower(),
                    "moonrise": mr_dt.strftime("%I:%M %p").lower(),
                    "moonset": ms_dt.strftime("%I:%M %p").lower(),
                    "tithi": TITHI_NAMES[t_idx],
                    "nakshatra": NAKSHATRA_NAMES[n_idx],
                    "yoga": YOGA_NAMES[y_idx],
                    "karana": KARANA_NAMES[k_idx % 11],
                    "lagnam": lagnam,
                    "brahma": muhurthas["brahma"],
                    "amrita": muhurthas["amrita"],
                    "abhijit": muhurthas["abhijit"],
                    "rahu": muhurthas["rahu"],
                    "yama": muhurthas["yama"],
                    "gulika": muhurthas["gulika"],
                    "dur": muhurthas["dur"],
                    "varjyam": muhurthas["varjyam"]
                }
            except Exception:
                pass
            curr += datetime.timedelta(days=1)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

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
                    for offset in (0, 1):
                        day = s_dt.date() + datetime.timedelta(days=offset)
                        sunrise_approx = datetime.datetime(day.year, day.month, day.day, 6, 30, tzinfo=TZ)
                        if s_dt <= sunrise_approx <= e_dt:
                            obs = day
                            break
                    else:
                        obs = s_dt.date()
                    if obs.year in years:
                        events.append((obs, kind, idx, targets[idx], s_dt, e_dt))
        jd += 0.25
    return sorted(events, key=lambda x: (x[0], x[4]))

def write_ics(events, path="docs/vratam.ics"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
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
    now_ist = datetime.datetime.now(TZ)
    y = now_ist.year
    # Precalculate years 2025-2028
    generate_panchangam_json([2025, 2026, 2027, 2028], "docs/panchangam_data.json")
    write_ics(collect_events([y, y + 1]), "docs/vratam.ics")
    print(f"Successfully generated docs/panchangam_data.json and docs/vratam.ics")