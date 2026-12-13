"""Second-level topics and classification evidence for the detailed reports."""

import csv
import re
from collections import Counter, defaultdict
from functools import lru_cache

import historical_topics
from inventory_vocabulary import inventory_profile
from report_utils import json_for_script, write_csv
from restrictions import SEARCH_TRANSLATION, SOURCES, _either_order
from text_matching import MATCHING_PROFILES, cached_item_tokens
from udc_report import category_anchors


PARENT = "population_and_society"
EVIDENCE_FILE = "topic_evidence.csv"
CASE_DATA_FILE = "topic_case_data.js"
PROSTITUTION = r"проституці\w*|проституци\w*"
SEX_WORKERS = r"пові(?:й|ями|ям|ях|я|ї|єю|ю)|проститутк\w*|проституток"
BROTHEL = historical_topics.BROTHEL + r"|бордел\w*"
REGULATION = r"нагляд\w*|надзор\w*|дозв\w*|разрешен\w*|відкритт\w*|закритт\w*|открыти\w*|закрыти\w*|незакритт\w*|утриманн\w*|содержани\w*|власниц\w*|переведен\w*|заборон\w*|запрещ\w*|боротьб\w*|борьб\w*|рух\w*|движени\w*"
MEDICAL = (r"(?:медичн\w*|врачебн\w*)\s+(?:огляд\w*|осмотр\w*)|медогляд\w*|медосмотр\w*"
           r"|обстежен\w*|освидетельствован\w*|лечени\w*|лікуванн\w*")

# The codes are broader subject references in the report, independent of scoring.
SUBTOPICS = {
    "prostitution_regulation": (
        "Regulation of prostitution", ("35",),
        _either_order(REGULATION, PROSTITUTION + "|" + BROTHEL, 5),
    ),
    "medical_police_supervision": (
        "Medical and police supervision of prostitution", ("35", "614"),
        _either_order(MEDICAL, SEX_WORKERS + "|" + PROSTITUTION, 5)
        + "|" + _either_order(r"(?:міськ\w*|городск\w*)\s+(?:лікар\w*|врач\w*)",
                              r"(?:нагляд\w*|надзор\w*)\s+(?:за\s+)?(?:" + PROSTITUTION + ")", 6),
    ),
    "charity_and_relief": (
        "Charity and public relief", ("36",),
        r"\b(?:благодійн\w*\s+(?:товариств\w*|заклад\w*|допомог\w*)"
        r"|благотворительн\w*\s+(?:обществ\w*|заведени\w*|помощ\w*)"
        r"|громадськ\w*\s+опікуван\w*|общественн\w*\s+призрени\w*)\b",
    ),
    "orphan_care_and_guardianship": (
        "Orphan care and guardianship", ("36",),
        r"\b(?:(?:сирітськ\w*|сиротск\w*)\s+(?:(?:виховн\w*|воспитательн\w*)\s+)?"
        r"(?:будин\w*|дом\w*|притул\w*|приют\w*|інститут\w*|институт\w*))\b"
        + "|" + _either_order(r"опік\w*|попечительств\w*|опек\w*",
                              r"сиріт|сирот(?:а|и|і|у|ою|ам|ами|ах)?|сирот(?:ы|ой)", 3),
    ),
}
PATTERNS = {key: re.compile(spec[2], re.I) for key, spec in SUBTOPICS.items()}
GOVERNOR = re.compile(r"\b(?:військов|военн)\w*\s+губернатор\w*\b", re.I)
FIELDS = [
    "level", "parent_id", "topic_id", "record_uid", "archive", "fond", "inventory",
    "sheet", "row_number", "case_id", "decade", "language", "origin", "source", "rule_id",
    "dictionary_form", "matched_fragment", "udc_codes", "udc_anchors", "actor_mention", "title_original",
]


@lru_cache(maxsize=2048)
def _title_words(title, language):
    if MATCHING_PROFILES.get(language) == "unicode_exact":
        words = tuple(re.finditer(r"[^\W_]+", title))
    else:
        words = tuple(re.finditer(r"[^\W_]+(?:['’ʼ`-][^\W_]+)*", title))
    return words, [cached_item_tokens(word[0], language) for word in words]


def _original_fragment(title, form, language):
    """Locate the stored search form using the same token normalization."""
    if (match := re.search(r"(?<!\w)" + re.escape(form) + r"(?!\w)", title, re.I)):
        return match[0]
    wanted = cached_item_tokens(form, language)
    if not wanted:
        return ""
    words, tokens = _title_words(title, language)
    for i in range(len(words)):
        found = ()
        for j in range(i, min(i + len(wanted), len(words))):
            found += tokens[j]
            if found == wanted or (len(wanted) == 1 and len(found) == 1
                                   and wanted[0] in found[0].split("-")):
                return title[words[i].start():words[j].end()]
            if len(found) >= len(wanted):
                break
    return ""


def _source(row, groups):
    concept = row["concept_id"]
    if concept in groups:
        return groups[concept]["source"]
    if concept in SOURCES:
        return "restrictions.py"
    if concept.startswith("history_"):
        return "historical_topics.py"
    return f'dictionaries/{row["language"]}.yaml'


