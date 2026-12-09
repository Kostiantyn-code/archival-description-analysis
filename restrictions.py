"""Title rules for censorship, surveillance and restrictions in historical inventories."""

import re
from collections import defaultdict
from typing import NamedTuple

from models import ConceptMatch


VERSION = "1.0"
PROFILE = "state_restrictions"
LANGUAGES = ("uk", "ru")
UNBIS = "https://metadata.un.org/skosmos/thesaurus"
HISTORICAL_SOURCE = "https://resource.history.org.ua/item/0009174"
COLLECTION = "Українська ідентичність і мовне питання в Російській імперії: спроба державного регулювання (1847–1914)"
COLLECTION_EN = "Ukrainian Identity and the Language Question in the Russian Empire: An Attempt at State Regulation (1847–1914)"
METHODOLOGY_URL = "https://github.com/Kostiantyn-code/archival-description-analysis/blob/main/docs/methodology.md"
GENERAL_METHOD = (
    "Для заголовка справи програма застосовує правила словника мови аркуша. "
    "Предметні збіги визначають категорії. Випадкові згадки про особу чи установу "
    "можуть бути позначені як контекст. Одна справа може мати кілька категорій."
)
PROVENANCE = (
    "Для цього блоку дескриптори Тезауруса ООН слугують понятійними орієнтирами, а регести документів "
    "історичного збірника фіксують форми державного втручання. На цій основі укладено "
    "українські та російські пошукові правила для заголовків. Для цих правил індекси УДК не призначено."
)
SCOPE = (
    "Збіг вказує на формулювання в заголовку. Мотив дії та зміст справи потребують перевірки за "
    "документами. Для показника покриття блоку серед доступних справ враховано лише аркуші з мовою uk або ru."
)

class VocabularySource(NamedTuple):
    notation: str
    descriptor: str
    documents: str
    terms_uk: str
    terms_ru: str
    gloss_en: str

    @property
    def descriptor_url(self):
        if self.notation == "1004986":
            return f"{UNBIS}/fr/page/{self.notation}?clang=en"
        return f"{UNBIS}/en/page/{self.notation}"

    def examples(self, language):
        return {"uk": self.terms_uk, "ru": self.terms_ru}.get(language, self.gloss_en)


# The English examples are glosses of search terms. See docs/methodology.md.
SOURCES = {
    "restriction_censorship": VocabularySource(
        "1000876", "Censorship", "44, 68–69, 72–73, 112, 179",
        "цензурування, вилучення твору, заборонена драма",
        "цензурирование, изъятие книги, запрещение печати",
        "censorship review, withdrawal of a book, ban on printing",
    ),
    "restriction_language": VocabularySource(
        "1000876", "Censorship", "44, 68–69, 158",
        "заборона щодо української мови, російський правопис",
        "запрещение печати на малорусском наречии, русское правописание",
        "ban on printing in Ukrainian, Russian orthography",
    ),
    "restriction_surveillance": VocabularySource(
        "1004989", "Political repression", "65–67, 77",
        "негласний нагляд, політичне переслідування",
        "негласный надзор, политическое преследование",
        "covert surveillance, political persecution",
    ),
    "restriction_coercion": VocabularySource(
        "1004986", "Political prisoners", "82, 157",
        "арешт політичного в’язня, адміністративна висилка",
        "арест политического заключённого, административная высылка",
        "arrest of a political prisoner, administrative expulsion",
    ),
    "restriction_movement": VocabularySource(
        "1002526", "Freedom of movement", "157",
        "заборона в’їзду, заборона проживання, заборона повернення",
        "запрещение въезда, воспрещение жительства, запрет возвращения",
        "ban on entry, residence or return",
    ),
}


def _near(first, second, distance=4):
    # Keep proximity rules within a clause. Apostrophes and hyphens are word-internal.
    separator = r"""[\s«»"()–—-]+"""
    return fr"(?<!\w)(?:{first})(?:{separator}[\w'-]+){{0,{distance}}}{separator}(?:{second})(?!\w)"


def _either_order(first, second, distance=4):
    return _near(first, second, distance) + "|" + _near(second, first, distance)


