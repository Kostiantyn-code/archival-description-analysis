"""Language affects presentation only, including standalone interactive reports."""
import copy
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import contextlib
import io
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import yaml
import openpyxl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import fond_analysis as f
from geography import write_maps
from html_report import CHARTS, write_html_report
from mentions import write_terminology_report, TERMS, GROUPS
from theme_links import write_theme_links
from localization import Visualization, english_catalog


class VisualizationTests(unittest.TestCase):
    def test_default_report_switch_and_single_language_mode(self):
        headings = {"uk": "Аналіз архівних описів", "en": "Archival finding aid analysis",
                    "hr": "Analiza arhivskih popisa", "it": "Analisi degli inventari archivistici",
                    "ru": "Анализ архивных описей"}
        name = "Оригінал <script>{0}</script>.xlsx"
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            primary = write_html_report(root, name, {"combined": []}, [], "test", "dict", {})
            self.assertEqual(primary.name, "report.html")
            for code, heading in headings.items():
                path = primary if code == "uk" else root / f"report.{code}.html"
                page = path.read_text(encoding="utf-8")
                self.assertIn(f'<html lang="{code}">', page)
                self.assertIn(f"<h1>{heading}</h1>", page)
                self.assertIn("Оригінал &lt;script&gt;{0}&lt;/script&gt;.xlsx", page)
                self.assertEqual(page.count('aria-current="page"'), 1)
                self.assertIn('class="languages"', page)
                self.assertIn('class="totals"', page)
                self.assertNotIn('class="card"', page)
                self.assertIn('"Times New Roman"', page)
                for target in headings:
                    destination = "report.html" if target == "uk" else f"report.{target}.html"
                    self.assertIn(f'href="{destination}" hreflang="{target}"', page)

            single = root / "single"
            single.mkdir()
            visual = Visualization.from_config({"visualization": {
                "language": "it", "alternate_languages": False,
            }})
            page = write_html_report(single, name, {"combined": []}, [], "test", "dict", {},
                                     visual).read_text(encoding="utf-8")
            self.assertIn(f"<h1>{headings['it']}</h1>", page)
            self.assertNotIn('class="languages"', page)
            self.assertEqual([path.name for path in single.glob("report*.html")], ["report.html"])

    def test_defaults_validation_and_original_fallback(self):
        self.assertEqual(Visualization.from_config({}).metadata(),
                         {"language": "uk", "alternate_languages": True, "bilingual_labels": False,
                          "label_overrides": {}})
        for options in ({"language": "fr"}, {"bilingual_labels": "false"}, {"alternate_languages": "false"},
                        {"label_overrides": {"terms": []}}, None):
            with self.assertRaises(ValueError):
                Visualization.from_config({"visualization": options})
        en = Visualization("en", True)
        self.assertEqual(en.label("categories", "education", "Освіта"), "Education (Освіта)")
        self.assertEqual(en.label("terms", "unknown", "Невідомий термін"), "Невідомий термін")
        self.assertEqual(Visualization("uk").label("categories", "education", "Освіта"), "Освіта")

    def test_overrides_and_archival_references(self):
        en = Visualization.from_config({"visualization": {
            "language": "en", "bilingual_labels": True,
            "label_overrides": {"archives": {"ДАМО": "State Archives of Mykolaiv Region"},
                                "terms": {"burgher": "Townsman"}}}})
        self.assertEqual(en.label("terms", "burgher", "Міщанин"), "Townsman (Міщанин)")
        self.assertEqual(en.description("sheet", "ДАМО, ф. 230: опис 1"),
                         "State Archives of Mykolaiv Region (ДАМО), fonds 230: inventory 1")

    def test_catalog_covers_identifiers_and_templates(self):
        catalog = english_catalog()
        config = yaml.safe_load((ROOT / "config/categories.yaml").read_text())
        self.assertFalse({c["id"] for c in config["categories"]} - catalog["categories"].keys())
        self.assertFalse(set(config["macroblocks"]) - catalog["macroblocks"].keys())
        self.assertFalse({t.id for t in f.DOCUMENT_TYPES} - catalog["document_types"].keys())
        self.assertFalse({t[0] for t in TERMS} - catalog["terms"].keys())
        self.assertFalse({g[0] for g in GROUPS} - catalog["term_groups"].keys())
        self.assertFalse({p.name for p in f.load_places()[1]} - catalog["places"].keys())
        for path in (ROOT / "maps").glob("*template.html"):
            source = path.read_text()
            self.assertEqual(Visualization("uk").template(source), source)
            self.assertIsNone(re.search("[А-Яа-яІіЇїЄєҐґ]", Visualization("en").template(source)), path)

    def test_batch_passes_config_to_reports_and_manifest(self):
        from test_multi_workbook import workbook
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "input").mkdir()
            workbook(root / "input/book.xlsx", [
                ("one", "ДАМО", 230, 1, "Листування про школу в м. Миколаїв: відкриття і політичний нагляд")])
            config = {"input_dir": str(root / "input"), "output_root": str(root / "outputs"),
                      "maps": {"auto_update": True},
                      "exports": {"enabled": False}, "visualization": {
                          "language": "en", "alternate_languages": True, "bilingual_labels": True,
                          "label_overrides": {"categories": {"education": "Education </script>"}}}}
            path = root / "analysis.yaml"
            path.write_text(yaml.safe_dump(config, allow_unicode=True))
            (root / "categories.yaml").write_bytes((ROOT/"config/categories.yaml").read_bytes())
            with patch.object(f, "CONFIG_DIR", root), \
                 patch.object(f, "load_dependencies", lambda: (openpyxl, yaml, None)), \
                 patch.multiple(f, **{key: getattr(f, key) for key in (
                     "INPUT_DIR", "INPUT_FILE", "OUTPUTS_DIR", "ANALYSIS_CONFIG", "RUN_DIR",
                     "REPORTS_DIR", "FIGURES_DIR", "WORK_DIR", "THEMATIC_DIR",
                     "SOURCE_CONFIG", "SHEET_NAMES", "HEADER_ROWS_BY_SHEET")}), \
                 patch("map_data.urlopen", side_effect=URLError("offline")) as network, \
                 contextlib.redirect_stdout(io.StringIO()) as output:
                f.main()
            network.assert_called_once()
            self.assertIn("Offline mode. GitHub is unreachable.", output.getvalue())
            folder = next((root / "outputs").glob("*/book"))
            manifest = json.loads((folder / "run_manifest.json").read_text())
            self.assertEqual(manifest["visualization"], config["visualization"])
            self.assertEqual(manifest["html_reports"]["en"], "report.html")
            self.assertEqual(manifest["html_reports"]["uk"], "report.uk.html")
            self.assertTrue(set(manifest["html_reports"].values()) <= set(manifest["outputs"]))
            self.assertIn("config/localization.json", manifest["sha256"])
            self.assertIn("config/report_locales.json", manifest["sha256"])
            scopes = [row["source"] for row in manifest["source_summary"]]
            self.assertIn("Theme links", (folder / "report.html").read_text())
            for scope in scopes:
                network = (folder / "figures" / scope / "theme_links.html").read_text()
                self.assertIn('lang="en"', network)
                self.assertIn("Combined scope" if scope == "combined" else scope, network)
                self.assertNotIn("Education </script>", network)
                payload = json.loads(re.search(r'id="tl-data">(.*?)</script>', network, re.S)[1])
                self.assertEqual(payload["meta"]["cat"]["education"], "Education </script> (Освіта)")
                terminology = (folder / "figures" / scope / "terminology_evolution.html").read_text()
                self.assertIn("Political (Політичний / политический)", terminology)
                geography = (folder / "figures" / scope / "geography.html").read_text()
                self.assertIn("Mykolaiv (Миколаїв)", geography)
                for report in (network, terminology, geography):
                    self.assertNotIn("__REPORT_CSS__", report)
                    self.assertIn('"Times New Roman"', report)

    def test_same_tables_and_analysis_in_all_modes(self):
        categories, ambiguities, blocks, _ = f.load_dictionaries(yaml)
        records = [
            f.Record(5, "Опис 1", "1", "1", "Листування про школу в м. Миколаїв: відкриття і політичний нагляд",
                     "1854", "8", "", "case", None, start_year=1854, end_year=1854,
                     source_archive="ДАМО", source_fond="230", source_inventory="1", source_id="damo"),
            f.Record(6, "Опис 2", "2", "2", "Рапорт про лікарню в м. Одеса і паспорт міщанина",
                     "1862", "9", "", "case", None, start_year=1862, end_year=1862,
                     source_archive="ДАМО", source_fond="230", source_inventory="2", source_id="damo"),
        ]
        f.classify_records(records, categories, ambiguities, list(blocks))
        original_records = copy.deepcopy(records)
        sheets = [r.sheet_name for r in records]
        sources = {r.sheet_name: {"archive": r.source_archive, "fond": r.source_fond,
                                  "inventory": r.source_inventory, "source_id": r.source_id}
                   for r in records}
        labels = {s: f"ДАМО, ф. 230: опис {i+1}" for i, s in enumerate(sheets)}
        colors = {s: c for s, c in zip(sheets, ["#225588", "#cc8833"])}
        snapshots, summaries, term_data, network_data = [], [], [], []
        with tempfile.TemporaryDirectory() as tmp:
            for index, visual in enumerate([Visualization("uk"), Visualization("en"), Visualization("en", True)]):
                folder = Path(tmp) / str(index)
                folder.mkdir()
                with patch.object(f, "WORK_DIR", folder), patch.object(f, "FIGURES_DIR", folder), \
                     patch.object(f, "SHEET_NAMES", tuple(sheets)), patch.object(f, "SOURCE_CONFIG", sources):
                    tables = f.create_service_tables(records, categories)
                    self.assertTrue(f.create_figures(plt, records, categories, tables, visual))
                    summaries.append((
                        write_terminology_report(records, sheets, labels, colors, f.get_decade,
                                                 folder, folder, "Спільний зріз", visual),
                        write_theme_links(records, sheets, labels, categories, blocks,
                                          folder, folder, "Спільний зріз", visual)))
                    write_maps(folder, tables["geography"]["rows"], sheets, labels, colors,
                               "Спільний зріз", visual)
                snapshots.append({p.name: p.read_bytes() for p in folder.glob("*.csv")})
                for stem in CHARTS:
                    self.assertTrue((folder / (stem + ".png")).is_file())
                    self.assertTrue((folder / (stem + ".svg")).is_file())
                for code, form, axis_caption in (
                    ("uk", "Листування та листи", "Кількість заголовків"),
                    ("en", "Correspondence and letters", "Number of case titles"),
                    ("hr", "Dopisivanje i pisma", "Broj naslova predmeta"),
                    ("it", "Corrispondenza e lettere", "Numero di titoli dei fascicoli"),
                    ("ru", "Переписка и письма", "Количество заголовков дел"),
                ):
                    suffix = "" if code == visual.language else f".{code}"
                    for stem in ("thematic_categories", "themes_by_decade"):
                        overview = (folder / f"{stem}{suffix}.svg").read_text(encoding="utf-8")
                        self.assertIn(Visualization(code).text("Number of case files"), overview)
                        self.assertIn(Visualization(code).label("categories", "education", "education"), overview)
                        self.assertNotIn(Visualization(code).text("Other classified topics"), overview)
                        if stem == "thematic_categories":
                            self.assertIn("<!-- " + Visualization(code).text("Total:") + " 1 -->", overview)
                    chart = (folder / f"document_types{suffix}.svg").read_text()
                    self.assertIn(form, chart)
                    self.assertIn(axis_caption, chart)
                    self.assertNotIn("<!-- " + Visualization(code).text("Total:"), chart)
                    self.assertNotIn(Visualization(code).text("By archival inventory"), chart)
                    if code != "en":
                        self.assertNotIn("Correspondence and letters", chart)
                page = (folder / "theme_links.html").read_text()
                network_data.append(json.loads(re.search(r'id="tl-data">(.*?)</script>', page, re.S)[1]))
                terminology = (folder / "terminology_evolution.html").read_text()
                term_data.append(json.loads(re.search(r'const DATA=(.*?);\n', terminology)[1]))
                if index:
                    self.assertIn('lang="en"', page)
                    self.assertIn("Theme links", page)
                    self.assertIn("inventory 1", page)
                    self.assertIn("Листування про школу", page)  # Evidence is never translated.
                    svg = (folder / "thematic_categories.svg").read_text()
                    self.assertIn("Education", svg)
                    self.assertIn("Number of case files", svg)
                    self.assertNotIn("Усього", svg)
                    self.assertNotIn("Архівний опис", svg)
                    if index == 2:
                        self.assertIn("Освіта", svg)
                        self.assertTrue(network_data[-1]["meta"]["bilingual"])
                    self.assertIn("Mykolaiv", (folder / "geography.html").read_text())
                if shutil.which("node"):
                    for html in folder.glob("*.html"):
                        for n, script in enumerate(re.findall(r'<script(?:\s[^>]*)?>(.*?)</script>', html.read_text(), re.S)):
                            if not script.strip() or script.lstrip().startswith('{'):
                                continue  # JSON payload and external scripts.
                            js = folder / f"{html.stem}-{n}.js"
                            js.write_text(script)
                            subprocess.run(["node", "--check", str(js)], check=True, capture_output=True)
            self.assertEqual(snapshots[0], snapshots[1])
            self.assertEqual(snapshots[0], snapshots[2])
            self.assertEqual(summaries[0], summaries[1])
            self.assertEqual(summaries[0], summaries[2])
            for data in term_data[1:]:
                for key in ("bases", "values", "examples", "periods"):
                    self.assertEqual(term_data[0][key], data[key])
            for data in network_data[1:]:
                for scope in network_data[0]["scopes"]:
                    for kind in ("cat", "block"):
                        original = network_data[0]["scopes"][scope][kind]
                        translated = data["scopes"][scope][kind]
                        self.assertEqual(original["nodes"], translated["nodes"])
                        for a, b in zip(original["edges"], translated["edges"]):
                            self.assertEqual({k: v for k, v in a.items() if k != "examples"},
                                             {k: v for k, v in b.items() if k != "examples"})
            self.assertEqual(records, original_records)


if __name__ == "__main__":
    unittest.main()
