"""Workbook report assembled from existing results, without reclassification."""
from __future__ import annotations

import csv
import html
from collections import Counter
from dataclasses import replace
from functools import lru_cache, partial
from pathlib import Path
from urllib.parse import quote, urlencode

from models import Issue, Record
from localization import REPORT_CREDITS, REPORT_LANGUAGES, Report, Visualization
from language_packs import LanguageRegistry
from geography import MAP_FILENAME, VIEWS
from udc_report import category_anchor_labels, udc_class_url, udc_reference
from report_utils import json_for_script
import restrictions
import thematic_reports
import historical_topics
import topic_details


CHARTS = {
    "cases_by_decade": "Справи за десятиліттями",
    "cases_by_year": "Справи за роками й описами",
    "thematic_categories": "Тематичні категорії",
    "classification_coverage": "Покриття класифікацією",
    "document_types": "Згадки типів документів",
    "themes_by_decade": "Теми за десятиліттями",
}
INTERACTIVE = {
    "theme_links.html": "Зв’язки між темами справ",
    "terminology_evolution.html": "Еволюція термінології",
}


def _escape(value) -> str:
    return html.escape(str(value if value is not None else "—"), quote=True)


def _url(path: Path, root: Path) -> str:
    return quote(path.relative_to(root).as_posix(), safe="/")


def _link(path: Path, root: Path, label: str | None = None, report: Report = Report()) -> str:
    return f'<a href="{_url(path, root)}">{_escape(label or path.name)}</a>'


def _table(headers, rows, tr=Report().text, *, cell_html=_escape) -> str:
    rows = list(rows)
    if not rows:
        return tr('<p class="muted">No data for this scope.</p>')
    head = "".join(f'<th scope="col">{_escape(value)}</th>' for value in headers)
    body = "".join("<tr>" + "".join(f"<td>{cell_html(value)}</td>" for value in row)
                   + "</tr>" for row in rows)
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def _classification_methodology(root, report):
    tr = report.text
    language = report.visual.language
    collection = restrictions.COLLECTION if language in restrictions.LANGUAGES else restrictions.COLLECTION_EN
    rows = [
        (
            _escape(report.visual.label("categories", cid, cid)),
            (f'<a href="{source.descriptor_url}">{_escape(source.descriptor)}</a>'
             if source.descriptor else _escape(tr("Авторське правило"))),
            _escape(source.documents or "—"),
            _escape(source.examples(language)),
        )
        for cid, source in restrictions.SOURCES.items()
    ]
    examples_label = ("Приклади пошукових форм" if language in restrictions.LANGUAGES
                      else "Приклади пошукових форм в англійському перекладі")
    headers = ("Category", "Дескриптор Тезауруса ООН", "№ документа у збірнику", examples_label)
    links = [
        f'<a href="{restrictions.METHODOLOGY_URL}">{_escape(tr("Докладна методологія й перевірка"))}</a>',
    ]
    for name, label in (
        ("vocabulary_alignment.csv", "Джерела і пошукові форми (CSV)"),
        ("thematic_evidence.csv", "Thematic evidence for each file (CSV)"),
    ):
        path = root / "tables" / name
        if path.is_file():
            links.append(_link(path, root, tr(label)))
    marine_links = " · ".join(
        f'<a href="{restrictions.UNBIS}/en/page/{code}">{_escape(name)}</a>'
        for name, code in historical_topics.MARITIME_SOURCES.values()
    )
    return (
        f'<section id="methodology"><h2>{_escape(tr("Методологія тематичної класифікації"))}</h2>'
        f'<p>{_escape(tr(restrictions.GENERAL_METHOD))}</p>'
        f'<h3>{_escape(tr("Державний контроль, цензура й обмеження"))}</h3>'
        f'<p>{_escape(tr("Версія правил {0}.", restrictions.VERSION))} {_escape(tr(restrictions.PROVENANCE))}</p>'
        f'<p>{_escape(tr("Джерело історичних формулювань"))} · '
        f'<a href="{restrictions.HISTORICAL_SOURCE}">{_escape(collection)}</a> (2013)</p>'
        + _table([tr(header) for header in headers], rows, tr, cell_html=str)
        + f'<p>{_escape(tr(restrictions.SCOPE))}</p><ul>'
        + "".join(f"<li>{link}</li>" for link in links)
        + f'</ul><p>{_escape(tr(thematic_reports.MARITIME_NOTE))}</p><p>{marine_links}</p></section>'
    )


def _csv_preview(path: Path, limit: int):
    if not path.is_file():
        return None
    # Keep the HTML bounded even for large source collections.
    rows = []
    count = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream, delimiter=";"):
            count += 1
            if len(rows) < limit:
                rows.append(row)
    return rows, count


def _csv_table(path: Path, root: Path, columns, limit: int = 50, *,
               report: Report, preview, with_category_udc: bool = False) -> str:
    tr = report.text
    result = preview(path, limit)
    if result is None:
        return tr('<p class="muted">The table was not generated.</p>')
    raw_rows, count = result
    headers = [label for _, label in columns]
    rows = [[_escape(report.csv_value(row, key)) for key, _ in columns] for row in raw_rows]
    if with_category_udc:
        headers.append(tr('Broader UDC class'))
        for cells, row in zip(rows, raw_rows):
            cells.append(_udc_links(category_anchor_labels(row.get("category_id"), report.visual.language), report))
    note = tr('Showing {0} of {1} rows. ', len(rows), count) if count > limit else ""
    return (_table(headers, rows, tr=tr, cell_html=str)
            + f'<p class="muted">{note}{_link(path, root, tr('Full CSV table'))}</p>')


