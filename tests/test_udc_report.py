"""Regression coverage for the workbook verification tables."""

import contextlib
import csv
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import openpyxl
import yaml

import fond_analysis as analysis


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter=";"))


class CountLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "a" and attributes.get("class") == "case-count":
            self.links.append(urlsplit(attributes["href"]))


class UdcReportTests(unittest.TestCase):
    def test_batch_audits_shared_and_legacy_rules_and_language_coverage(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            input_dir = root / "input"
            input_dir.mkdir()
            book = openpyxl.Workbook()
            book.remove(book.active)
            for code, fond in (("en", "Р-1"), ("fr", "К-1"), ("ru", "Т-1")):
                sheet = book.create_sheet(code)
                for row in [
                    ("Archive", "Archive", None, "Language", code),
                    ("Fonds", fond), ("Inventory", "1"),
                    ("No.", "Title", "Dates", "Folios", "Notes"),
                ]:
                    sheet.append(row)
            book["en"].append((1, "Opening a school", 1850, 1))
            book["en"].append((2, "Arrest of a teacher", 1850, 1))
            book["en"].append((None, "Personal files of teachers"))
            book["en"].append((3, "John Smith", 1850, 1))
            book["fr"].append((1, "Une école", 1850, 1))
            book["ru"].append((1, "Дело об открытии училища и негласном надзоре за учащимися", 1850, 1))
            book["ru"].append((2, "Предписание военного губернатора о врачебном осмотре проституток", 1851, 1))
            book.save(input_dir / "source.xlsx")
            book.close()
            output_root = root / "outputs"
            with (
                patch.object(analysis, "INPUT_DIR", input_dir),
                patch.object(analysis, "OUTPUTS_DIR", output_root),
                patch.object(analysis, "ANALYSIS_CONFIG", {"exports": {"enabled": False}}),
                patch.object(analysis, "configure_analysis"),
                patch.object(analysis, "load_dependencies", return_value=(openpyxl, yaml, None)),
                patch.object(analysis, "match_terms", wraps=analysis.match_terms) as terminology,
                patch.object(analysis, "match_geography", wraps=analysis.match_geography) as geography,
                patch.object(analysis, "match_document_types", wraps=analysis.match_document_types) as types,
                contextlib.redirect_stdout(io.StringIO()),
            ):
                analysis.main()
            report = next(output_root.iterdir()) / "source"
            manifest = json.loads((report / "run_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len({row["source_id"] for row in manifest["sources"].values()}), 3)
            self.assertEqual((terminology.call_count, geography.call_count, types.call_count), (6, 6, 6))
            page = (report / "report.html").read_text(encoding="utf-8")
            self.assertIn('href="tables/thematic_evidence.csv"', page)
            self.assertIn("Межі застосування", page)
            self.assertIn("Предмет — політична діяльність", page)
            self.assertNotIn("Named subject: political activity", page)
            self.assertIn("UDC Summary · UDC MRF 2011", page)
            self.assertIn('title="Освіта" aria-label="37 — Освіта">37</a>', page)
            english = (report / "report.en.html").read_text(encoding="utf-8")
            self.assertIn("Named subject: political activity", english)
            self.assertIn("© 2026 Костянтин Картузов", page)
            self.assertIn("Словник української мови в 11 томах", page)
            self.assertIn("https://www.openstreetmap.org/copyright", page)
            self.assertEqual(manifest["udc_alignment"]["tables_edition"], "UDC Summary · UDC MRF 2011")
            markdown = (report / "reports/combined/analysis_report.md").read_text(encoding="utf-8")
            self.assertIn('[37](https://udcsummary.info/php/index.php?lang=uk&tag=3 "Освіта") — Освіта', markdown)
            self.assertIn("[368](https://udcsummary.info/php/index.php?lang=uk&tag=3", markdown)
            self.assertIn("Страхування та спільне покриття ризиків", markdown)
            self.assertIn("Клас УДК не визначено", markdown)
            self.assertIn("Авторство і джерела", markdown)
            self.assertIn("## Методологія тематичної класифікації", markdown)
            self.assertIn('href="#methodology"', page)
            self.assertIn("Методологія тематичної класифікації", page)
            self.assertIn("Thematic classification methodology", english)
            for title in ("Внесок словників у класифікацію", "Зміна тематичної структури за історичними періодами"):
                self.assertIn(title, page)
                self.assertIn(title, markdown)
                self.assertNotIn(title, english)
            self.assertIn("Changes in thematic composition by historical period", english)
            case_dir = report / "figures/combined"
            case_data = (case_dir / "topic_case_data.js").read_text(encoding="utf-8")
            payload = json.loads(case_data.removeprefix("const topicCases = ").strip().removesuffix(";"))
            child_cases = [payload["cases"][index] for index in payload["topics"]["medical_police_supervision"]]
            self.assertEqual([(row["sheet"], row["case"], row["decade"]) for row in child_cases],
                             [("ru", "2", "1850")])
            for stem in ("topic_inventory", "topic_decades"):
                detail = f"figures/combined/{stem}.html"
                self.assertIn(detail, page)
                self.assertIn(f"figures/combined/{stem}.en.html", english)
                self.assertIn(detail, manifest["outputs"])
                table = (report / detail).read_text(encoding="utf-8")
                self.assertIn(f'../../tables/combined/{stem}.csv', table)
                self.assertIn('href="../../report.html#', table)
                self.assertIn("Освіта", table)
                self.assertNotIn('class="other"', table)
                self.assertIn('class="category"', table)
                self.assertIn('<th scope="col">Підстава класифікації</th>', table)
                self.assertIn('class="subcategory"', table)
                self.assertIn("Лікарсько-поліцейський нагляд за проституцією", table)
                self.assertIn('title="Громадське здоров’я, гігієна, запобігання нещасним випадкам і безпека"', table)
                self.assertIn("врачебном осмотре проституток", table)
                csv_rows = read_csv(report / "tables" / "combined" / f"{stem}.csv")
                child = [r for r in csv_rows if r["topic"] == "medical_police_supervision"]
                self.assertEqual(sum(int(r["cases"]) for r in child), 1)
                self.assertTrue(all(r["parent_id"] == "population_and_society" for r in child))
                links = CountLinks()
                links.feed(table)
                self.assertTrue(all((case_dir / link.path).is_file() for link in links.links))
                views = [parse_qs(link.fragment) for link in links.links]
                child_views = [view for view in views if view.get("topic") == ["medical_police_supervision"]]
                expected_column = "ru" if stem == "topic_inventory" else "1850"
                self.assertEqual([view.get("column") for view in child_views], [None, [expected_column]])
            cases_page = (case_dir / "topic_cases.html").read_text(encoding="utf-8")
            self.assertIn('src="topic_case_data.js"', cases_page)
            self.assertIn("До тематичної таблиці", cases_page)
            for filename in ("dictionary_contributions.csv", "themes_by_period.csv"):
                relative = "tables/combined/" + filename
                self.assertIn(relative, manifest["outputs"])
                self.assertIn(relative, page)
                self.assertIn(relative, english)
            self.assertIn("historical_topics.py", manifest["sha256"])
            self.assertIn("thematic_reports.py", manifest["sha256"])
            self.assertIn("https://resource.history.org.ua/item/0009174", page)
            self.assertIn("tables/vocabulary_alignment.csv", manifest["outputs"])
            evidence = read_csv(report / manifest["udc_alignment"]["evidence_table"])
            restriction = next(row for row in evidence if row["concept_id"] == "restriction_surveillance")
            self.assertEqual(restriction["matched_dictionary_terms"], "негласном надзоре")
            self.assertEqual(restriction["rule_id"], "restriction_surveillance:covert_surveillance")
            self.assertEqual(restriction["evidence_origin"], "title")
            self.assertEqual(restriction["udc_codes"], "")
            alignment = read_csv(report / manifest["udc_alignment"]["vocabulary_table"])
            source = next(row for row in alignment if row["concept_id"] == restriction["concept_id"])
            self.assertEqual(source["conceptual_source_url"], "")
            persecution = next(row for row in alignment if row["concept_id"] == "restriction_persecution")
            self.assertTrue(persecution["conceptual_source_url"].endswith("/1004989"))
            self.assertEqual(persecution["historical_documents"], "65–67, 77")
            self.assertTrue(any(
                row["rule_id"] == "educational_institution_operation"
                and row["udc_codes"] == "37" and row["row_number"] == "5"
                for row in evidence
            ))
            self.assertTrue(any(
                row["concept_id"] == "educational_actor" and row["decision"] == "context"
                and row["title_original"] == "Arrest of a teacher" for row in evidence
            ))
            self.assertTrue(any(
                row["evidence_origin"] == "inventory_section" and row["rule_id"] == "educational_personnel_records"
                and row["title_original"] == "John Smith" and row["evidence_text"] == "Personal files of teachers"
                for row in evidence
            ))
            self.assertTrue(any(row["language"] == "ru" and row["udc_relation"] == "not_mapped" for row in evidence))
            self.assertFalse(any(row["language"] == "fr" for row in evidence))
            tables = report / "tables"
            detail_evidence = read_csv(tables / "combined/topic_evidence.csv")
            self.assertTrue(any(
                row["level"] == "1" and row["source"] == "dictionaries/en.yaml"
                and row["matched_fragment"] == "school" and row["udc_codes"] == "37"
                for row in detail_evidence
            ))
            self.assertTrue(any(
                row["level"] == "2" and row["source"] == "topic_details.py"
                and row["actor_mention"] == "военного губернатора" and row["udc_anchors"] == "35 | 614"
                for row in detail_evidence
            ))
            self.assertIn("dictionaries/damo230_manual.tsv", manifest["sha256"])
            all_cases = read_csv(tables / "classification_index.csv")
            for filename, predicate in (
                ("topic_unclassified_cases.csv", lambda r: not r["categories"]),
                ("unclassified_cases.csv", lambda r: not r["categories"] and not r["context_categories"]),
                ("context_only_cases.csv", lambda r: not r["categories"] and r["context_categories"]),
            ):
                expected = {r["record_uid"] for r in all_cases if predicate(r)}
                for directory in (tables, tables / "combined"):
                    self.assertEqual({r["record_uid"] for r in read_csv(directory / filename)}, expected)
            combined = next(r for r in manifest["source_summary"] if r["source"] == "combined")
            self.assertEqual(combined["subject_excluding_documentary"] + combined["documentary_only"],
                             combined["subject"])
            for path in (tables / "combined/category_counts.csv", tables / "thematic_summary.csv"):
                education = next(row for row in read_csv(path) if row["category_id"] == "education")
                self.assertEqual(education["total_titles"], "6")
                self.assertEqual(education["eligible_titles"], "5")
                self.assertEqual(education["skipped_language_titles"], "1")
                count = int(education["cases"])
                self.assertEqual(education["percent_of_analyzed_titles"], f"{count / 6 * 100:.2f}")
                self.assertEqual(education["percent_of_eligible_titles"], f"{count / 5 * 100:.2f}")
                surveillance = next(row for row in read_csv(path) if row["category_id"] == "restriction_surveillance")
                self.assertEqual(surveillance["eligible_titles"], "2")
                self.assertEqual(surveillance["percent_of_eligible_titles"], "50.00")

    def test_cached_export_preserves_cell_attributes(self):
        from openpyxl.comments import Comment
        from openpyxl.styles import Font

        source = openpyxl.Workbook()
        sheet = source.active
        font = Font(name="Arial", bold=True)
        for row in (5, 8):
            cell = sheet.cell(row, 2, f"Title {row}")
            cell.font = font
            cell.comment = Comment(f"Note {row}", "Author")
            cell.hyperlink = f"https://example.com/{row}"
        sheet["C8"] = "=a literal value"
        sheet["C8"].data_type = "s"
        records = [analysis.Record(row, sheet.title, str(row), str(row),
                                   "", "", "", "", "case", None) for row in (5, 8)]
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "selection.xlsx"
            with (patch.object(analysis, "SHEET_NAMES", (sheet.title,)),
                  patch.object(analysis, "HEADER_ROWS_BY_SHEET", {sheet.title: 4})):
                analysis.create_filtered_workbook(openpyxl, source, records, path, 3)
            exported = openpyxl.load_workbook(path)
            try:
                for target_row, source_row in ((5, 5), (6, 8)):
                    result = exported.active[f"B{target_row}"]
                    self.assertEqual(result.font, font)
                    self.assertEqual(result.comment.text, f"Note {source_row}")
                    self.assertEqual(result.hyperlink.target, f"https://example.com/{source_row}")
                self.assertEqual(exported.active["C6"].data_type, "s")
                self.assertEqual(exported.active["C6"].value, "=a literal value")
            finally:
                exported.close()
                source.close()
