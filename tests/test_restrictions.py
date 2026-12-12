import unittest

from restrictions import SOURCES, title_matches


class RestrictionTests(unittest.TestCase):
    def test_historical_wording_and_original_evidence(self):
        positives = (
            ("Перенесення цензурування газети", "uk", "restriction_censorship", "цензурування"),
            ("Заборона друкування книжок українською мовою", "uk", "restriction_language",
             "Заборона друкування книжок українською мовою"),
            ("Установление негласного надзора", "ru", "restriction_surveillance", "негласного надзора"),
            ("Арест политических заключённых", "ru", "restriction_coercion", "Арест политических заключённых"),
            ("Заборонено в’їзд у губернію", "uk", "restriction_movement", "Заборонено в’їзд"),
        )
        for title, language, category, form in positives:
            with self.subTest(title=title):
                record = title_matches(title, language, SOURCES)
                self.assertIn({category: [form]}, [match.matches for match in record[category]])

    def test_incidental_or_ambiguous_mentions(self):
        for title in (
            "Обмеження виготовлення печаток",
            "Заборона носити мундири, згадано осіб, які повернулися із Сербії",
            "Відправлення жінки до її чоловіка, засланого на поселення",
            "Листування з редактором газети про відмову щодо їх видання",
            "Листування з цензурним комітетом",
        ):
            with self.subTest(title=title):
                self.assertFalse(title_matches(title, "uk", SOURCES))

    def test_disabled_categories_and_unsupported_languages(self):
        title = "Установление негласного надзора"
        self.assertFalse(title_matches(title, "en", SOURCES))
        self.assertFalse(title_matches(title, "ru", {"restriction_censorship"}))

    def test_distinct_forms_of_state_control(self):
        for title, expected in (
            ("Про встановлення гласного нагляду за поселенцем", {"overt"}),
            ("Про видачу свідоцтв щодо політичної благонадійності", {"loyalty"}),
            ("Про заборону вистав і громадських розваг напередодні свят", {"public"}),
            ("Про постановку забороненої драми", {"censorship"}),
            ("Про засуджених до заслання до Сибіру за крадіжки", {"penal"}),
            ("Про висилку до Сибіру міщанина за скоєну ним крадіжку", {"penal"}),
            ("Про заслання до Сибіру матроса", {"exile"}),
            ("Об административной высылке за границу", {"administrative"}),
            ("О запрещении разным лицам пребывания в городе", {"movement"}),
            ("О гласном полицейском надзоре и негласном надзоре", {"overt", "surveillance"}),
            ("Про технічний нагляд і санітарний огляд", set()),
        ):
            with self.subTest(title=title):
                language = "ru" if title.startswith("О") else "uk"
                self.assertEqual(set(title_matches(title, language, SOURCES)),
                                 {"restriction_" + key for key in expected})