def _udc_links(indexes, report):
    links = [
        f'<a href="{_escape(udc_class_url(code, report.visual.language))}" '
        f'title="{_escape(label)}" aria-label="{_escape(code + " — " + label)}">{_escape(code)}</a>'
        for code, label in indexes
    ]
    return " · ".join(links) or _escape(report.text('No UDC class assigned'))


def _files(paths, root: Path, report: Report = Report()) -> str:
    tr = report.text
    links = "".join(f"<li>{_link(path, root, report=report)}</li>" for path in sorted(paths) if path.is_file())
    return f"<ul>{links}</ul>" if links else tr('<p class="muted">No files.</p>')


def html_report_paths(visual: Visualization) -> dict[str, str]:
    return {code: "report.html" if code == visual.language else f"report.{code}.html"
            for code in visual.report_languages()}


FLAGS = {
    "uk": '<path fill="#005bbb" d="M0 0h24v8H0z"/><path fill="#ffd500" d="M0 8h24v8H0z"/>',
    "en": '<path fill="#012169" d="M0 0h24v16H0z"/><path d="m0 0 24 16M24 0 0 16" stroke="#fff" stroke-width="4"/><path d="m0 0 24 16M24 0 0 16" stroke="#c8102e" stroke-width="1.4"/><path d="M12 0v16M0 8h24" stroke="#fff" stroke-width="6"/><path d="M12 0v16M0 8h24" stroke="#c8102e" stroke-width="3.5"/>',
    "hr": '<path fill="#ff0000" d="M0 0h24v5.33H0z"/><path fill="#fff" d="M0 5.33h24v5.34H0z"/><path fill="#171796" d="M0 10.67h24V16H0z"/><path fill="#fff" d="M9 5h6v4.5c0 1.5-1.5 2.5-3 3-1.5-.5-3-1.5-3-3z"/><path fill="#f00" d="M9 5h2v2H9zm4 0h2v2h-2zm-2 2h2v2h-2zM9 9h2v2h-1zm4 0h2l-1 2h-1zm-2 2h2v1h-2z"/><path fill="#46a1e3" d="M9 4h1V3h1v1h2V3h1v1h1v1H9z"/>',
    "it": '<path fill="#009246" d="M0 0h8v16H0z"/><path fill="#fff" d="M8 0h8v16H8z"/><path fill="#ce2b37" d="M16 0h8v16h-8z"/>',
    "ru": '<path fill="#fff" d="M0 0h24v5.33H0z"/><path fill="#0039a6" d="M0 5.33h24v5.34H0z"/><path fill="#d52b1e" d="M0 10.67h24V16H0z"/>',
}


def _language_switch(paths, visual, tr) -> str:
    if len(paths) < 2:
        return ""
    links = []
    for code, path in paths.items():
        name = REPORT_LANGUAGES[code]
        current = ' aria-current="page"' if code == visual.language else ""
        flag = f'<svg viewBox="0 0 24 16" aria-hidden="true" focusable="false">{FLAGS[code]}</svg>'
        links.append(f'<a href="{path}" hreflang="{code}" lang="{code}"{current}>{flag}{_escape(name)}</a>')
    return f'<nav class="languages" aria-label="{_escape(tr("Report language"))}">{"".join(links)}</nav>'


TOPIC_TABLES = {
    "thematic_categories": (thematic_reports.INVENTORY_GRID, "Categories by inventory"),
    "themes_by_decade": (thematic_reports.DECADE_GRID, "Categories by decade"),
}


def _basis_cell(sources, report):
    if not sources:
        return "—"
    tr = report.text
    items = []
    for source, terms in sorted(sources.items()):
        samples = []
        for (origin, found, form), _ in terms.most_common(5):
            if origin == "inventory_section":
                form = tr("Inventory heading") + " · " + form
            if not found:
                form = tr("Dictionary form") + " · " + form
            samples.append(_escape(form))
        items.append(f'<li><code>{_escape(source)}</code><br>{" · ".join(samples)}</li>')
    summary = _escape(tr("Sources and examples"))
    return f'<details><summary>{summary}</summary><ul>{"".join(items)}</ul></details>'


def _topic_name(level, key, label, report):
    if level == "other":
        return report.text(thematic_reports.OTHER_LABEL)
    if level == "subcategory":
        return report.text(label)
    return report.visual.label("categories", key, label)