BAN = r"заборон\w*|запрет\w*|запрещ\w*|воспрещ\w*|воспрет\w*|недопущ\w*|недопуск\w*|обмежув\w*|ограничительн\w*"
SEIZURE = r"вилуч\w*|конфіск\w*|конфиск\w*|изъят\w*"
MEDIA = (
    r"книг\w*|книж\w*|брошур\w*|газет\w*|часопис\w*|рукопис\w*|твор(?:у|ів|и|ами)|сочинени\w*|"
    r"видан(?:ня|ь|ню|ні|ням|нями)|издани\w*|друк\w*|печат(?:ь|и|ью|ан\w*|ат\w*)|"
    r"вистав\w*|спектакл\w*|п['ь]?[єе]с\w*|піс[нм]\w*|пес[ен]\w*|драм\w*"
)
LANGUAGE = (
    r"українськомовн\w*|малорусскоязычн\w*|"
    r"(?:українськ\w*|украинск\w*|малоросійськ\w*|малороссийск\w*|малорусск\w*)"
    r"\s+(?:[\w'-]+\s+)?(?:мов\w*|язык\w*|правопис\w*|наречи\w*)"
)
POLITICAL = r"політичн\w*|политическ\w*"
SURVEILLANCE = r"нагляд\w*|надзор\w*|спостереженн\w*|наблюдени\w*|переслідуван\w*|преследован\w*|репресі\w*|репресси\w*"
LOYALTY = r"(?:не)?благонадійн\w*|(?:не)?благонадежн\w*"
STATUS = r"в['ь]?язн\w*|ув['ь]?язнен\w*|заключенн\w*|злочинц\w*|злочин\w*|преступник\w*|засланц\w*|ссыльн\w*|затриман\w*|задержан\w*"
DETENTION = r"арешт\w*|арест\w*|затриман\w*|задержан\w*|розшук\w*|розыск\w*|разыск\w*|обшук\w*|обыск\w*|допит\w*|допрос\w*|ув['ь]?язнен\w*|заключени\w*"
EXPULSION = r"висил\w*|высыл\w*|вислан\w*|выслан\w*|вислати|выслать"
EXILE = r"заслан(?:ня|ню|ням)|заслати|ссылк\w*"
PERSON = r"особ(?:и|у|ам|ами|ою|і|а)|лиц(?:а|у|о|ам|ами)|піддан\w*|поддан\w*|заарештован\w*|арештант\w*|арестант\w*|в['ь]?язн\w*|заключенн\w*"
DESTINATION = r"на\s+поселен\w*|до\s+сибір\w*|в\s+сибир\w*|за\s+кордон|за\s+границ\w*"
RETURN = r"повернен\w*|повернути(?:ся|сь)?|возвращени\w*|возврат\w*"
RESIDENCE = r"проживан\w*|жительств\w*"

RULES = (
    ("censorship", "named_procedure",
     r"\b(?:цензур(?:а|и|і|у|ою|е|ой|ы|ам|ами|ах)|цензуруван\w*|цензурирован\w*)\b"
     r"(?!\s+(?:іноземн\w*|иностранн\w*)?\s*(?:комітет\w*|комитет\w*))"),
    ("censorship", "restricted_material", _near(BAN + "|" + SEIZURE, MEDIA)),
    ("censorship", "censorship_review",
     _either_order(r"цензурн\w*", r"перегляд\w*|розгляд\w*|рассмотр\w*|просмотр\w*|правил\w*|дозв[іо]л\w*|разрешен\w*|вимог\w*", 2)),
    ("language", "language_restriction", _either_order(BAN + "|" + SEIZURE, LANGUAGE, 8)),
    ("language", "orthography_requirement",
     _either_order(LANGUAGE, r"російськ\w*\s+правопис\w*|русск\w*\s+правопис\w*|кулішівк\w*|кулишевк\w*", 8)),
    ("surveillance", "political_surveillance", _either_order(POLITICAL, SURVEILLANCE + "|" + LOYALTY, 2)),
    ("surveillance", "covert_surveillance",
     _either_order(r"негласн\w*|та[єе]мн\w*|тайн\w*", r"нагляд\w*|надзор\w*|спостереженн\w*|наблюдени\w*", 1)),
    ("surveillance", "investigation_of_ukrainophiles",
     _either_order(r"українофіл\w*|украинофил\w*", SURVEILLANCE + r"|розслід\w*|расслед\w*|дізнан\w*|дознан\w*", 5)),
    ("coercion", "political_status",
     _either_order(DETENTION + "|" + EXPULSION + "|" + EXILE, _near(POLITICAL, STATUS, 1), 5)),
    ("coercion", "administrative_exile",
     _either_order(r"адміністративн\w*|административн\w*", EXPULSION + "|" + EXILE, 2)
     + "|" + _near(EXPULSION + "|" + EXILE, DESTINATION, 3)),
    ("coercion", "people_expelled", _near(EXPULSION, PERSON, 2)),
    ("coercion", "number_of_exiles",
     _near(r"кількіст\w*|кількост\w*|числ\w*|количеств\w*", _near(r"засланих|сосланных", DESTINATION, 1), 2)),
    ("movement", "prohibited_movement",
     _near(BAN, r"в['ъ]?їзд\w*|въезд\w*|виїзд\w*|выезд\w*|" + RESIDENCE + "|" + RETURN, 3)),
    ("movement", "residence_or_return_of_political_exile",
     _either_order(_near(POLITICAL, r"засланц\w*|ссыльн\w*", 1), RESIDENCE + "|" + RETURN, 6)),
)
PATTERNS = [(f"restriction_{group}", rule, re.compile(pattern, re.I)) for group, rule, pattern in RULES]
SEARCH_TRANSLATION = str.maketrans("’ʼ`ґҐёЁ\u00a0", "'''гГеЕ ")


def title_matches(title, language, enabled):
    if language not in LANGUAGES or not enabled:
        return {}
    searchable = title.translate(SEARCH_TRANSLATION)
    hits = defaultdict(list)
    for category, rule, pattern in PATTERNS:
        if category in enabled and (match := pattern.search(searchable)):
            hits[category].append(ConceptMatch(
                {category: [title[match.start():match.end()]]}, f"{category}:{rule}",
            ))
    return hits
