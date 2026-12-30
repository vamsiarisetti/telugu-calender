import re
from collections import Counter

try:
    with open("docs/vratam.ics", "r", encoding="utf-8") as f:
        content = f.read()

    events = re.findall(r"SUMMARY:(.*?)\nDESCRIPTION:(.*?)\n", content, re.DOTALL)
    dates = re.findall(r"DTSTART;VALUE=DATE:(\d{8})", content)

    print(f"✅ Calendar verified: docs/vratam.ics")
    print(f"Total Events Found: {len(events)}")

    # Count by type
    summaries = [e[0].strip() for e in events]
    counts = Counter(summaries)
    print("\nEvent breakdown:")
    for name, count in counts.items():
        print(f"  - {name}: {count} occurrences")

    # Show first 5 and last 5 events
    print("\nSample Upcoming Dates (First 5):")
    for i in range(min(5, len(events))):
        date_str = f"{dates[i][:4]}-{dates[i][4:6]}-{dates[i][6:]}"
        desc = events[i][1].replace("\\n", " | ").strip()
        print(f"  [{date_str}] {events[i][0].strip()} ({desc})")

    print("\nSample Future Dates (Last 5):")
    for i in range(max(0, len(events)-5), len(events)):
        date_str = f"{dates[i][:4]}-{dates[i][4:6]}-{dates[i][6:]}"
        desc = events[i][1].replace("\\n", " | ").strip()
        print(f"  [{date_str}] {events[i][0].strip()} ({desc})")

except FileNotFoundError:
    print("❌ Error: docs/vratam.ics not found. Did you run generate_calendar.py?")