# Method and reproducibility

## What is counted

The unit is a nonempty file description in a finding aid, not a document or an
historical event. Group/year headings and withdrawn entries are kept separate.
Counts may overlap: one description can receive several subject categories.
Incidental institutions, occupations and actors are recorded as context.

`dictionaries/en.yaml` defines 53 shared concepts, their scopes, subject/context
roles and eight co-occurrence rules. `uk.yaml`, `hr.yaml` and `it.yaml` supply
aliases for exactly those IDs. One subject concept contributes three points once,
regardless of the number of synonyms found. Context contributes no direct subject
score. A satisfied shared rule contributes three points in its target category.
The default threshold is three. These are heuristic weights, not probabilities.

Russian rules, in `ru.yaml`, retain their distinct weighted phrases, terms,
context rules and ambiguity masks. They have not been aligned to the 53 concepts.
Their existing decisions were preserved when consolidating the files. Do not
attribute differences between languages or sources solely to historical content.

UK/RU use light stemming, not full lemmatization. EN/HR/IT use Unicode NFC/casefold
and exact tokens with explicit word forms; accents are retained. Co-occurrence
operates across a whole title without resolving syntax, negation or attachment.
An arrest of a teacher does not itself establish an education subject. A repair
of a hospital satisfies an institutional-operation rule. Church finances can
receive both religion and economy. Multiple labels are intentional.

## Language and configuration

Each language is a single self-describing YAML file in `dictionaries/`. Adding a
file registers its language automatically. English is the reference; foreign
concept IDs and `reference_version` must match it. An unavailable equivalent is
`[]`, with no fallback to English search words. Versions, duplicate keys, unknown
IDs and word lists are validated on loading. Category labels, enable switches and
thresholds are controlled by `config/categories.yaml`; filenames default to IDs.

Language priority is: worksheet D1/E1, `analysis.sheet_languages`,
`analysis.language`, then heuristic inference. One pack is applied per worksheet;
mixed-language titles can be flagged but are not automatically translated.
Unidentified Latin-script sheets remain `undetermined`. Unsupported languages
are skipped with a notice. Use explicit language declarations for research.

The main HTML report is available in Ukrainian, English, Croatian, Italian and
Russian. Ukrainian opens by default. `visualization.language` selects the
opening language, and `visualization.alternate_languages: false` produces
just that version. The manifest lists the generated HTML views. All versions
link to the same analytical tables and supplementary reports. Each version has
its own localized document-type chart. The remaining charts and supplementary
material use the primary report language with English fallback
for untranslated captions. English category and lexical-marker labels in analytical tables remain
stable when the presentation language changes. Original descriptions are never
translated. As in earlier versions, CSV `*_raw` strings have outer whitespace
trimmed; the input XLSX is authoritative for exact cell contents.

## UDC and scope review

