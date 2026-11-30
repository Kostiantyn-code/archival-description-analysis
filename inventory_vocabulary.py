"""Attested subject expressions in the four Ukrainian inventories of DAMO fond 230."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
import re

from language_packs import read_mapping

PROFILE = Path(__file__).resolve().parent / "dictionaries" / "damo230.yaml"
SUPPLEMENT = PROFILE.with_name("damo230_supplement.yaml")


@lru_cache(maxsize=1)
def inventory_profile():
    data = read_mapping(PROFILE)
    supplement = read_mapping(SUPPLEMENT)
    if supplement["base_version"] != data["version"]:
        raise ValueError("The DAMO 230 supplement requires a different base dictionary")
    duplicates = data["groups"].keys() & supplement["groups"].keys()
    if duplicates:
        raise ValueError(f"Duplicate DAMO 230 concepts: {sorted(duplicates)}")
    data["sources"] = {}
    for path, component in ((PROFILE, data), (SUPPLEMENT, supplement)):
        source = "dictionaries/" + path.name
        data["sources"][source] = component["version"]
        for group in component["groups"].values():
            group["source"] = source
    data["groups"].update(supplement["groups"])
    data["version"] = supplement["version"]
    for key, group in data["groups"].items():
        if group.get("kind", "subject") not in {"subject", "context"}:
            raise ValueError(f"{key}: invalid evidence role")
        if group.get("match_mode") not in {None, "annual_heading", "appointment_role"}:
            raise ValueError(f"{key}: invalid matching condition")
        if not key.startswith("damo230_") or not group["attestations"]:
            raise ValueError(f"Invalid archival concept: {key}")
        for term, locator in group["attestations"].items():
            if not term.strip() or not re.fullmatch(r"[1-4]:[1-9][0-9]*", locator):
                raise ValueError(f"{key}: invalid attestation for {term!r}")
        if not group["udc_codes"] or not all(re.fullmatch(r"[0-9./]+", c) for c in group["udc_codes"]):
            raise ValueError(f"{key}: invalid UDC anchor")
    return data


def applies(record, profile):
    return (
        record.language == profile["language"]
        and record.source_archive.casefold().strip() == profile["archive"].casefold()
        and record.source_fond == profile["fond"]
        and record.source_inventory in profile["inventories"]
    )


def profile_concepts(profile):
    return {
        cid: {"id": cid, "kind": group.get("kind", "subject"), "category": group["category"],
              "match_mode": group.get("match_mode"),
              "terms": list(group["attestations"]), "udc_codes": group["udc_codes"],
              "udc_relation": "broader_subject_anchor"}
        for cid, group in profile["groups"].items()
    }


def extend_categories(categories, concepts):
    return [
        replace(category, concepts=[
            *category.concepts,
            *(concept for concept in concepts.values() if concept["category"] == category.id),
        ])
        for category in categories
    ]

