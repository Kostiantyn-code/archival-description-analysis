"""Compare sources of subject assignments and changes in thematic composition."""
from bisect import bisect_right
from collections import Counter
import csv

import historical_topics
from inventory_vocabulary import inventory_profile
from localization import Report
from report_utils import write_csv
import restrictions


DEFAULT_STARTS = [1825, 1855, 1861, 1876, 1881, 1894, 1905, 1914, 1917]
CONTRIBUTION = "Внесок словників у класифікацію"
PERIODS = "Зміна тематичної структури за історичними періодами"
SOURCE_NOTE = (
    "Справу враховано один раз для кожного джерела предметної рубрики. "
    "Остання колонка показує кількість класифікованих справ з іншими підставами. "
    "Підсумок ДАМО об’єднує обидва локальні словники. Рядки можуть перетинатися."
)
PERIOD_NOTE = (
    "Справу віднесено до одного періоду за початковим роком або роком заголовка розділу. "
    "У клітинці подано кількість справ, частку серед усіх справ періоду та зміну у відсоткових пунктах "
    "відносно попереднього періоду. Прочерк означає брак даних для порівняння."
)
MARITIME_NOTE = (
    "Для морського блоку використано поняття Тезауруса ООН. Додаткові правила для господарства, "
    "освіти, соціальної сфери, пожежної охорони та втеч укладено за лексикою описів. "
    "Обидва набори правил застосовуються до українських і російських заголовків."
)
LOCAL_TOTAL = "ДАМО · обидва словники"
SOURCE_FILE = "dictionary_contributions.csv"
PERIOD_FILE = "themes_by_period.csv"
INVENTORY_GRID = "topic_inventory.csv"
DECADE_GRID = "topic_decades.csv"


OVERVIEW_LIMIT = 11
OTHER = ("other", "other")
OTHER_LABEL = "Other classified topics"


def topic_grids(directory, active, categories, inventories, decades, get_decade):
    """Rank once per scope. Count each file once in the union of the remaining topics."""
    totals = Counter(cid for record in active for cid in set(record.categories))
    ranked = sorted(categories, key=lambda c: -totals[c.id])
    leading = ranked[:OVERVIEW_LIMIT]
    remaining = {c.id for c in ranked[OVERVIEW_LIMIT:] if totals[c.id]}
    by_sheet = {key: Counter() for key in inventories}
    by_decade = {key: Counter() for key in decades}
    for record in active:
        keys = {("category", cid) for cid in record.categories}
        if remaining.intersection(record.categories):
            keys.add(OTHER)
        by_sheet[record.sheet_name].update(keys)
        decade = get_decade(record)
        if decade is not None:
            by_decade[decade].update(keys)

    topics = [("category", c.id, c.macroblock, c.label) for c in ranked]
    overview = {("category", c.id): c.label for c in leading if totals[c.id]}
    if remaining:
        topics.insert(OVERVIEW_LIMIT, (*OTHER, "", OTHER_LABEL))
        overview[OTHER] = OTHER_LABEL
    for filename, grid, labels in (
        (INVENTORY_GRID, by_sheet, inventories),
        (DECADE_GRID, by_decade, {d: f"{d}–{d + 9}" for d in decades}),
    ):
        write_csv(directory / filename,
                  ["level", "macroblock", "topic", "label", "column_id", "column_label", "cases"],
                  ({"level": level, "macroblock": block, "topic": key, "label": label,
                    "column_id": column, "column_label": labels[column], "cases": counts[level, key]}
                   for level, key, block, label in topics for column, counts in grid.items()))
    return overview, by_sheet, by_decade


def maritime_links():
    return " · ".join(f"[{name}](https://metadata.un.org/skosmos/thesaurus/en/page/{code})"
                      for name, code in historical_topics.MARITIME_SOURCES.values())


def period_starts(chronology):
    starts = chronology.get("period_starts", DEFAULT_STARTS)
    if (not isinstance(starts, list) or any(type(year) is not int or not 1 <= year <= 9999 for year in starts)
            or starts != sorted(set(starts))):
        raise ValueError("chronology.period_starts: expected distinct years in ascending order")
    return starts


def subject_sources(record, groups):
    sources = set()
    language_pack = f"{record.language}.yaml"
    for category in record.categories:
        matches = record.subject_matches.get(category, ())
        if not matches or category in record.inherited_categories:
            sources.add(language_pack)
        for match in matches:
            for cid in match.matches:
                if cid in groups:
                    sources.add(groups[cid]["source"].split("/")[-1])
                elif cid in restrictions.SOURCES:
                    sources.add("state_restrictions")
                elif cid.startswith("history_"):
                    sources.add("maritime" if category in historical_topics.MARITIME_SOURCES else "historical_topics")
                else:
                    sources.add(language_pack)
        # Weighted rules can coexist with a structured title match in one category.
        if len(record.evidence.get(category, ())) > len(matches):
            sources.add(language_pack)
    return sources


