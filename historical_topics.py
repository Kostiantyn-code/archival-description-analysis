"""Additional subject rules for Ukrainian and Russian archival titles."""
import re
from collections import defaultdict
from typing import NamedTuple

from models import ConceptMatch
from restrictions import SEARCH_TRANSLATION, _near, _either_order

VERSION = "1.0"
MARITIME = "maritime"
MARITIME_SOURCES = {
    "maritime_shipping": ("Maritime traffic", "1003941"),
    "maritime_ports": ("Ports", "1005042"),
    "maritime_shipbuilding": ("Shipbuilding", "1005871"),
}


class Topic(NamedTuple):
    category: str
    uk: str
    ru: str
    pattern: str

    @property
    def source(self):
        if self.category in MARITIME_SOURCES:
            return "https://metadata.un.org/skosmos/thesaurus/en/page/" + MARITIME_SOURCES[self.category][1]
        return "https://github.com/Kostiantyn-code/archival-description-analysis/blob/main/docs/methodology.md"


VESSEL = (
    r"суден|судн(?:о|а|у|ом|і|ами|ах)|судов|корабл(?:ь|я|ю|і|и|ей|ів|ем|ями|ях)|"
    r"(?:пароплав|пароход)(?:а|у|ом|ов|ів|и|ы|ами|ах)?|шхун\w*|барж\w*"
)
PORT = r"порт(?:у|а|ів|ов|и|ы|е|ом|ах|ами)?|гаван\w*|пристан(?:ь|і|ей|и|ями|ях)|причал\w*"
OPEN = r"відкритт\w*|заснуван\w*|створенн\w*|открыти\w*|учреждени[еяю]|основани\w*"
BUILD = r"будівництв\w*|споруджен\w*|побудов\w*|строительств\w*|постройк\w*|ремонт\w*"
ADMIT = r"зарахуван\w*|влаштуван\w*|зачислен\w*|прийом\w*|прием\w*"
SCHOOL = r"гімназі\w*|гимнази\w*|училищ\w*|школ\w*|ліце[йюїя]|лице[йюея]|навчальн\w*\s+заклад\w*|учебн\w*\s+заведени\w*"
BROTHEL = r"будин(?:ок|к\w*)\s+розпусти|дом(?:а|ов|ами|ах)?\s+терпимости"
TOPICS = {
    "shipping": Topic("maritime_shipping", "судноплавство, прибуття суден", "судоходство, прибытие судов",
        r"\b(?:судноплавств\w*|судоходств\w*|каботаж(?:у|а|ем)?|каботажн\w*\s+(?:суден|судн\w*|судов|плаван\w*))\b"
        + "|" + _near(r"торговельн\w*|комерційн\w*|пакетботн\w*|суднобудуван\w*|відкритт\w*|развити\w*|торгов\w*", r"пароплавств\w*|пароходств\w*|мореплавств\w*|мореплавани\w*", 2)
        + "|" + _near(r"прибутт\w*|прибыт\w*|відправлен\w*|отправлен\w*|плаван\w*|фрахтуван\w*|фрахтован\w*|рух\w*|движени\w*|кількіст\w*|кількост\w*", VESSEL, 5)
        + "|" + _near(VESSEL, r"прибул\w*|прибыл\w*|заход\w*|відплил\w*|отплыл\w*", 2)
        + "|" + _near(r"заход\w*|вход\w*|заходят\w*|зайшл\w*", r"(?:у|в|до)\s+(?:\w+\s+)?порт(?:у|а)?", 1)),
    "ports": Topic("maritime_ports", "відкриття порту, портові збори", "открытие порта, портовые сборы",
        _near(OPEN + "|" + BUILD + r"|розширенн\w*|расширени\w*|(?:об|у)лаштуван\w*|обустройств\w*", PORT, 2)
        + "|" + _near(r"каботажн\w*", r"гаван\w*", 0)
        + "|" + _near(r"портов\w*", r"збор\w*|сбор\w*|господарств\w*|хозяйств\w*|споруд\w*|сооружени\w*", 1)
        + "|" + _near(r"перевалк\w*|навантаженн\w*|розвантаженн\w*|погрузк\w*|выгрузк\w*", PORT, 5)),
    "shipbuilding": Topic("maritime_shipbuilding", "суднобудування, заснування верфі", "судостроение, постройка корабля",
        r"\b(?:суднобудуван\w*|кораблебудуван\w*|судостроени\w*|кораблестроени\w*)\b"
        + "|" + _near(BUILD + r"|закладк\w*|спуск\w*", VESSEL, 3)
        + "|" + _near(OPEN + "|" + BUILD + r"|робот\w*|работ\w*", r"верф\w*|елінг\w*|эллинг\w*", 3)),
    "factory": Topic("economy", "заснування фабрики", "открытие фабрики",
        _near(rf"(?:{OPEN})(?:\s+(?:в|у)\s+(?:м|с|г|гор)\.)?", r"фабрик\w*|завод\w*|майстерн\w*|мастерск\w*", 5)),
    "collection": Topic("economy", "стягнення коштів", "взыскание средств",
        _near(r"стягнен\w*|взыскани\w*", r"неустойк\w*|кошт\w*|грошей|капітал\w*|вартост\w*|вартість|денег|средств|стоимост\w*|рублів|рублей", 9)),
    "admission": Topic("education", "зарахування до гімназії", "зачисление в гимназию",
        _near(OPEN, SCHOOL, 4) + "|" + _near(ADMIT, _near(r"до|в|у", SCHOOL, 3), 4)),
    "welfare": Topic("population_and_society", "влаштування до притулку", "прием в приют",
        _near(ADMIT, r"притул\w*|приют\w*|сирітськ\w*\s+(?:виховн\w*\s+)?(?:будин\w*|інститут\w*)|сиротск\w*\s+дом\w*", 5)),
    "fire": Topic("urban_infrastructure", "пожежна команда, гасіння пожежі", "пожарная команда, тушение пожара",
        _near(r"гасінн\w*|тушени\w*|запобіганн\w*|предупреждени\w*|комплектуван\w*|утриман\w*|забезпеченн\w*|содержани\w*|снабжени\w*",
              r"пожеж(?:і|ам|у|ами)?|пожар(?:а|ов|ам|ы)?|(?:пожежн|пожарн)\w*\s+команд\w*", 4)
        + "|" + _near(r"пожежн\w*|пожарн\w*", r"охорон\w*|охран\w*|безпек\w*|безопасност\w*", 0)),
    "vice_regulation": Topic("population_and_society", "боротьба з проституцією, будинки розпусти", "надзор за проституцией, дома терпимости",
        r"\b(?:проституці\w*|проституци\w*)\b"
        + "|" + _near(r"про|о|закритт\w*|закрыти\w*|відкритт\w*|нагляд\w*|надзор\w*|переведен\w*|утримувач\w*|власниц\w*|відвідуван\w*", BROTHEL, 2)),
    "escape": Topic("law_and_police", "втеча з острогу", "побег из тюрьмы",
        _either_order(r"втеч\w*|утеч\w*|побег\w*", r"острог\w*|арештант\w*|арестант\w*|в['ь]?язниц\w*|тюрьм\w*|тюрм\w*|з-під\s+варти|из-под\s+стражи", 4)),
}
PATTERNS = [(key, topic.category, re.compile(topic.pattern, re.I)) for key, topic in TOPICS.items()]


def title_matches(title, language, enabled):
    if language not in {"uk", "ru"}:
        return {}
    searchable = title.translate(SEARCH_TRANSLATION)
    hits = defaultdict(list)
    for key, category, pattern in PATTERNS:
        if category in enabled and (match := pattern.search(searchable)):
            cid = "history_" + key
            hits[category].append(ConceptMatch({cid: [title[match.start():match.end()]]}, cid))
    return hits