def _primary_rows(path, active, decades):
    if not path.is_file():
        return
    groups = inventory_profile()["groups"]
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream, delimiter=";"):
            uid, key = row["record_uid"], row["category_id"]
            record = active.get(uid)
            if record is None or row["decision"] != "subject" or key not in record.categories:
                continue
            forms = row["matched_dictionary_terms"]
            if not forms:
                forms = row["legacy_evidence"].partition(": ")[2].replace(" + ", " | ")
            for form in dict.fromkeys(forms.split(" | ")):
                if form:
                    yield {
                        **row, "level": 1, "topic_id": key, "decade": decades[uid],
                        "origin": row["evidence_origin"], "source": _source(row, groups),
                        "dictionary_form": form,
                        "matched_fragment": _original_fragment(row["evidence_text"], form, row["language"]),
                        "udc_anchors": row["category_udc_anchors"],
                    }


def _secondary_rows(active, decades):
    for uid, record in active.items():
        if record.language not in {"uk", "ru"}:
            continue
        title = record.title_raw
        searchable = title.translate(SEARCH_TRANSLATION)
        for key, pattern in PATTERNS.items():
            match = pattern.search(searchable)
            if match is None:
                continue
            fragment = title[match.start():match.end()]
            governor = GOVERNOR.search(title) if key in {"prostitution_regulation", "medical_police_supervision"} else None
            yield {
                "level": 2, "parent_id": PARENT, "topic_id": key,
                "record_uid": uid, "archive": record.source_archive, "fond": record.source_fond,
                "inventory": record.source_inventory, "sheet": record.sheet_name, "row_number": record.excel_row,
                "case_id": record.case_id_raw, "decade": decades[uid], "language": record.language,
                "origin": "title", "source": "topic_details.py", "rule_id": key,
                "matched_fragment": fragment, "udc_anchors": " | ".join(SUBTOPICS[key][1]),
                "actor_mention": governor[0] if governor else "", "title_original": title,
            }


def prepare_details(directory, evidence_path, active, year_bounds, detail_rows):
    """Add report-only topics and retain a case-level audit trail for both levels."""
    def decade(record):
        year = record.section_year if record.start_year is None else (
            record.start_year if record.has_valid_dates(*year_bounds) else None
        )
        return year // 10 * 10 if year else ""

    active = {record.record_uid: record for record in active}
    decades = {uid: decade(record) for uid, record in active.items()}
    enabled = {row["topic"] for row in detail_rows if row["level"] == "category"}
    remaining = set()
    after_other = False
    for row in detail_rows:
        if row["level"] == "other":
            after_other = True
        elif after_other and row["level"] == "category":
            remaining.add(row["topic"])
    inventory, chronology = defaultdict(Counter), defaultdict(Counter)
    sources = (defaultdict(lambda: defaultdict(Counter)), defaultdict(lambda: defaultdict(Counter)))
    memberships = {
        uid: set(record.categories) & enabled for uid, record in active.items()
    }
    for topics in memberships.values():
        if topics & remaining:
            topics.add("other")

    def collect():
        for row in _primary_rows(evidence_path, active, decades):
            yield _summarize(row, sources)
        if PARENT in enabled:
            for row in _secondary_rows(active, decades):
                key = row["topic_id"]
                memberships[row["record_uid"]].add(key)
                inventory[key][row["sheet"]] += 1
                if row["decade"] != "":
                    chronology[key][str(row["decade"])] += 1
                yield _summarize(row, sources)

    write_csv(directory / EVIDENCE_FILE, FIELDS, collect())
    cases, topic_index = [], defaultdict(list)
    for uid, topics in memberships.items():
        if not topics:
            continue
        record = active[uid]
        for key in sorted(topics):
            topic_index[key].append(len(cases))
        cases.append({
            "sheet": record.sheet_name, "decade": str(decades[uid]),
            "case": record.case_id_raw, "dates": record.dates_raw, "title": record.title_raw,
        })
    return (inventory, sources[0]), (chronology, sources[1]), {"cases": cases, "topics": topic_index}


def write_case_data(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("const topicCases = " + json_for_script(data) + ";\n", encoding="utf-8")


def _summarize(row, sources):
    display = row["matched_fragment"] or row.get("dictionary_form", "")
    key = (row["origin"], bool(row["matched_fragment"]), " ".join(display.split()))
    sources[0][row["topic_id"]][row["source"]][key] += 1
    if row["decade"] != "":
        sources[1][row["topic_id"]][row["source"]][key] += 1
    return row


def topic_anchors(level, key):
    if level == "subcategory":
        return SUBTOPICS[key][1]
    return category_anchors().get(key, ())


def enrich_table(path, rows, detail):
    """Extend only the two detail grids. Their input can be a previously generated CSV."""
    counts, sources = detail
    columns = {row["column_id"]: row["column_label"] for row in rows}
    profiles = {}
    for row in rows:
        level, key = row["level"], row["topic"]
        if level != "subcategory":
            profiles.setdefault(key, (level, row["macroblock"], row["label"], {}))[3][row["column_id"]] = row["cases"]
    expanded = {}
    for key, profile in profiles.items():
        expanded[key] = profile
        if key == PARENT:
            expanded.update({child: ("subcategory", PARENT, spec[0], counts.get(child, {}))
                             for child, spec in SUBTOPICS.items()})
    result = [
        {"level": level, "macroblock": block if level == "category" else "",
         "parent_id": block if level == "subcategory" else "",
         "topic": key, "label": label, "column_id": column, "column_label": column_label,
         "cases": values.get(column, 0), "udc_anchors": " | ".join(topic_anchors(level, key)),
         "evidence_sources": " | ".join(sorted(sources.get(key, {})))}
        for key, (level, block, label, values) in expanded.items()
        for column, column_label in columns.items()
    ]
    write_csv(path, list(result[0]), result)
    return result