def _topic_details(path, csv_path, workbook, scope_title, report, back_url, title, rows, detail, case_page):
    tr = report.text
    visual = report.visual
    inventory = csv_path.name == thematic_reports.INVENTORY_GRID
    columns, matrix = {}, {}
    for row in rows:
        column = row["column_id"]
        label = row["column_label"]
        columns[column] = visual.description(column, label) if inventory else label
        key = row["level"], row["topic"], row["label"]
        matrix.setdefault(key, {})[column] = int(row["cases"])
    bases = detail
    heading = "".join(f'<th scope="col">{_escape(label)}</th>' for label in
                      (tr("Category"), tr("Total:").rstrip(":"), *columns.values(),
                       tr("Broader UDC class"), tr("Classification basis")))
    body = []
    has_other = False
    kind = "inventory" if inventory else "decade"
    for (level, key, label), counts in matrix.items():
        has_other |= level == "other"
        name = _topic_name(level, key, label, report)
        values = [counts.get(column, 0) for column in columns]
        selections = [(None, sum(values)), *zip(columns, values)]
        cells = []
        for column, value in selections:
            if not value:
                cells.append("<td>0</td>")
                continue
            params = {"view": kind, "topic": key}
            if column is not None:
                params["column"] = column
            href = case_page + "#" + urlencode(params)
            label = f"{name} · {columns[column] if column is not None else tr('Total:').rstrip(':')} · {value}"
            cells.append(f'<td><a class="case-count" href="{_escape(href)}" aria-label="{_escape(label)}">{value}</a></td>')
        if level == "other":
            indexes, basis = "—", "—"
        else:
            if level == "subcategory":
                codes = topic_details.topic_anchors(level, key)
                descriptions = udc_reference()["class_descriptions"]
                labels = [(code, descriptions[code][0 if visual.language == "uk" else 1]) for code in codes]
            else:
                labels = category_anchor_labels(key, visual.language)
            indexes = _udc_links(labels, report)
            basis = _basis_cell(bases.get(key), report)
        body.append(f'<tr class="{level}" id="topic-{_escape(key)}"><th scope="row">{_escape(name)}</th>'
                    f'{"".join(cells)}<td class="udc">{indexes}</td><td class="basis">{basis}</td></tr>')
    note = tr("A file may belong to several categories.")
    if has_other:
        note += " " + tr("Other classified topics counts each file once across the first-level categories below that row.")
    if not inventory:
        note += " " + tr("Only files with a valid start year or section year are included.")
    editor_note = tr("Second-level topics use their own title rules. Their counts are independent of the first-level assignments.")
    editor_note += " " + tr("UDC codes indicate broader subject classes.")
    editor_note += " " + tr("The CSV lists sources and matches for each file.")
    csv_url = "../../" + quote(csv_path.as_posix(), safe="/")
    evidence_url = "../../" + quote(csv_path.with_name(topic_details.EVIDENCE_FILE).as_posix(), safe="/")
    edition = udc_reference()
    title = _escape(title)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"""<!doctype html>
<html lang="{visual.language}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>
body{{margin:0;background:#f5f7fa;color:#203549;font:16px/1.5 system-ui,sans-serif}}
main{{max-width:1360px;margin:auto;padding:clamp(12px,3vw,32px)}}a{{color:#245c87}}
nav{{display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px}}
h1{{line-height:1.15;margin-bottom:.4em}}h1+p{{margin-top:0;color:#506880}}
.grid{{overflow:auto;max-height:74vh;border:1px solid #d7e1ea}}
table{{border-spacing:0;width:100%;font-size:14px;font-variant-numeric:tabular-nums}}
th,td{{padding:9px 12px;border-bottom:1px solid #d7e1ea;text-align:right;background:white}}
thead th{{position:sticky;top:0;z-index:2;background:#203f5a;color:white;vertical-align:bottom}}
th:first-child{{position:sticky;left:0;text-align:left;min-width:clamp(145px,26vw,340px)}}
thead th:first-child{{z-index:3}}tbody th{{font-weight:400}}tr.other ~ tr.category th{{padding-left:28px}}
.subcategory th{{padding-left:2.2rem;color:#324f65;background:#eef5fa}}
.subcategory td{{background:#f5f9fc}}
.udc,.basis{{text-align:left}}.udc{{min-width:6em}}.basis{{min-width:15em}}
.basis summary{{cursor:pointer}}.basis ul{{margin:.4em 0;padding-left:1.2em}}.basis li{{margin:.3em 0}}
.case-count{{display:inline-block;min-width:2ch;text-underline-offset:3px}}
tr:target>*{{background:#fff2d6}}
.other>*{{background:#dae9f5;color:#163f60;font-weight:700}}
td:nth-child(2){{font-weight:700;border-right:1px solid #d7e1ea}}
tbody tr:hover>*{{background:#fff2d6}}
@media print{{.grid{{max-height:none;overflow:visible}}nav{{display:none}}th,td{{padding:3px;font-size:9px}}}}
</style></head><body><main>
<nav><a href="{_escape(back_url)}">← {_escape(tr("Back to the main report"))}</a>
<a href="{_escape(csv_url)}">{_escape(tr("Full CSV table"))}</a>
<a href="{_escape(evidence_url)}">{_escape(tr("Thematic evidence for each file (CSV)"))}</a></nav>
<h1>{title}</h1><p>{_escape(workbook)} · {_escape(scope_title)}</p>
<p>{_escape(note)}</p><p>{_escape(editor_note)}</p>
<p><a href="{_escape(edition["edition_source"])}">{_escape(edition["edition"])}</a></p>
<div class="grid" tabindex="0">
<table aria-label="{title}"><thead><tr>{heading}</tr></thead><tbody>{''.join(body)}</tbody></table>
</div></main></body></html>""", encoding="utf-8")


