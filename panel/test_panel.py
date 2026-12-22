import unittest
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

import panel

NOW = datetime(2026, 12, 22, 12, tzinfo=timezone.utc)


def repos(**changes):
    items = [{"name": n, "private": False, "pushed_at": "2026-10-12T18:54:04Z"} for n, _, _ in panel.PORTS]
    for item in items:
        item.update(changes.get(item["name"].replace("-", "_"), {}))
    return items


class Light(unittest.TestCase):
    def test_each_threshold(self):
        for days, wanted in [(0, "blink"), (6, "blink"), (7, "green"), (89, "green"), (90, "amber"), (364, "amber"), (365, "off")]:
            self.assertEqual(panel.light(NOW - timedelta(days=days), NOW), wanted, days)


class When(unittest.TestCase):
    def test_day_for_recent_and_year_for_old(self):
        self.assertEqual(panel.when(datetime(2026, 7, 9, tzinfo=timezone.utc), NOW), "Jul 9")
        self.assertEqual(panel.when(datetime(2025, 9, 23, tzinfo=timezone.utc), NOW), "Sep 2025")


class Repos(unittest.TestCase):
    def test_a_private_repo_is_refused(self):
        with self.assertRaisesRegex(SystemExit, "sentryd"):
            panel.last_pushes(repos(sentryd={"private": True}))

    def test_a_missing_repo_is_refused(self):
        with self.assertRaisesRegex(SystemExit, "Nexus"):
            panel.last_pushes(repos()[:-1])

    def test_other_repos_are_ignored(self):
        extra = {"name": "something-else", "private": True, "pushed_at": "2026-12-01T00:00:00Z"}
        self.assertNotIn("something-else", panel.last_pushes([*repos(), extra]))


class Drawing(unittest.TestCase):
    def test_valid_svg_with_every_port(self):
        for name, picture in panel.draw(panel.last_pushes(repos()), NOW).items():
            root = ET.fromstring(picture)
            texts = [t.text for t in root.iter("{http://www.w3.org/2000/svg}text")]
            for _, label, _ in panel.PORTS:
                self.assertIn(label, texts, name)
            self.assertEqual(picture.count('class="led green"'), len(panel.PORTS))

    def test_a_quiet_day_changes_nothing(self):
        pushes = panel.last_pushes(repos())
        self.assertEqual(panel.draw(pushes, NOW), panel.draw(pushes, NOW + timedelta(days=1)))


if __name__ == "__main__":
    unittest.main()
