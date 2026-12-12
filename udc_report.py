"""Export the vocabulary alignment and the evidence used by the classifier."""

import json
from functools import lru_cache
from pathlib import Path

from inventory_vocabulary import inventory_profile, profile_concepts
from language_packs import REGISTRY, cached_registry
from report_utils import write_csv
import restrictions
import historical_topics


EVIDENCE_FIELDS = [
    "record_uid", "archive", "fond", "inventory", "sheet", "row_number", "case_id",
    "language", "title_original", "evidence_origin", "evidence_text", "category_id",
    "decision", "category_score", "rule_id", "concept_id", "concept_role",
    "matched_dictionary_terms", "udc_codes", "udc_relation", "legacy_evidence",
    "category_udc_anchors", "inventory_attestations",
]

UDC_REFERENCE = Path(__file__).resolve().parent / "config" / "udc_reference.json"


@lru_cache(maxsize=1)
def udc_reference():
    return json.loads(UDC_REFERENCE.read_text(encoding="utf-8"))


def category_anchor_labels(category, language):
    descriptions = udc_reference()["class_descriptions"]
    return [
        (code, descriptions.get(code, ("Опис у UDC Summary", "Description in UDC Summary"))[0 if language == "uk" else 1])
        for code in category_anchors().get(category, ())
    ]


def udc_class_url(code, language):
    return f"https://udcsummary.info/php/index.php?lang={'uk' if language == 'uk' else 'en'}&tag={code[0]}"


@lru_cache(maxsize=1)
def category_anchors():
    """The scope of a subject rubric, independent of the language of a title."""
    anchors = {}
    for concept in [*cached_registry(REGISTRY).reference["concepts"], *profile_concepts(inventory_profile()).values()]:
        if concept["kind"] == "subject":
            anchors.setdefault(concept["category"], set()).update(concept["udc_codes"])
    return {key: sorted(codes) for key, codes in anchors.items()}


def evidence_rows(records, concepts):
    profile_groups = inventory_profile()["groups"]
    anchors = category_anchors()
    for record in records:
        if record.status != "case":
            continue
        base = {
            "record_uid": record.record_uid, "archive": record.source_archive,
            "fond": record.source_fond, "inventory": record.source_inventory,
            "sheet": record.sheet_name, "row_number": record.excel_row,
            "case_id": record.case_id_raw, "language": record.language,
            "title_original": record.title_raw,
        }
        for decision, evidence, matches in (
            ("subject", record.evidence, record.subject_matches),
            ("context", record.context_evidence, record.context_matches),
        ):
            for category, reasons in evidence.items():
                inherited = decision == "subject" and category in record.inherited_categories
                row = {
                    **base, "category_id": category, "decision": decision,
                    "category_udc_anchors": " | ".join(anchors.get(category, [])),
                    "category_score": record.scores.get(category, "") if decision == "subject" else "",
                    "evidence_origin": "inventory_section" if inherited else "title",
                    "evidence_text": record.thematic_section if inherited else record.title_raw,
                }
                concept_matches = matches.get(category, ())
                mapped = {match.evidence() for match in concept_matches}
                for reason in reasons:
                    if reason not in mapped and not (inherited and reason.startswith("inventory_section:")):
                        yield {**row, "udc_relation": "not_mapped", "legacy_evidence": reason}
                for match in concept_matches:
                    for cid, forms in match.matches.items():
                        concept = concepts[cid]
                        attestations = profile_groups.get(cid, {}).get("attestations", {})
                        yield {
                            **row, "rule_id": match.rule_id, "concept_id": cid,
                            "concept_role": concept["kind"],
                            "matched_dictionary_terms": " | ".join(forms),
                            "udc_codes": " | ".join(concept["udc_codes"]),
                            "udc_relation": concept["udc_relation"],
                            "inventory_attestations": json.dumps(
                                {form: attestations[form] for form in forms}, ensure_ascii=False
                            ) if attestations else "",
                        }


def write_udc_tables(directory, records, registry):
    alignment = list(registry.alignment_rows())
    for row in alignment:
        row["scope_note_uk"] = (
            "Лише контекст. Випадкової згадки недостатньо для визначення предметної рубрики."
            if row["scope_note"] == "Context only; an incidental mention does not establish a subject category."
            else udc_reference()["scope_notes_uk"].get(row["concept_id"], "")
        )
    fields = [*alignment[0], "terms_ru", "inventory_dictionary_version", "manual_entries",
              "scope_reference_url", "match_mode", "rule_profile_version",
              "conceptual_source_url", "historical_source_url", "historical_documents"]
    profile = inventory_profile()
    local_concepts = profile_concepts(profile)
    for cid, concept in local_concepts.items():
        group = profile["groups"][cid]
        source = group["source"]
        alignment.append({
            "concept_id": cid, "category": concept["category"], "role": concept["kind"],
            "udc_codes": " | ".join(concept["udc_codes"]), "udc_relation": concept["udc_relation"],
            "scope_note": f"ДАМО, ф. 230, оп. 1–4; {source}",
            "scope_note_uk": f"Пошукові форми з описів 1–4 фонду 230 ДАМО ({source}).",
            "terms_uk": " | ".join(concept["terms"]),
            "inventory_dictionary_version": profile["sources"][source],
            "manual_entries": " | ".join(group.get("manual_entries", ())),
            "scope_reference_url": group.get("scope_reference_url", ""),
            "match_mode": group.get("match_mode", "phrase"),
        })
    concepts = {concept["id"]: concept for concept in registry.reference["concepts"]}
    concepts.update(local_concepts)
    for cid, source in restrictions.SOURCES.items():
        concepts[cid] = {"kind": "subject", "udc_codes": [], "udc_relation": "not_assigned"}
        alignment.append({
            "concept_id": cid, "category": cid, "role": "subject", "udc_relation": "not_assigned",
            "scope_note": "Author-composed historical title rules. References are listed where applicable.",
            "scope_note_uk": "Авторські правила для історичних заголовків. Джерела наведено за наявності.",
            "terms_uk": source.terms_uk, "terms_ru": source.terms_ru, "match_mode": "title_pattern",
            "rule_profile_version": restrictions.VERSION,
            "conceptual_source_url": source.descriptor_url,
            "historical_source_url": restrictions.HISTORICAL_SOURCE if source.documents else "",
            "historical_documents": source.documents,
        })
    for key, topic in historical_topics.TOPICS.items():
        cid = "history_" + key
        concepts[cid] = {"kind": "subject", "udc_codes": [], "udc_relation": "not_assigned"}
        alignment.append({
            "concept_id": cid, "category": topic.category, "role": "subject", "udc_relation": "not_assigned",
            "scope_note": "Author-composed title rule for Ukrainian and Russian inventories.",
            "scope_note_uk": "Авторське правило для українських та російських заголовків.",
            "terms_uk": topic.uk, "terms_ru": topic.ru, "match_mode": "title_pattern",
            "rule_profile_version": historical_topics.VERSION, "conceptual_source_url": topic.source,
        })
    write_csv(directory / "vocabulary_alignment.csv", fields, alignment)
    write_csv(directory / "thematic_evidence.csv", EVIDENCE_FIELDS, evidence_rows(records, concepts))
