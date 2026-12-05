"""Workbook HTML: safe local links, bounded tables and empty results."""
import csv
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from html_report import write_html_report
from models import Issue, Record
from localization import Visualization


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            self.scripts.append(attrs)
        for key in ("href", "src"):
            if key in attrs:
                self.targets.append(attrs[key])


class HtmlReportTests(unittest.TestCase):
    def test_document_type_details_preserve_inventories_and_report_language(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tables = root / "tables" / "combined"
            tables.mkdir(parents=True)
            figures = root / "figures" / "combined"
            figures.mkdir(parents=True)
            (figures / "document_types.svg").write_text("chart")
            with (tables / "document_types_by_description.csv").open(
                "w", encoding="utf-8-sig", newline=""
            ) as stream:
                writer = csv.writer(stream, delimiter=";")
                writer.writerow(["sheet_name", "description", "document_type_id", "document_type_label",
                                 "titles", "description_titles_total", "percent_of_description_titles"])
                writer.writerows([
                    ["first", "Archive A", "correspondence", "Correspondence and letters", 1, 2, "50.00"],
                    ["second", "Archive B <source>", "correspondence", "Correspondence and letters", 0, 3, "0.00"],
                ])
            write_html_report(root, "Book.xlsx", {"combined": []}, [], "test", "test", {},
                              visual=Visualization("uk"))
            uk = (root / "report.html").read_text(encoding="utf-8")
            en = (root / "report.en.html").read_text(encoding="utf-8")
            self.assertIn('<figcaption>Згадки типів документів<br><a href="figures/combined/document_types_by_description.html">', uk)
            self.assertIn('document_types_by_description.en.html">Details by inventory</a>', en)
            details = (figures / "document_types_by_description.html").read_text(encoding="utf-8")
            self.assertIn('<a href="../../report.html#scope-0">До головного звіту</a>', details)
            self.assertIn('<h2>Archive A</h2>', details)
            self.assertIn('<h2>Archive B &lt;source&gt;</h2>', details)
            self.assertIn("<td>Листування та листи</td><td>1</td><td>50.00%</td>", details)
            self.assertIn("<td>Листування та листи</td><td>0</td><td>0.00%</td>", details)
            details = (figures / "document_types_by_description.en.html").read_text(encoding="utf-8")
            self.assertIn('<a href="../../report.en.html#scope-0">Back to the main report</a>', details)
            self.assertIn("Correspondence and letters", details)
            self.assertIn('../../tables/combined/document_types_by_description.csv', details)

    def test_each_report_language_uses_its_document_chart(self):
        with tempfile.TemporaryDirectory() as tmp:
            for primary in ("uk", "en"):
                with self.subTest(primary=primary):
                    root = Path(tmp) / primary
                    figures = root / "figures" / "combined"
                    figures.mkdir(parents=True)
                    visual = Visualization(primary)
                    for code in visual.report_languages():
                        suffix = "" if code == primary else f".{code}"
                        (figures / f"document_types{suffix}.svg").write_text("fixture")
                    write_html_report(root, "Book.xlsx", {"combined": []}, [], "test", "test", {}, visual=visual)
                    for code in visual.report_languages():
                        suffix = "" if code == primary else f".{code}"
                        page = (root / f"report{suffix}.html").read_text(encoding="utf-8")
                        parser = Links()
                        parser.feed(page)
                        self.assertEqual([link for link in parser.targets if "document_types" in link],
                                         [f"figures/combined/document_types{suffix}.svg"])

    def test_report_range_uses_configured_bounds_and_valid_intervals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            records = [Record(row, "sheet", str(row), str(row), "Title", "", "", "",
                              "case", None, start_year=start, end_year=end)
                       for row, (start, end) in enumerate(
                           [(1499, 1501), (1850, 1850), (1200, 1600), (1900, 1800)], start=5)]
            page = write_html_report(root, "Dates.xlsx", {"combined": records}, [], "test", "test", {},
                                     visual=Visualization("uk", alternate_languages=False),
                                     year_bounds=(1400, 2099)).read_text(encoding="utf-8")
            self.assertIn("1499–1850", page)

    def test_empty_report_has_no_broken_assets_or_nan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_html_report(root, "Порожня.xlsx", {"combined": []}, [], "test", "test", {},
                                     visual=Visualization("uk", alternate_languages=False))
            page = path.read_text()
            self.assertIn("Не визначено", page)
            self.assertIn("Статичні графіки не створено", page)
            self.assertNotIn("NaN", page)
            parser = Links()
            parser.feed(page)
            self.assertFalse(parser.scripts)
            self.assertFalse([target for target in parser.targets if not target.startswith(("#", "https://"))])

    def test_links_escaping_and_table_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scope = "фонд #1"
            for folder in ("tables", "figures", "reports"):
                (root / folder / scope).mkdir(parents=True)
            table = root / "tables" / scope / "description_summary.csv"
            with table.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, ["description", "cases_in_analysis"], delimiter=";")
                writer.writeheader()
                writer.writerows({"description": f"<опис {i}>", "cases_in_analysis": 1} for i in range(51))
            for name in ("theme_links.html", "terminology_evolution.html", "thematic_categories.svg",
                         "included_and_withdrawn.svg", "geography_russia.html", "geography.html"):
                (root / "figures" / scope / name).write_text("fixture")
            (root / "reports" / scope / "analysis_report.md").write_text("fixture")
            (root / "run_manifest.json").write_text("{}")
            exports = root / "thematic_exports"
            exports.mkdir()
            (exports / 'тема #1 & дані.xlsx').write_text("fixture")
            record = Record(5, "sheet", "1", "1", "Заголовок", "1850", "2", "", "case", None,
                            source_archive="<архів>", source_fond="230")
            record.start_year = record.end_year = 1850
            record.pages = 2
            record.categories = ["a"]
            withdrawn = Record(6, "sheet", "2", "2", "Вибула", "", "", "", "withdrawn", None)
            page = write_html_report(root, '<script>alert(1)</script>.xlsx', {scope: [record, withdrawn]},
                                     [Issue("WARNING", 5, "1", "дата", "", "тест", "sheet")],
                                     "test", "test", {}, visual=Visualization("uk")).read_text()
            self.assertIn("Показано 50 із 51 рядків", page)
            self.assertIn("&lt;опис 0&gt;", page)
            self.assertIn("&lt;архів&gt;", page)
            self.assertIn("1850–1850", page)
            self.assertIn("Включено до аналізу: 1 · Вибулі записи: 1</p><h3>Графіки", page)
            self.assertNotIn("included_and_withdrawn", page)
            self.assertNotIn("geography_russia.html", page)
            map_url = f"figures/{quote(scope, safe='')}/geography.html"
            self.assertIn(
                f'<li>Географія (<a href="{map_url}#south">Південь України</a>'
                f' · <a href="{map_url}#europe">Європа</a>'
                f' · <a href="{map_url}#all">Усі точки</a>)</li>', page,
            )
            parser = Links()
            parser.feed(page)
            self.assertFalse(parser.scripts)
            for target in parser.targets:
                if not target.startswith(("#", "https://")):
                    self.assertTrue((root / unquote(target.split("#", 1)[0])).is_file(), target)
            self.assertTrue(any("%23" in target for target in parser.targets))
            self.assertTrue(any(target.endswith(".svg") for target in parser.targets))


if __name__ == "__main__":
    unittest.main()
