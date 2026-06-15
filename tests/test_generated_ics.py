from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def read_ics(name):
    return (DIST / name).read_text(encoding="utf-8")


def components(text):
    chunks = []
    current = []
    in_event = False
    for line in text.splitlines():
        if line == "BEGIN:VEVENT":
            in_event = True
            current = [line]
        elif line == "END:VEVENT" and in_event:
            current.append(line)
            chunks.append(current)
            current = []
            in_event = False
        elif in_event:
            current.append(line)
    return chunks


def prop_lines(text, name):
    prefix = f"{name}:"
    return [line for line in text.splitlines() if line.startswith(prefix)]


def prop_value(event_lines, name):
    prefix = f"{name}:"
    for line in event_lines:
        if line.startswith(prefix):
            return line[len(prefix):]
    raise AssertionError(f"Missing {name} in event: {event_lines}")


class GeneratedIcsTest(unittest.TestCase):
    def test_every_generated_calendar_has_stable_unique_uids_and_standard_metadata(self):
        for path in sorted(DIST.glob("*.ics")):
            with self.subTest(path=path.name):
                text = path.read_text(encoding="utf-8")
                self.assertIn("VERSION:2.0", text)
                self.assertIn("PRODID:-//Kaze//Calendar Generator//CN", text)
                self.assertIn("CALSCALE:GREGORIAN", text)
                self.assertIn("X-WR-CALNAME:", text)
                self.assertIn("X-WR-TIMEZONE:Asia/Shanghai", text)

                events = components(text)
                uids = [prop_value(event, "UID") for event in events]
                self.assertEqual(len(uids), len(set(uids)), f"{path.name} has duplicate UIDs")
                self.assertFalse(
                    any(any(ord(char) > 127 for char in uid) for uid in uids),
                    f"{path.name} has non-ASCII UIDs",
                )

                for event in events:
                    self.assertTrue(prop_value(event, "DTSTAMP").endswith("Z"))
                    self.assertTrue(prop_value(event, "LAST-MODIFIED").endswith("Z"))
                    self.assertEqual(prop_value(event, "SEQUENCE"), "0")
                    self.assertEqual(prop_value(event, "TRANSP"), "TRANSPARENT")

    def test_combined_lunar_date_ganzhi_calendar_is_generated_with_daily_stable_uids(self):
        text = read_ics("lunar_date_ganzhi.ics")
        self.assertIn("X-WR-CALNAME:农历日期+天干地支", text)

        events = components(text)
        self.assertEqual(len(events), 1095)
        first = events[0]
        self.assertEqual(prop_value(first, "SUMMARY"), "腊月初二 / 甲辰龙年 丙子月 庚午日")
        self.assertEqual(prop_value(first, "DTSTART;VALUE=DATE"), "20250101")
        self.assertEqual(prop_value(first, "UID"), "20250101-lunar_date_ganzhi@kaze.calendar.github")

    def test_combined_xingxiu_moon_calendar_is_generated_with_daily_stable_uids(self):
        text = read_ics("xingxiu_moon_phases.ics")
        self.assertIn("X-WR-CALNAME:星宿+月相", text)

        events = components(text)
        self.assertEqual(len(events), 1095)
        first = events[0]
        self.assertEqual(prop_value(first, "SUMMARY"), "西方白虎.参水猿 🌒 娥眉月")
        self.assertEqual(prop_value(first, "DTSTART;VALUE=DATE"), "20250101")
        self.assertEqual(prop_value(first, "UID"), "20250101-xingxiu_moon_phase@kaze.calendar.github")

    def test_anniversary_uids_use_stable_config_ids_instead_of_titles(self):
        text = read_ics("anniversaries.ics")
        events = components(text)

        self.assertEqual(prop_value(events[0], "SUMMARY"), "🎂 某个重要的纪念日 (第2年)")
        self.assertEqual(prop_value(events[0], "UID"), "20250618-anniv_important_day@kaze.calendar.github")
        self.assertEqual(prop_value(events[1], "SUMMARY"), "🎂 程序员节 (第11年)")
        self.assertEqual(prop_value(events[1], "UID"), "20251024-anniv_programmers_day@kaze.calendar.github")


if __name__ == "__main__":
    unittest.main()