def _write_topic_cases(path, suffix, report, tables):
    tr = report.text
    topics, inventories, decades, return_pages = {}, {}, {}, {}
    for chart, (rows, _) in tables.items():
        filename, _ = TOPIC_TABLES[chart]
        is_inventory = filename == thematic_reports.INVENTORY_GRID
        return_pages["inventory" if is_inventory else "decade"] = Path(filename).stem + suffix + ".html"
        for row in rows:
            key, label = row["column_id"], row["column_label"]
            if is_inventory:
                inventories[key] = report.visual.description(key, label)
            else:
                decades[key] = label
            topics[row["topic"]] = _topic_name(row["level"], row["topic"], row["label"], report)
    config = json_for_script({
        "topics": topics, "inventories": inventories, "decades": decades, "returnPages": return_pages,
        "total": tr("All cases in the selected topic"), "empty": tr("No cases in this selection."),
        "range": tr("Cases {0}–{1} of {2}"),
    })
    title = _escape(tr("Case list"))
    headers = "".join(f'<th scope="col">{_escape(tr(label))}</th>'
                      for label in ("Inventory", "Case number", "Dates", "Case title"))
    path.write_text(f"""<!doctype html>
<html lang="{report.visual.language}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>
body{{margin:0;background:#f5f7fa;color:#203549;font:16px/1.5 system-ui,sans-serif}}
main{{max-width:1160px;margin:auto;padding:clamp(12px,3vw,32px)}}a{{color:#245c87}}
h1{{line-height:1.15;margin-bottom:.4em}}#selection{{color:#506880}}
.grid{{overflow:auto;border:1px solid #d7e1ea;border-radius:5px}}
table{{width:100%;border-spacing:0;font-size:14px;background:white}}
th,td{{padding:9px 12px;border-bottom:1px solid #d7e1ea;text-align:left;vertical-align:top}}
thead th{{background:#203f5a;color:white}}td:last-child{{min-width:14em}}
td:nth-child(2){{white-space:nowrap}}td:nth-child(3){{min-width:7em;white-space:pre-line}}
tbody tr:nth-child(even){{background:#f2f6fa}}
#pagination{{display:flex;flex-wrap:wrap;gap:12px;margin:15px 0}}#pagination[hidden]{{display:none}}
button{{font:inherit;padding:.4em .8em}}a:focus-visible,button:focus-visible{{outline:2px solid #245c87;outline-offset:2px}}
</style></head><body><main>
<p><a id="back" href="{_escape(next(iter(return_pages.values())))}">← {_escape(tr("Back to the thematic table"))}</a></p>
<h1 id="topic">{title}</h1>
<p id="selection"></p><p id="range" aria-live="polite"></p>
<div class="grid" tabindex="0"><table><thead><tr>{headers}</tr></thead><tbody id="cases"></tbody></table></div>
<div id="pagination" hidden>
<button type="button" id="previous">{_escape(tr("Previous page"))}</button>
<button type="button" id="next">{_escape(tr("Next page"))}</button>
</div></main>
<script src="{topic_details.CASE_DATA_FILE}"></script>
<script>
const caseView = {config};
""" + _TOPIC_CASE_SCRIPT + """
</script></body></html>""", encoding="utf-8")


_TOPIC_CASE_SCRIPT = r"""
const heading = document.getElementById("topic");
const selection = document.getElementById("selection");
const range = document.getElementById("range");
const body = document.getElementById("cases");
const previous = document.getElementById("previous");
const next = document.getElementById("next");
const pagination = document.getElementById("pagination");
const pageSize = 100;
let matches = [];
let offset = 0;

function renderPage() {
    const end = Math.min(offset + pageSize, matches.length);
    const rows = document.createDocumentFragment();
    for (const record of matches.slice(offset, end)) {
        const row = document.createElement("tr");
        for (const value of [caseView.inventories[record.sheet] || record.sheet,
                             record.case, record.dates, record.title]) {
            const cell = document.createElement("td");
            cell.textContent = value || "—";
            row.append(cell);
        }
        rows.append(row);
    }
    body.replaceChildren(rows);
    range.textContent = matches.length
        ? caseView.range.replace(/{([012])}/g, (_, i) => [offset + 1, end, matches.length][i])
        : caseView.empty;
    pagination.hidden = matches.length <= pageSize;
    previous.disabled = offset === 0;
    next.disabled = end === matches.length;
}

function selectCases() {
    const params = new URLSearchParams(location.hash.slice(1));
    const kind = params.get("view") === "decade" ? "decade" : "inventory";
    const key = params.get("topic");
    const column = params.get("column");
    const columns = kind === "decade" ? caseView.decades : caseView.inventories;
    const returnPage = caseView.returnPages[kind];
    if (returnPage) {
        document.getElementById("back").href = returnPage + "#topic-" + encodeURIComponent(key || "");
    }
    heading.textContent = Object.hasOwn(caseView.topics, key) ? caseView.topics[key] : document.title;
    selection.textContent = column === null ? caseView.total : (Object.hasOwn(columns, column) ? columns[column] : "");
    const ids = Object.hasOwn(topicCases.topics, key) ? topicCases.topics[key] : [];
    matches = ids.map(id => topicCases.cases[id]).filter(record => {
        if (kind === "decade") {
            return record.decade && (column === null || record.decade === column);
        }
        return column === null || record.sheet === column;
    });
    offset = 0;
    renderPage();
}

previous.addEventListener("click", () => { offset -= pageSize; renderPage(); range.scrollIntoView(); });
next.addEventListener("click", () => { offset += pageSize; renderPage(); range.scrollIntoView(); });
window.addEventListener("hashchange", selectCases);
selectCases();
"""