def contributions(active):
    profile = inventory_profile()
    local = {path.split("/")[-1] for path in profile["sources"]}
    matched, exclusive = Counter(), Counter()
    classified = 0
    for record in active:
        if not record.categories:
            continue
        classified += 1
        sources = subject_sources(record, profile["groups"])
        matched.update(sources)
        if len(sources) == 1:
            exclusive.update(sources)
        if local & sources:
            matched["damo_total"] += 1
            if sources <= local:
                exclusive["damo_total"] += 1
    return [
        {"source": source, "supported": count, "exclusive": exclusive[source],
         "overlap": count - exclusive[source], "classified": classified,
         "supported_without_source": classified - exclusive[source], "total": len(active),
         "coverage_percent": f"{100 * classified / len(active):.2f}",
         "other_sources_percent": f"{100 * (classified - exclusive[source]) / len(active):.2f}"}
        for source, count in sorted(matched.items())
    ]


def period_rows(active, categories, starts, basis):
    dated = []
    for record in active:
        origin = basis(record)
        if origin in {"dates_field", "section_heading"}:
            year = record.start_year if origin == "dates_field" else record.section_year
            dated.append((year, origin, record))
    if not dated:
        return []
    first = min(year for year, _, _ in dated)
    last = max(year for year, _, _ in dated)
    edges = [first, *(year for year in starts if first < year <= last), last + 1]
    totals, headings, covered = Counter(), Counter(), Counter()
    counts = [Counter() for _ in edges[:-1]]
    for year, origin, record in dated:
        index = bisect_right(edges, year) - 1
        totals[index] += 1
        headings[index] += origin == "section_heading"
        covered[index] += bool(record.categories)
        counts[index].update(("category", key) for key in set(record.categories))
        counts[index].update(("macroblock", key) for key in set(record.macroblocks))
    rows = []
    blocks = list(dict.fromkeys(category.macroblock for category in categories))
    topics = [("macroblock", key) for key in blocks] + [("category", c.id) for c in categories]
    for kind, key in topics:
        previous = None
        for i, (start, end) in enumerate(zip(edges, edges[1:])):
            n, count = totals[i], counts[i][kind, key]
            share = 100 * count / n if n else None
            rows.append({
                "level": kind, "topic": key, "first_year": start, "last_year": end - 1,
                "total": n, "classified": covered[i], "from_section": headings[i],
                "excluded_undated_or_invalid": len(active) - len(dated), "cases": count,
                "share_percent": f"{share:.2f}" if n else "",
                "change_pp": f"{share - previous:+.2f}" if n and previous is not None else "",
            })
            previous = share
    return rows


def write_tables(directory, active, categories, chronology, basis):
    sources = contributions(active)
    periods = period_rows(active, categories, period_starts(chronology), basis)
    write_csv(directory / SOURCE_FILE,
              ["source", "supported", "exclusive", "overlap", "classified", "supported_without_source", "total",
               "coverage_percent", "other_sources_percent"],
              sources)
    write_csv(directory / PERIOD_FILE,
              ["level", "topic", "first_year", "last_year", "total", "classified", "from_section",
               "excluded_undated_or_invalid", "cases", "share_percent", "change_pp"], periods)
    return sources, periods, len(active)


def read_tables(directory, total):
    def read(name):
        path = directory / name
        if not path.is_file():
            return []
        with path.open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream, delimiter=";"))
    return read(SOURCE_FILE), read(PERIOD_FILE), total


def display_tables(comparisons, visual):
    sources, periods, total = comparisons
    tr = Report(visual).text
    names = {"damo_total": tr(LOCAL_TOTAL), "historical_topics": tr("Додаткові предметні правила"),
             "maritime": tr("Морський блок"), "state_restrictions": tr("Державний контроль, цензура й обмеження")}
    header = [tr(label) for label in ("Джерело", "Збіги у справах", "Лише це джерело",
                                      "Спільно з іншими", "З іншими підставами")]
    data = [[names.get(r["source"], r["source"]), r["supported"], r["exclusive"], r["overlap"],
             f"{r['supported_without_source']} ({r['other_sources_percent']}%)"] for r in sources]
    yield tr(CONTRIBUTION), tr(SOURCE_NOTE), header, data, SOURCE_FILE
    columns, matrix = {}, {}
    for row in periods:
        start = row["first_year"]
        columns[start] = f"{start}–{row['last_year']} (n={row['total']})"
        key = row["topic"]
        group = "categories" if row["level"] == "category" else "macroblocks"
        label = visual.label(group, key, key)
        delta = row["change_pp"] or "—"
        cell = f"{row['cases']} · {row['share_percent']}% ({delta})" if row["share_percent"] != "" else "—"
        matrix.setdefault((group, key), [label]).append(cell)
    excluded = periods[0]["excluded_undated_or_invalid"] if periods else total
    note = tr(PERIOD_NOTE) + " " + tr("Поза періодами через відсутні або некоректні дати — {0}.", excluded)
    for group, heading in (("macroblocks", "Тематичні блоки"), ("categories", "Тематичні категорії")):
        if group == "categories" and not periods:
            break
        yield (tr(PERIODS) if group == "macroblocks" else tr("Рубрики за періодами"),
               note if group == "macroblocks" else "", [tr(heading), *columns.values()],
               [values for (kind, _), values in matrix.items() if kind == group], PERIOD_FILE)


def markdown(comparisons, visual):
    lines = []
    for title, note, headers, rows, name in display_tables(comparisons, visual):
        lines.extend(["", ("## " if note else "### ") + title, ""])
        if note:
            lines.extend([note, ""])
        if rows:
            lines.extend(["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)])
            lines.extend("| " + " | ".join(str(v).replace("|", "\\|") for v in row) + " |" for row in rows)
        lines.extend(["", f"`{name}`"])
    return lines
