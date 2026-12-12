# Archival Finding Aid Analysis

[Українська](#українська) · [English](#english)

## Українська

Програма аналізує заголовки справ з архівних описів XLSX. Вона формує тематичні
вибірки, таблиці відповідностей УДК, хронологію та звіти про згадки населених пунктів.

Для українських заголовків ДАМО, ф. 230, оп. 1–4 діє додатковий словник.
[Методика добору термінів, джерела, версії й перевірка за XLSX](docs/damo230_vocabulary_uk.md)

Блок «Державний контроль, цензура й обмеження» аналізує українські та російські
заголовки. Звіт пояснює, з яких джерел дібрано терміни для кожної рубрики.
[Методологія блоку](docs/methodology.md#державний-контроль-цензура-й-обмеження)

Для кожного фонду й усієї книги звіт показує внесок словників і зміну часток
тем за історичними періодами. Початкові роки періодів можна змінити через
`chronology.period_starts` у `config/analysis.yaml`. Морський блок охоплює
судноплавство, портове господарство та суднобудування.
[Як читати таблиці](docs/methodology.md#внесок-словників-і-зміни-за-періодами)

Обидва тематичні графіки показують 11 найчастіших категорій у поточному
зрізі та рядок «Інші класифіковані теми». Для всіх десятиліть діє один
перелік, визначений за всіма включеними справами зрізу. За однакової кількості
справ перевагу має перша категорія в конфігурації. Справу з кількома рідкісними
категоріями враховано в «Інших» один раз. Вона може також належати до провідних
категорій. Справи без теми сюди не входять. Під графіками є посилання на повні
таблиці за описами й десятиліттями (`topic_inventory.csv` та `topic_decades.csv`).
Рядок `other` є підсумком, окремі категорії мають позначку `category`.

Для відтворення розрахунків звіряйте версії, перелік аркушів і контрольні суми
в `run_manifest.json` поруч зі звітом книги.

1. Покладіть книги XLSX у `input/`. Для аналізу потрібен Python 3.12 або новіший.
2. У Windows запустіть `run.bat`. У Linux або macOS скористайтеся [командами нижче](#linux-and-macos).
   Якщо у Windows немає сумісного Python, натисніть `Y`, щоб установити Python 3.13
   через WinGet для поточного користувача й продовжити запуск. За відсутності
   WinGet або в разі помилки відкриється офіційна сторінка Python для ручного встановлення.
3. Відкрийте `outputs/<запуск>/<книга>/report.html`. Поруч збережено CSV, графіки,
   тематичні вибірки й `run_manifest.json` з контрольними сумами.

Один аркуш відповідає одному опису. У [зразку XLSX](#xlsx-layout) можна замінити
`Archive`, `Fonds`, `Inventory` на «Архів», «Фонд», «Опис» і використати
українські заголовки колонок. У D1 введіть `Language`, у E1 — код мови заголовків
`uk`, `en`, `hr`, `it` або `ru`. Якщо відомостей про аркуші немає, залиште D4 порожньою.

Головний звіт відкривається українською та має перемикач п’яти мов.
У `config/analysis.yaml` параметр `visualization.language` задає мову відкриття,
а `visualization.alternate_languages: false` залишає одну версію.
Карти працюють офлайн. За наявності мережі програма перевіряє оновлення в
GitHub Releases і зберігає їх локально. [Як оновлюються карти й реєстр](docs/offline_maps.md)

### Новий реєстр населених пунктів

Окремий офлайн-інструмент збирає та поповнює базу SQLite з GeoNames.
Пошук за історичним чи сучасним написанням повертає можливі місця,
джерела й відомі дати вжитку назви. У знімку від 28 листопада 2026 року
понад мільйон населених пунктів. [Джерела, запуск і доповнення реєстру](docs/city_register.md)

[Методологія та перевірка](docs/methodology.md) · [Підготовка хорватського опису](docs/split208_preparation.md)

## English

Analyse archival file titles in XLSX finding aids. Results include thematic
selections, UDC correspondence tables, chronologies and place-mention reports.
The methodology section in the report documents the sources for the state
control, censorship and restrictions block for Ukrainian and Russian titles.
Results also include maritime activities, dictionary contributions and changes
in topic shares by historical period for individual fonds and the workbook.
Set period boundaries in `config/analysis.yaml` under `chronology.period_starts`.

Both charts show the 11 most frequent categories in the scope and a single
row for other classified topics. Each file counts once in that row if it
matches any remaining category. Files can also appear in the leading rows.
The links below the charts open the full tables by inventory and decade.
Only files with a known decade are included in the decade table.

1. Put the XLSX workbooks in `input/`. The analysis requires Python 3.12 or newer.
2. Run `run.bat` on Windows or use the [commands below](#linux-and-macos).
   On Windows, if no compatible Python is available, press `Y` to install Python
   3.13 for the current user with WinGet and continue. If WinGet is unavailable
   or installation fails, the official Python download page opens for manual setup.
3. Open `outputs/<run>/<workbook>/report.html`. CSV tables, charts, thematic
   selections and the checksum manifest are in the same folder.

Each sheet represents one inventory. Set D1 to `Language` and E1 to the language
of the file titles (`uk`, `en`, `hr`, `it` or `ru`). Leave D4 blank if folio
counts are unavailable. Ukrainian headers are also accepted.

The main report opens in Ukrainian with a five-language switcher.
In `config/analysis.yaml`, use `visualization.language` to change the opening
language and `visualization.alternate_languages: false` to produce one version.
Maps work offline. When online, the program checks GitHub Releases for updates
and caches them locally. [Map and registry updates](docs/offline_maps.md)

### New settlement register

A standalone tool builds and extends an offline GeoNames SQLite register.
Search by modern or historical spelling to find candidates, sources and any
recorded dates of use. [Sources and commands](docs/city_register.md)

[Method and validation](docs/methodology.md) · [Croatian source preparation](docs/split208_preparation.md)

### XLSX layout

| Row | A | B | C | D | E |
|---|---|---|---|---|---|
| 1 | Archive | Example archive | | Language | en |
| 2 | Fonds | 230 | | | |
| 3 | Inventory | 1 | | | |
| 4 | No. | Title | Dates | Folios | Notes |
| 5 | 1 | Opening a school | 1850 | 12 | |

### Linux and macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python fond_analysis.py
```