def _document_type_details(path, csv_path, workbook, scope_title, report, back_url, rows):
    tr = report.text
    inventories = {}
    for row in rows:
        inventories.setdefault(row["sheet_name"], []).append(row)
    headings = [tr("Document type"), tr("Titles with a mention"), tr("Share of the inventory")]
    navigation, sections = [], []
    for number, entries in enumerate(inventories.values(), start=1):
        label = _escape(report.csv_value(entries[0], "description"))
        anchor = f"inventory-{number}"
        total = entries[0]["description_titles_total"]
        navigation.append(f'<li><a href="#{anchor}">{label}</a></li>')
        cells = [
            (report.csv_value(entry, "document_type_label"), entry["titles"],
             f'{entry["percent_of_description_titles"]}%' if total != "0" else "—")
            for entry in sorted(entries, key=lambda entry: int(entry["titles"]), reverse=True)
        ]
        sections.append(f'<section id="{anchor}"><h2>{label}</h2>'
                        f'<p>{_escape(tr("Titles analysed in this inventory: {0}", total))}</p>'
                        f'{_table(headings, cells, tr=tr)}</section>')
    title = _escape(tr("Document type mentions by inventory"))
    csv_url = "../../" + quote(csv_path.as_posix(), safe="/")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'''<!doctype html>
<html lang="{report.visual.language}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>
body{{margin:0;background:#f5f7fa;color:#203549;font:16px/1.55 system-ui,sans-serif}}
main{{max-width:960px;margin:auto;padding:clamp(12px,4vw,28px)}}a{{color:#245c87}}
section{{margin-top:32px}}h1,h2{{line-height:1.2}}.table-wrap{{overflow:auto}}
table{{width:100%;min-width:360px;border-collapse:collapse;background:white}}
th,td{{padding:8px 12px;border-bottom:1px solid #d7e1ea;text-align:left}}
th{{background:#e8f0f7}}th:not(:first-child),td:not(:first-child){{text-align:right}}
</style></head><body><main>
<p><a href="{_escape(back_url)}">{_escape(tr("Back to the main report"))}</a></p>
<h1>{title}</h1><p>{_escape(workbook)} · {_escape(scope_title)}</p>
<p>{_escape(tr("These are mentions in titles. The contents of the underlying files have not been verified."))}</p>
<p>{_escape(tr("Each share uses all analysed titles in the corresponding inventory. A title can mention several document types."))}</p>
<p><a href="{_escape(csv_url)}">{_escape(tr("Full CSV table"))}</a></p>
<nav aria-label="{_escape(tr("Report sections"))}"><ul>{''.join(navigation)}</ul></nav>
{''.join(sections)}
</main></body></html>
''', encoding="utf-8")


def write_html_report(
    root: Path, workbook_name: str, scopes: dict[str, list[Record]],
    issues: list[Issue], script_version: str, dictionary_version: str,
    macroblock_labels: dict[str, str],
    visual: Visualization | None = None,
    language_registry: LanguageRegistry | None = None,
    manifest_path: Path | None = None,
    year_bounds: tuple[int, int] = (1500, 2099),
) -> Path:
    """Write language views of one workbook using shared results and CSV previews."""
    visual = visual or Visualization.from_config({})
    paths = html_report_paths(visual)
    registry = language_registry or LanguageRegistry.load()
    preview = lru_cache(maxsize=None)(_csv_preview)
    document_details = {}
    prepared = {}
    for scope, records in scopes.items():
        csv_path = root / "tables" / scope / "document_types_by_description.csv"
        if csv_path.is_file():
            with csv_path.open(encoding="utf-8-sig", newline="") as stream:
                document_details[scope] = list(csv.DictReader(stream, delimiter=";"))
        active = [record for record in records if record.status == "case"]
        sheets = {record.sheet_name for record in records}
        years = [year for record in active if record.has_valid_dates(*year_bounds)
                 for year in (record.start_year, record.end_year)
                 if year is not None]
        topic_tables = {}
        for chart, (filename, _) in TOPIC_TABLES.items():
            path = root / "tables" / scope / filename
            if path.is_file():
                with path.open(encoding="utf-8-sig", newline="") as stream:
                    topic_tables[chart] = list(csv.DictReader(stream, delimiter=";"))
        if source_rows := next((rows for rows in topic_tables.values() if rows), None):
            by_inventory, by_decade, case_data = topic_details.prepare_details(
                root / "tables" / scope, root / "tables" / "thematic_evidence.csv",
                active, year_bounds, source_rows,
            )
            topic_details.write_case_data(root / "figures" / scope / topic_details.CASE_DATA_FILE, case_data)
            topic_tables = {
                chart: (topic_details.enrich_table(root / "tables" / scope / filename, rows, detail), detail[1])
                for (chart, (filename, _)), detail in zip(TOPIC_TABLES.items(), (by_inventory, by_decade))
                if (rows := topic_tables.get(chart))
            }
        else:
            topic_tables = {}
        prepared[scope] = {
            "topic_tables": topic_tables,
            "comparisons": thematic_reports.read_tables(root / "tables" / scope, len(active)),
            "files": len(active),
            "inventories": len(sheets),
            "range": f"{min(years)}–{max(years)}" if years else "",
            "refs": {(r.source_archive, r.source_fond) for r in records},
            "issues": Counter(issue.level for issue in issues
                              if scope == "combined" or not issue.sheet_name or issue.sheet_name in sheets),
            "notices": list(registry.notices({r.language for r in records})),
            "subject": sum(bool(r.categories) for r in active),
            "context": sum(not r.categories and bool(r.context_categories) for r in active),
            "skipped": sum(r.language not in registry.languages for r in active),
            "empty_dates": sum(not r.dates_raw for r in active),
            "missing_year": sum(r.start_year is None and r.end_year is None for r in active),
            "missing_folios": sum(r.pages is None for r in active),
            "flagged": sum(bool(r.review_flags) for r in active),
            "withdrawn": sum(r.status == "withdrawn" for r in records),
            "blocks": Counter(block for r in active for block in set(r.macroblocks)),
        }
    for code, path in paths.items():
        page_visual = replace(visual, language=code)
        page = _render_report(root, workbook_name, prepared, script_version, dictionary_version,
                              macroblock_labels, page_visual, registry, manifest_path, paths,
                              preview, document_details)
        (root / path).write_text(page, encoding="utf-8")
    return root / paths[visual.language]


