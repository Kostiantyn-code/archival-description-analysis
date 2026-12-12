import unittest

from fond_analysis import chronology_basis
from historical_topics import TOPICS, title_matches
from inventory_vocabulary import inventory_profile
from models import Category, ConceptMatch, Record
from thematic_reports import contributions, period_rows, period_starts


def entry(row, year, categories, blocks):
    return Record(row, "S", str(row), str(row), "Title", "", "", "", "case", None,
                  start_year=year, categories=categories, macroblocks=blocks)


class ThematicReportsTests(unittest.TestCase):
    def test_activities_and_institution_names(self):
        enabled = {topic.category for topic in TOPICS.values()}
        for title, expected in (
            ("Про кількість суден, що прибули до порту", "maritime_shipping"),
            ("Про відкриття комерційного порту", "maritime_ports"),
            ("О постройке парохода", "maritime_shipbuilding"),
            ("Про заснування в с. Богоявленськ сирної фабрики", "economy"),
            ("Про зарахування дітей до міської гімназії", "education"),
            ("Про комплектування пожежних команд", "urban_infrastructure"),
            ("Про стягнення з підрядника неустойки", "economy"),
            ("Про втечу з острогу", "law_and_police"),
            ("Про нагляд за будинками розпусти", "population_and_society"),
        ):
            with self.subTest(title=title):
                language = "ru" if title.startswith("О ") else "uk"
                self.assertIn(expected, title_matches(title, language, enabled))
        for title in (
            "Про відкриття військово-морського суду Миколаївського порту",
            "Лист командира порту щодо призначення писаря",
            "Про влаштування випускників вищих навчальних закладів",
            "Про стягнення доганою з працівника",
            "Про прийом вихованців училища на торгові судна",
            "Про повернення речей, відібраних у будинку розпусти",
        ):
            self.assertFalse(title_matches(title, "uk", enabled), title)
        self.assertFalse(title_matches("Ремонт пристані", "en", enabled))
        self.assertFalse(title_matches("Ремонт пристані", "uk", {"economy"}))

    def test_period_boundaries_empty_intervals_and_section_dates(self):
        categories = [Category("a", "A", "block", 3), Category("b", "B", "block", 3)]
        records = [entry(1, 1860, ["a", "b"], ["block"]), entry(2, 1861, [], []),
                   entry(3, None, ["a"], ["block"]), entry(4, None, [], []),
                   entry(5, 1881, ["b"], ["block"]), entry(6, 1878, [], [])]
        records[0].end_year = 1863
        records[2].section_year = 1861
        records[5].end_year = 1877
        data = period_rows(records, categories, [1861, 1876, 1881], chronology_basis)
        blocks = [r for r in data if r["level"] == "macroblock"]
        self.assertEqual([r["cases"] for r in blocks], [1, 1, 0, 1])
        self.assertEqual([r["total"] for r in blocks], [1, 2, 0, 1])
        self.assertEqual([r["change_pp"] for r in blocks], ["", "-50.00", "", ""])
        self.assertEqual(blocks[1]["from_section"], 1)
        self.assertEqual(blocks[0]["excluded_undated_or_invalid"], 2)
        self.assertEqual(period_rows([], categories, [], chronology_basis), [])
        for bad in ([1861, 1855], [1861, 1861], [True], "1861"):
            with self.assertRaises(ValueError):
                period_starts({"period_starts": bad})

    def test_joint_local_support_and_overlap_with_language_pack(self):
        groups = inventory_profile()["groups"]
        first, second = [next(key for key, group in groups.items() if group["source"].endswith(name))
                         for name in ("damo230.yaml", "damo230_supplement.yaml")]
        records = [entry(i, 1861, ["economy"], ["socioeconomic"]) for i in range(3)]
        for record, keys in zip(records, ([first, second], [first, "finance"], ["finance"])):
            record.subject_matches = {"economy": [ConceptMatch({key: ["term"]}) for key in keys]}
        rows = {row["source"]: row for row in contributions(records)}
        self.assertEqual(rows["damo_total"]["exclusive"], 1)
        self.assertEqual(rows["damo_total"]["supported_without_source"], 2)
        self.assertEqual(rows["damo230.yaml"]["exclusive"], 0)
        self.assertEqual(rows["uk.yaml"]["supported"], 2)
        self.assertEqual(rows["uk.yaml"]["overlap"], 1)
        self.assertEqual(contributions([]), [])
