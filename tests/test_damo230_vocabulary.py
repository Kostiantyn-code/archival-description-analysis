import contextlib
import io
import json
import unittest
from dataclasses import replace

import yaml

import fond_analysis as analysis
from inventory_vocabulary import applies, inventory_profile, profile_concepts
from models import Record
from udc_report import evidence_rows


class InventoryVocabularyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        analysis.configure_analysis(yaml)
        cls.categories, cls.ambiguities, cls.blocks, _ = analysis.load_dictionaries(yaml, "uk")
        cls.profile = inventory_profile()

    def record(self, title):
        return Record(17, "Опис 1", "11", "11", title, "", "", "", "case", None,
                      source_archive="ДАМО", source_fond="230", source_inventory="1")

    def classify(self, *records):
        with contextlib.redirect_stdout(io.StringIO()):
            analysis.classify_records(records, self.categories, self.ambiguities, list(self.blocks))

    def test_debt_collection_has_two_distinct_subjects_with_locators(self):
        record = self.record("Про стягнення боргу по векселю")
        self.classify(record)
        self.assertEqual(set(record.categories), {"economy", "law_and_police"})
        concepts = {c["id"]: c for c in analysis.analysis_languages().reference["concepts"]}
        concepts.update(profile_concepts(self.profile))
        rows = [r for r in evidence_rows([record], concepts) if r.get("inventory_attestations")]
        self.assertEqual({r["udc_codes"] for r in rows}, {"33", "34"})
        for row in rows:
            self.assertEqual((row["decision"], row["evidence_origin"]), ("subject", "title"))
            self.assertEqual(set(json.loads(row["inventory_attestations"])),
                             set(row["matched_dictionary_terms"].split(" | ")))

    def test_scope_and_section(self):
        title = "Про порядок землекористування"
        base = self.record(title)
        others = [replace(base, **{key: value}) for key, value in (
            ("source_archive", "ЦДІАК"), ("source_inventory", "5"), ("source_fond", "356"))]
        section = replace(base, title_raw="Петренко Іван", thematic_section=title)
        self.classify(base, *others, section)
        self.assertIn("economy", base.categories)
        for record in [*others, section]:
            self.assertNotIn("economy", record.categories)
        self.assertFalse(applies(replace(base, language="ru"), self.profile))

    def test_occupation_and_family_maintenance(self):
        doctor = self.record("Про представлення до нагородження головного лікаря військового тимчасового шпиталю")
        family = self.record("Про стягнення коштів на утримання хворої дружини та малолітніх дітей")
        self.classify(doctor, family)
        self.assertIn("public_administration", doctor.categories)
        self.assertIn("healthcare", doctor.context_categories)
        self.assertNotIn("healthcare", doctor.categories)
        self.assertNotIn("healthcare", family.categories)

    def test_supplement_preserves_the_scope_of_a_permit_and_an_occupational_mention(self):
        permit = self.record("Про надання дозволу на видання газети")
        guard = self.record("Лист начальника карантинної варти")
        other_fond = replace(permit, source_fond="229")
        self.classify(permit, guard, other_fond)
        self.assertIn("public_administration", permit.categories)
        self.assertIn("culture", permit.categories)
        self.assertNotIn("economy", guard.categories)
        self.assertNotIn("public_administration", other_fond.categories)

    def test_supplement_points_to_existing_manual_entries(self):
        import csv
        from inventory_vocabulary import PROFILE

        with PROFILE.with_name("damo230_manual.tsv").open(encoding="utf-8", newline="") as source:
            manual = {row["manual_id"]: row for row in csv.DictReader(source, delimiter="\t")}
        for group in self.profile["groups"].values():
            if group["source"].endswith("_supplement.yaml"):
                self.assertTrue(group["manual_entries"])
                for key in group["manual_entries"]:
                    self.assertEqual(manual[key]["category_id"], group["category"])
                self.assertTrue(group["scope_reference_url"].startswith("https://"))

    def test_identical_and_nested_phrases_keep_both_sources_but_score_once(self):
        price = self.record("Про вартість утримання хворих нижніх чинів у лікарні")
        dismissal = self.record("Про звільнення зі служби")
        self.classify(price, dismissal)
        self.assertEqual(price.scores["economy"], 3)
        self.assertEqual(len(price.subject_matches["economy"]), 2)
        self.assertEqual(dismissal.scores["public_administration"], 3)

    def test_office_as_document_creator_and_as_subject(self):
        land = self.record("Рапорти міської думи з резолюціями військового губернатора про відведення земельних ділянок")
        annual = self.record("Протоколи Миколаївського особливого у міських справах присутствія за 1877 рік")
        school = self.record("Протоколи Миколаївського особливого у міських справах присутствія. Листування про придбання місця для будівництва жіночої прогімназії")
        self.classify(land, annual, school)
        for record in (land, school):
            self.assertNotIn("public_administration", record.categories)
            self.assertIn("public_administration", record.context_categories)
        self.assertIn("public_administration", annual.categories)
        self.assertIn("education", school.categories)

    def test_appointment_requires_action_and_role_in_one_phrase(self):
        officer = self.record("Справа про призначення унтер-офіцера Кумані Єгора (Кумани Егора) наглядачем Севастопольської карантинної контори")
        teacher = self.record("Про призначення вчителем музики")
        aid = self.record("Про призначення допомоги наглядачем карантинної контори")
        separate = self.record("Про призначення. Лист подано наглядачем")
        self.classify(officer, teacher, aid, separate)
        for record in (officer, teacher):
            self.assertIn("public_administration", record.categories)
        for record in (aid, separate):
            self.assertNotIn("public_administration", record.categories)

    def test_insurance_and_fire_service_are_scoped(self):
        policy = self.record("Про порядок страхування міських будівель")
        fire = self.record("Про упорядкування дій пожежних команд")
        sender = self.record("Лист страхового товариства")
        elsewhere = replace(policy, source_fond="356")
        self.classify(policy, fire, sender, elsewhere)
        self.assertIn("economy", policy.categories)
        self.assertIn("public_administration", fire.categories)
        self.assertNotIn("economy", sender.categories)
        self.assertNotIn("economy", elsewhere.categories)

    def test_rerun_with_unsupported_language(self):
        record = self.record("Про стягнення боргу по векселю")
        self.classify(record)
        self.assertTrue(record.categories)
        record.language = "fr"
        self.classify(record)
        self.classify(record)
        self.assertEqual(record.review_flags, ["unsupported_language: fr"])
        for key in ("categories", "category_labels", "macroblocks", "scores", "evidence",
                    "context_categories", "context_category_labels", "context_evidence",
                    "subject_matches", "context_matches", "inherited_categories"):
            self.assertFalse(getattr(record, key), key)