def _render_report(root, workbook_name, prepared, script_version, dictionary_version,
                   macroblock_labels, visual, registry, manifest_path, paths, preview,
                   document_details) -> str:
    report = Report(visual)
    tr = report.text
    table = partial(_table, tr=tr)
    csv_table = partial(_csv_table, report=report, preview=preview)
    files = partial(_files, report=report)
    alignment_path = root / "tables" / "vocabulary_alignment.csv"
    evidence_path = root / "tables" / "thematic_evidence.csv"
    udc_section = ""
    if alignment_path.is_file() and evidence_path.is_file():
        provenance = registry.reference.get("provenance", {})
        source = "https://udcsummary.info/php/index.php?lang=" + visual.language
        alignment = csv_table(alignment_path, root, [
            ("category", tr('Category')), ("concept_id", tr('Concept ID')),
            ("label_" + visual.language if visual.language in {"uk", "hr", "it"} else "label_en", tr('Concept')),
            ("role", tr('Concept role')), ("udc_codes", tr('Broader UDC class')),
            ("scope_note_uk" if visual.language == "uk" else "scope_note", tr('Scope note')),
        ], limit=len(registry.reference["concepts"]))
        edition = udc_reference()
        udc_section = tr('''<section id="udc"><h2>Тематика та УДК</h2>
<p>Індекси УДК відображають авторське зіставлення з ширшими тематичними класами. Таблиця підстав містить словникові збіги й правила, за якими визначено тематику.</p>
<p>Еталонний словник {0} · Дата звірення з джерелами УДК {1} · <a href="{2}">UDC Summary</a></p>
<p>Видання таблиць УДК — <a href="{5}">{6}</a>.</p>
{3}<p>{4}</p></section>''',
            _escape(registry.reference["version"]), _escape(provenance.get("checked_on")),
            _escape(source), alignment, _link(evidence_path, root, tr('Thematic evidence for each file (CSV)')),
            _escape(edition["edition_source"]), _escape(edition["edition"]))
    sections, navigation = [], []
    ordered = sorted(prepared, key=lambda key: (key != "combined", key))
    for number, scope in enumerate(ordered):
        stats = prepared[scope]
        total = stats["files"]
        counts = stats["issues"]
        refs = sorted(tr('{0}, fond {1}', visual.label('archives', archive, archive), fond)
                      for archive, fond in stats["refs"])
        title = tr('Combined workbook scope') if scope == "combined" else "; ".join(refs) or scope
        anchor = f"scope-{number}"
        navigation.append(f'<a href="#{anchor}">{_escape(title)}</a>')
        tables, figures, reports = (root / folder / scope for folder in ("tables", "figures", "reports"))
        year_range = stats["range"] or tr('Not determined')
        subject = stats["subject"]
        context = stats["context"]

        def percent(value):
            return f"{value / total * 100:.2f}" if total else "—"

        cards = "".join(f'<article class="card"><strong>{_escape(value)}</strong><span>{label}</span></article>'
                        for value, label in ((total, tr('files analysed')),
                                             (stats["inventories"], tr('inventories')), (year_range, tr('file date range'))))
        for message, languages in stats["notices"]:
            cards += '<p class="note">' + _escape(tr(message, languages)) + '</p>'
        quality = table([tr('Metric'), tr('Count')], [
            (tr('Errors'), counts["ERROR"]), (tr('Warnings'), counts["WARNING"]),
            (tr('Empty date fields'), stats["empty_dates"]),
            (tr('No file year determined'), stats["missing_year"]),
            (tr('No folio count determined'), stats["missing_folios"]),
            (tr('Files flagged for expert review'), stats["flagged"]),
            (tr('Withdrawn entries'), stats["withdrawn"]),
        ])
        skipped = stats["skipped"]
        coverage = table([tr('Classification status'), tr('Files'), tr('% of all files in this scope')], [
            (label, value, percent(value)) for label, value in (
                (tr('Subject assigned'), subject), (tr('Context only'), context),
                (tr('Unclassified'), total - subject - context - skipped),
                (tr('Skipped for language'), skipped))])
        descriptions = csv_table(tables / "description_summary.csv", root, [
            ("description", tr('Inventory')), ("cases_in_analysis", tr('Files')),
            ("withdrawn_records", tr('Withdrawn')), ("subject_classified", tr('Subject assigned')),
            ("context_only", tr('Context only')), ("unclassified", tr('Unclassified'))])
        categories = csv_table(tables / "category_counts.csv", root, [
            ("category_label", tr('Category')), ("cases", tr('Files')),
            ("percent_of_analyzed_titles", tr('% of all files in this scope')),
            ("eligible_titles", tr('Titles eligible for thematic classification')),
            ("percent_of_eligible_titles", tr('% of eligible titles'))], with_category_udc=True)
        blocks = stats["blocks"]
        block_table = table([tr('Thematic block'), tr('Files'), tr('% of all files in this scope')],
                             [(visual.label("macroblocks", key, label), blocks[key], percent(blocks[key]))
                              for key, label in macroblock_labels.items()])
        for title_text, note, headers, rows, filename in thematic_reports.display_tables(stats["comparisons"], visual):
            path = tables / filename
            if not path.is_file():
                continue
            body = (f"<p>{_escape(note)}</p>" if note else "") + table(headers, rows)
            body += "<p>" + _link(path, root, tr("Full CSV table")) + "</p>"
            if filename == thematic_reports.PERIOD_FILE and not note:
                block_table += f"<details><summary>{_escape(title_text)}</summary>{body}</details>"
            else:
                block_table += f"<h3>{_escape(title_text)}</h3>{body}"
        chronology = csv_table(tables / "cases_by_decade.csv", root, [("decade", tr('Decade')), ("cases", tr('Files'))])
        types = csv_table(tables / "document_type_counts.csv", root, [
            ("document_type_label", tr('Document type')), ("titles", tr('Titles with a mention')),
            ("percent_of_analyzed_titles", tr('% of all files in this scope'))])
        suffix = "" if paths[visual.language] == "report.html" else f".{visual.language}"
        detail_links = {}
        case_page = f"topic_cases{suffix}.html"
        for chart, (rows, bases) in stats["topic_tables"].items():
            filename, caption = TOPIC_TABLES[chart]
            details_path = figures / (Path(filename).stem + suffix + ".html")
            _topic_details(details_path, (tables / filename).relative_to(root), workbook_name, title,
                           report, f"../../{paths[visual.language]}#{anchor}-{chart}", tr(caption),
                           rows, bases, case_page)
            detail_links[chart] = _link(details_path, root, tr(caption))
        if stats["topic_tables"]:
            _write_topic_cases(figures / case_page, suffix, report, stats["topic_tables"])
        if rows := document_details.get(scope):
            details_path = figures / f"document_types_by_description{suffix}.html"
            _document_type_details(
                details_path, (tables / "document_types_by_description.csv").relative_to(root),
                workbook_name, title, report, f"../../{paths[visual.language]}#{anchor}", rows,
            )
            detail_links["document_types"] = _link(details_path, root, tr("Details by inventory"))
        charts = []
        for chart, label in CHARTS.items():
            stem = chart
            label = visual.text(label)
            if chart in TOPIC_TABLES or chart == "document_types":
                stem += suffix
            image = next((figures / (stem + suffix) for suffix in (".png", ".svg")
                          if (figures / (stem + suffix)).is_file()), None)
            if image:
                caption = _escape(label)
                if chart in detail_links:
                    caption += f"<br>{detail_links.pop(chart)}"
                charts.append(f'<figure id="{anchor}-{chart}"><img loading="lazy" src="{_url(image, root)}" alt="{_escape(label)}">'
                              f'<figcaption>{caption}</figcaption></figure>')
        for chart, link in detail_links.items():
            fallback = f'<p id="{anchor}-{chart}">{link}</p>'
            if chart == "document_types":
                types += fallback
            else:
                block_table += fallback
        chart_html = "".join(charts) or tr('<p class="muted">Static charts were not generated. Tables and interactive reports are available below.</p>')
        interactive = "".join(f"<li>{_link(figures / name, root, visual.text(label))}</li>"
                              for name, label in INTERACTIVE.items() if (figures / name).is_file())
        if (figures / MAP_FILENAME).is_file():
            map_url = _url(figures / MAP_FILENAME, root)
            views = " · ".join(
                f'<a href="{map_url}#{key}">{_escape(visual.text(label))}</a>'
                for key, (label, _) in VIEWS.items()
            )
            interactive += f'<li>{_escape(tr("Geography"))} ({views})</li>'
        interactive = f'<ul class="interactive">{interactive}</ul>' if interactive else tr('<p>No interactive reports.</p>')
        report_files = files(reports.glob("*"), root)
        table_files = files(tables.glob("*.csv"), root)
        sections.append(tr('''<section id="{0}"><h2>{1}</h2>
<p class="muted">{2}</p><div class="cards">{3}</div>
<h3>Склад за описами</h3>{4}
<h3>Якість даних</h3>{5}{6}
<h3>Покриття тематичною класифікацією</h3>{7}
<p>Покриття розраховано від усіх справ поточного зрізу. До доступних для класифікації належать справи, для мови аркуша яких є тематичний словник.</p>
<h3>Тематичні категорії</h3>{8}<h3>Тематичні блоки</h3>{9}
<p>Одна справа може належати до кількох категорій і блоків; сума їхніх часток може перевищувати 100%.</p>
<h3>Хронологія</h3>{10}
<p>Десятиліття визначено за початковим роком справи або роком розділу за чинними правилами аналізу.
Річні ряди враховують діапазон дат; деталі збережено в таблицях хронології.</p>
<h3>Типи документів</h3>{11}
<p>Показано згадки в заголовках, а не перевірений склад документів усередині справ.</p>
<p>{15}</p><h3>Графіки</h3>{12}<h3>Інтерактивні звіти</h3>{13}
<details><summary>Усі таблиці цього зрізу</summary>{14}</details>
<p><a href="#top">До початку</a></p></section>''', anchor, _escape(title), _escape('; '.join(refs)), cards, descriptions, quality, report_files, coverage, categories, block_table, chronology, types, chart_html, interactive, table_files,
            _escape(tr('Included in analysis: {0} · Withdrawn: {1}', total, stats["withdrawn"]))))
    exports = files((root / "thematic_exports").rglob("*"), root)
    general = files([root / "run_manifest.json", *(root / "tables").glob("*.csv")], root)
    if manifest_path is not None and not manifest_path.is_file():
        general += "<ul><li>" + _link(manifest_path, root, report=report) + "</li></ul>"
    page = tr('''<!doctype html>
<html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Аналіз архівних описів — {0}</title>
<style>
:root{color-scheme:light;--ink:#203549;--line:#d7e1ea;--blue:#245c87}
*{box-sizing:border-box}body{margin:0;background:#f5f7fa;color:var(--ink);font:16px/1.55 system-ui,sans-serif}
main{max-width:1200px;margin:auto;padding:28px}h1{font-size:30px}h2{margin-top:48px;border-bottom:3px solid var(--blue);padding-bottom:10px}h3{margin-top:28px}
a{color:var(--blue);overflow-wrap:anywhere}nav{display:flex;flex-wrap:wrap;gap:10px 22px}.muted,figcaption{color:#546778;font-size:14px}
.languages{gap:8px;margin:12px 0 18px}.languages a{display:inline-flex;align-items:center;gap:7px;padding:5px 9px;border:1px solid var(--line);border-radius:6px;background:white;text-decoration:none}.languages a[aria-current]{border-color:var(--blue);font-weight:650}.languages a:hover,.languages a:focus-visible{text-decoration:underline}.languages svg{width:24px;height:16px;border-radius:2px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin:20px 0}.card{background:white;border:1px solid var(--line);border-radius:10px;padding:18px}.card strong,.card span{display:block}.card strong{font-size:26px}
.table-wrap{overflow:auto;background:white;border:1px solid var(--line)}table{border-collapse:collapse;width:100%;font-size:14px}th,td{padding:10px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}th{background:#e8f0f7}tr:nth-child(even){background:#f8fafc}
figure{margin:20px 0;padding:12px;background:white;border:1px solid var(--line)}img{max-width:100%;height:auto;display:block;margin:auto}figcaption{text-align:center}
.note{padding:14px 18px;background:#fff5db;border-left:4px solid #c38a25}summary{cursor:pointer;font-weight:600}li{margin:6px 0}footer{margin:32px 0;font-size:14px}
@media(max-width:600px){main{padding:14px}h1{font-size:24px}}
@media print{body{background:white}nav,details{display:none}main{max-width:none;padding:0}figure,.card{break-inside:avoid}}
</style></head><body><main id="top"><h1>Аналіз архівних описів</h1>
{10}
<p>Вхідна книга: <strong>{1}</strong></p>
<p class="muted">Програма {2} · словники {3}</p>
<p class="note">Спільний зріз охоплює всі описи однієї книги. Підсумки окремих фондів є його складовими:
їх не потрібно додавати до спільного підсумку. Аналіз стосується заголовків справ.</p>
<nav aria-label="Розділи звіту">{4} {8}<a href="#methodology">Методологія тематичної класифікації</a><a href="#downloads">Файли результатів</a></nav>
{11}
{5}{13}{9}<section id="downloads"><h2>Файли результатів</h2>{6}
<h3>Тематичні вибірки</h3>{7}</section>
<footer><h2>Авторство і джерела</h2>{12}
<p>Для передавання звіту збережіть усю папку результатів книги разом із підпапками.
Головний звіт, мережа тем, термінологія та географічні карти працюють офлайн.
Сучасні кордони на картах не відтворюють адміністративний поділ досліджуваного періоду.</p></footer>
</main></body></html>''', _escape(workbook_name), _escape(workbook_name), _escape(script_version), _escape(dictionary_version), ' '.join(navigation), ''.join(sections), general, exports,
        '<a href="#udc">' + tr('Thematic categories and UDC') + '</a>' if udc_section else '', udc_section,
        _language_switch(paths, visual, tr),
        '<p class="muted">' + _escape(tr('Shared charts and supplementary reports are provided in the primary report language or in English where a translation is unavailable.')) + '</p>'
        if len(paths) > 1 or visual.language not in {"uk", "en"} else '',
        '<ul>' + ''.join(f'<li><a href="{_escape(url)}">{_escape(tr(label))}</a></li>'
                         for label, url in REPORT_CREDITS) + '</ul>', _classification_methodology(root, report))
    return page