Concept IDs distinguish meanings even when they share a broader UDC number.
UDC anchors do not assert exact lexical equivalence or assign complete UDC numbers
to cases. Documentary forms and neutral actions receive no invented subject code.
The approach distinguishes concepts, labels and mappings as in
[W3C SKOS](https://www.w3.org/TR/skos-reference/); YAML is not an RDF/SKOS export.

Author-composed vocabulary and scope notes are not official UDC schedules or
certified translations. Sources consulted on 2026-10-23: [UDC subject coverage](https://udcc.org/index.php/site/page?view=subject_coverage),
[English](https://udcsummary.info/php/index.php?lang=en),
[Ukrainian](https://udcsummary.info/php/index.php?lang=uk),
[Croatian](https://udcsummary.info/php/index.php?lang=hr) and
[Italian](https://udcsummary.info/php/index.php?lang=it) UDC Summary, and the
[UDC factsheet](https://udcc.org/index.php/site/page?view=factsheet).
No complete schedule was imported. The Summary site states CC BY-NC 4.0 from
2026; the software licence does not replace the terms of external datasets.

Review decisions include removing Croatian `zatvaranje` from detention because
it also means institutional closure; qualifying `preseljenje` as population
resettlement; excluding generic injury/loss from crime; replacing political-exile
wording with `politički progon`; and keeping the historical descriptor
`pljačka radne snage` outside generic labour synonyms pending contextual review.
Italian `deliberazioni comunali` is not treated as the local-government institution.

## Державний контроль, цензура й обмеження

Блок доповнює загальну тематичну класифікацію дванадцятьма рубриками для українських
і російських заголовків. Понятійні орієнтири обрано в Тезаурусі ООН (UNBIS).
Історичні форми втручання звірено з регестами документів видання
«Українська ідентичність і мовне питання в Російській імперії: спроба державного
регулювання (1847–1914)» (відп. ред. Г. Боряк, Інститут історії України НАН України,
2013). [Опис видання та регести](https://resource.history.org.ua/item/0009174).

| Рубрика | Понятійний орієнтир UNBIS | Документи збірника та історичні ознаки |
|---|---|---|
| Цензура й обмеження друку та публічних виступів | [Censorship](https://metadata.un.org/skosmos/thesaurus/en/page/1000876) | № 44, 68–69, 72–73, 112, 179. Заборона друку, вилучення книжок, обмеження сценічних постановок і публічного виконання. |
| Мовні обмеження | [Censorship](https://metadata.un.org/skosmos/thesaurus/en/page/1000876) | № 44, 68–69, 158. Обмеження українськомовних видань і вимоги до правопису. |
| Політичне переслідування | [Political repression](https://metadata.un.org/skosmos/thesaurus/en/page/1004989) | № 65–67, 77. Розслідування щодо українського руху. |
| Негласний нагляд | — | Пряма згадка про негласний нагляд. |
| Гласний нагляд | — | Пряма згадка про гласний нагляд. |
| Перевірка політичної благонадійності | — | № 77. Відомості про політичну благонадійність. |
| Примусові заходи щодо політичних в’язнів | [Political prisoners](https://metadata.un.org/skosmos/thesaurus/fr/page/1004986?clang=en) | № 82, 157. Історичний контекст допиту та висилки. Правило вимагає політичної ознаки. |
| Адміністративна висилка | — | № 157. Розпорядження про висилку. |
| Кримінальне заслання | — | Згадка про засудження до заслання. |
| Інші випадки висилки чи заслання | — | № 157. Резервна рубрика, коли не спрацювало точніше правило. |
| Обмеження публічного життя | — | Заборона громадських розваг. |
| Обмеження пересування та проживання | [Freedom of movement](https://metadata.un.org/skosmos/thesaurus/en/page/1002526) | № 157. Розпорядження про висилку в разі прибуття як приклад взаємозв’язку висилки та обмеження пересування. |

Прочерк означає, що прямої відповідності дескриптору не встановлено.
Для уточнення рубрик використано також лексику описів. Згадка про нагляд,
висилку або довідку про благонадійність сама по собі не доводить політичного мотиву.
Пошукові шаблони словоформ і поєднань слів укладено автором програми.
Відмінкові варіанти, апострофи й окремі варіанти написання допускаються за
правилом. Якщо формулювання саме по собі неоднозначне, правило вимагає
близької згадки про дію та її предмет або про політичний статус. Наприклад,
«негласний нагляд» класифікується як вид нагляду, а мотив встановлюють за
документами. Правила застосовуються до заголовка справи. Тематичні заголовки
розділів опису для цього блоку не успадковуються. Загальна класифікація
та нові рубрики можуть позначити одну справу одночасно.

Дескриптори Тезауруса ООН наведено для окреслення понять. Пошукові форми є
робочими історичними відповідниками, а зіставлення цього блоку з індексами
УДК ще не виконано. У `vocabulary_alignment.csv` подано джерела, номери
документів і приклади пошукових форм. У `thematic_evidence.csv` можна звірити
оригінальний заголовок, фрагмент збігу та ідентифікатор правила. Версію блоку,
посилання на джерела й контрольну суму реалізації зберігає `run_manifest.json`.
Під час підрахунку частки серед доступних для рубрики заголовків знаменник
охоплює аркуші з кодом мови `uk` або `ru`.

У пілоті корпус ДАМО й ЦДІАК використано для перевірки та уточнення правил.
Повторний прогін на тих самих описах показує зміну покриття. Для оцінки
точності й повноти потрібні зафіксовані правила та незалежно розмічена вибірка
збігів і заголовків без збігу з інших описів.

The report summarizes the block in English as well. UNBIS describes the
concepts and the historical collection supplies evidence of period-specific
forms of intervention. The block applies only to Ukrainian and Russian case
titles. The evidence CSV preserves the original title, matching fragment and
rule ID. The alignment CSV provides the sources cited above.

## Морська тематика й додаткові правила

Орієнтирами для трьох рубрик є поняття Тезауруса ООН
[Maritime traffic](https://metadata.un.org/skosmos/thesaurus/en/page/1003941),
[Ports](https://metadata.un.org/skosmos/thesaurus/en/page/1005042) та
[Shipbuilding](https://metadata.un.org/skosmos/thesaurus/en/page/1005871).
У заголовках шукаємо ознаки судноплавства, портових операцій і спорудження
або ремонту суден. Посада командира порту сама по собі не дає збігу.

За лексикою описів укладено додаткові правила для відкриття підприємств і шкіл,
зарахування до навчальних закладів, влаштування до притулків, стягнення коштів,
пожежної охорони, згадок про проституцію й будинки розпусти та втеч з-під варти.
Вони доповнюють наявні рубрики. Обидві групи правил у `historical_topics.py`
застосовуються до українських і російських заголовків справ.

## Внесок словників і зміни за періодами

У `tables/combined/` і в каталогах фондів збережено дві таблиці.

* `dictionary_contributions.csv` рахує справи з предметними збігами за джерелами.
  Кожне джерело отримує за справу щонайбільше один збіг. Контекстні згадки
  виключено. `exclusive` показує справи, у яких лише це джерело дало тему,
  `overlap` — справи з кількома джерелами. Рядок `damo_total` об’єднує два
  локальні словники без повторів. Рядки таблиці не можна додавати.
  `supported_without_source` дорівнює кількості класифікованих справ мінус
  `exclusive`. Відсотки обчислено від усіх включених справ. Це підрахунок
  збережених підстав класифікації. За зміни порогів або взаємодії правил
  ефект вимкнення словника слід перевіряти окремим прогоном.
* `themes_by_period.csv` містить кількість і частку справ кожної рубрики та
  блоку серед **усіх справ відповідного періоду**, включно з некласифікованими.
  Кілька рубрик одного блоку дають один збіг у блоці. Теми перетинаються,
  тому сума часток може перевищити 100 %. `change_pp` показує різницю
  неокруглених часток у відсоткових пунктах відносно попереднього періоду.
  Для порожнього періоду та першого періоду після нього зміну не обчислюємо.

Робочі межі в `chronology.period_starts` — 1825, 1855, 1861, 1876, 1881,
1894, 1905, 1914 і 1917 роки. Замініть їх відповідно до періодизації дослідження.
Кожен рік починає новий період. Крайні інтервали обмежено роками наявних справ.
Справу зараховуємо один раз за початковим роком, а за відсутності дат —
за роком заголовка розділу (`from_section`). Кількість справ без придатної
дати (`excluded_undated_or_invalid`) повторюється в рядках для довідки.
На частки впливають склад описів, мова й повнота датування. Зміна частки
відображає структуру заголовків у вибірці.

## Outputs and verification

Every run creates a separate folder and records source/configuration checksums,
language-pack versions, software versions, selected categories and output paths
in `run_manifest.json`. A failed workbook is logged in `failure.txt` and the batch
summary; other workbooks continue. Tables and examples expose lexical evidence.

The workbook's HTML report links to two UDC verification tables in `tables/`.
`vocabulary_alignment.csv` maps the shared concepts to broader UDC classes,
roles, scope notes and multilingual search forms. `thematic_evidence.csv`
identifies the source row, original title, evidence origin, matched dictionary
forms and concept or rule behind each subject assignment or context mention.
Rows carrying the same rule ID show the concepts involved in that rule. An
inherited assignment identifies its inventory heading as the evidence origin.
`not_assigned` identifies a shared concept without a UDC class, while
`not_mapped` marks evidence from rules without an established UDC alignment.
The manifest records the reference version, consultation date and sources.

The thematic count tables report both the percentage of all case titles
(`percent_of_analyzed_titles`) and the percentage of titles eligible for thematic
classification (`percent_of_eligible_titles`). Eligibility depends on the
worksheet language having a thematic dictionary. Both denominators and the count
skipped for language are included. An empty eligible percentage indicates a
zero eligible denominator.

Subject XLSX selections copy original A–E values, metadata, selected rows, styles,
widths, row heights and worksheet order. `exports.source_columns` can include
additional columns. Empty worksheets remain. `unclassified.xlsx` contains all
case entries without a subject assignment, including context-only entries;
`service_records.xlsx` contains non-case rows. Original source-row identities
remain in CSV indexes. Selection counts overlap and must not be summed as unique
cases. These are search aids, not newly certified archival inventories.

```bash
python -m unittest discover -s tests -q
python tools/validate_language_packs.py --output outputs/validation
```

The second command generates a complete multilingual crosswalk and an input-hash
manifest, rather than storing duplicate generated tables in the repository. The
42 synthetic contrast sets contain 168 language cases. They test development
behaviour, not independent accuracy. No native-speaker certification or held-out
precision/recall estimate has been completed. Human review must include both
classified and unclassified titles, with the vocabulary frozen before evaluation.

Document forms, social/legal vocabulary and place mentions are exploratory
lookups, separate from the shared thematic-concept claim. Some foreign aliases
are deliberately empty. The small city list is not a full Croatian/Italian
gazetteer. Damage descriptors in the Croatian source are shorter and structurally
different from many Ukrainian file titles; coverage alone is not comparable.

## Map attribution

The offline basemap contains simplified modern boundaries. Ukrainian units derive
from [darmat1/ukraine-geo-data](https://github.com/darmat1/ukraine-geo-data/blob/main/geodata/Ukraine.geojson),
based on © OpenStreetMap contributors under [ODbL](https://www.openstreetmap.org/copyright).
Other European, Russian, Turkish and Georgian outlines derive from
[Natural Earth](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_110m_admin_0_countries.geojson),
which is [public domain](https://www.naturalearthdata.com/about/terms-of-use/).
Geometry was simplified and attributes reduced. Attribution also appears on the
maps. These boundaries are not historical administrative divisions; approximate
city coordinates do not establish where an event occurred.
