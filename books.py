"""Book numbers, display names, and aliases for the verse lookup app."""

from __future__ import annotations

# Protestant order, matching bible.book 1–66 in both SQLite files.
BOOKS = [
    (1, "창세기", "Genesis"),
    (2, "출애굽기", "Exodus"),
    (3, "레위기", "Leviticus"),
    (4, "민수기", "Numbers"),
    (5, "신명기", "Deuteronomy"),
    (6, "여호수아", "Joshua"),
    (7, "사사기", "Judges"),
    (8, "룻기", "Ruth"),
    (9, "사무엘상", "1 Samuel"),
    (10, "사무엘하", "2 Samuel"),
    (11, "열왕기상", "1 Kings"),
    (12, "열왕기하", "2 Kings"),
    (13, "역대상", "1 Chronicles"),
    (14, "역대하", "2 Chronicles"),
    (15, "에스라", "Ezra"),
    (16, "느헤미야", "Nehemiah"),
    (17, "에스더", "Esther"),
    (18, "욥기", "Job"),
    (19, "시편", "Psalms"),
    (20, "잠언", "Proverbs"),
    (21, "전도서", "Ecclesiastes"),
    (22, "아가", "Song of Solomon"),
    (23, "이사야", "Isaiah"),
    (24, "예레미야", "Jeremiah"),
    (25, "예레미야애가", "Lamentations"),
    (26, "에스겔", "Ezekiel"),
    (27, "다니엘", "Daniel"),
    (28, "호세아", "Hosea"),
    (29, "요엘", "Joel"),
    (30, "아모스", "Amos"),
    (31, "오바댜", "Obadiah"),
    (32, "요나", "Jonah"),
    (33, "미가", "Micah"),
    (34, "나훔", "Nahum"),
    (35, "하박국", "Habakkuk"),
    (36, "스바냐", "Zephaniah"),
    (37, "학개", "Haggai"),
    (38, "스가랴", "Zechariah"),
    (39, "말라기", "Malachi"),
    (40, "마태복음", "Matthew"),
    (41, "마가복음", "Mark"),
    (42, "누가복음", "Luke"),
    (43, "요한복음", "John"),
    (44, "사도행전", "Acts"),
    (45, "로마서", "Romans"),
    (46, "고린도전서", "1 Corinthians"),
    (47, "고린도후서", "2 Corinthians"),
    (48, "갈라디아서", "Galatians"),
    (49, "에베소서", "Ephesians"),
    (50, "빌립보서", "Philippians"),
    (51, "골로새서", "Colossians"),
    (52, "데살로니가전서", "1 Thessalonians"),
    (53, "데살로니가후서", "2 Thessalonians"),
    (54, "디모데전서", "1 Timothy"),
    (55, "디모데후서", "2 Timothy"),
    (56, "디도서", "Titus"),
    (57, "빌레몬서", "Philemon"),
    (58, "히브리서", "Hebrews"),
    (59, "야고보서", "James"),
    (60, "베드로전서", "1 Peter"),
    (61, "베드로후서", "2 Peter"),
    (62, "요한1서", "1 John"),
    (63, "요한2서", "2 John"),
    (64, "요한3서", "3 John"),
    (65, "유다서", "Jude"),
    (66, "요한계시록", "Revelation"),
]

ONE_CHAPTER_BOOKS = {31, 57, 63, 64, 65}

KOREAN_SHORT = {
    1: "창",
    2: "출",
    3: "레",
    4: "민",
    5: "신",
    6: "수",
    7: "삿",
    8: "룻",
    9: "삼상",
    10: "삼하",
    11: "왕상",
    12: "왕하",
    13: "대상",
    14: "대하",
    15: "스",
    16: "느",
    17: "에",
    18: "욥",
    19: "시",
    20: "잠",
    21: "전",
    22: "아",
    23: "사",
    24: "렘",
    25: "애",
    26: "겔",
    27: "단",
    28: "호",
    29: "욜",
    30: "암",
    31: "옵",
    32: "욘",
    33: "미",
    34: "나",
    35: "합",
    36: "습",
    37: "학",
    38: "슥",
    39: "말",
    40: "마",
    41: "막",
    42: "눅",
    43: "요",
    44: "행",
    45: "롬",
    46: "고전",
    47: "고후",
    48: "갈",
    49: "엡",
    50: "빌",
    51: "골",
    52: "살전",
    53: "살후",
    54: "딤전",
    55: "딤후",
    56: "딛",
    57: "몬",
    58: "히",
    59: "약",
    60: "벧전",
    61: "벧후",
    62: "요일",
    63: "요이",
    64: "요삼",
    65: "유",
    66: "계",
}

KOREAN_EXTRA = {
    1: ["창세"],
    40: ["마태"],
    41: ["마가"],
    42: ["누가"],
    43: ["요한"],
    66: ["계시록"],
}

# English aliases besides the display name. Periods and case are ignored at match time.
ENGLISH_ALIASES = {
    1: ["Gen", "Ge"],
    2: ["Ex", "Exod", "Exo"],
    3: ["Lev", "Le"],
    4: ["Num", "Nu"],
    5: ["Deut", "Dt"],
    6: ["Josh", "Jos"],
    7: ["Judg", "Jdg"],
    8: ["Ru", "Rth"],
    9: ["1 Sam", "1Sam", "1 Sa", "I Samuel", "I Sam"],
    10: ["2 Sam", "2Sam", "2 Sa", "II Samuel", "II Sam"],
    11: ["1 Kgs", "1Kgs", "1 Ki", "I Kings"],
    12: ["2 Kgs", "2Kgs", "2 Ki", "II Kings"],
    13: ["1 Chr", "1Chr", "1 Chron", "I Chronicles"],
    14: ["2 Chr", "2Chr", "2 Chron", "II Chronicles"],
    15: ["Ezr"],
    16: ["Neh", "Ne"],
    17: ["Esth", "Est"],
    19: ["Ps", "Psalm", "Psa"],
    20: ["Prov", "Pr", "Pro"],
    21: ["Eccl", "Ecc", "Qoh"],
    22: ["Song of Songs", "Song", "SOS", "Cant"],
    23: ["Isa", "Is"],
    24: ["Jer", "Je"],
    25: ["Lam", "La"],
    26: ["Ezek", "Eze", "Ezk"],
    27: ["Dan", "Da", "Dn"],
    28: ["Hos", "Ho"],
    30: ["Am"],
    31: ["Obad", "Ob"],
    32: ["Jon", "Jnh"],
    33: ["Mic", "Mc"],
    34: ["Nah", "Na"],
    35: ["Hab", "Hb"],
    36: ["Zeph", "Zep", "Zp"],
    37: ["Hag", "Hg"],
    38: ["Zech", "Zec", "Zc"],
    39: ["Mal", "Ml"],
    40: ["Matt", "Mt", "Mat"],
    41: ["Mk", "Mr", "Mar"],
    42: ["Lk", "Lu", "Luk"],
    43: ["Jn", "Jhn", "Joh"],
    44: ["Acts of the Apostles", "Ac", "Act"],
    45: ["Rom", "Ro", "Rm"],
    46: ["1 Cor", "1Cor", "1 Co", "I Corinthians", "I Cor"],
    47: ["2 Cor", "2Cor", "2 Co", "II Corinthians", "II Cor"],
    48: ["Gal", "Ga"],
    49: ["Eph"],
    50: ["Phil", "Php", "Phi"],
    51: ["Col"],
    52: ["1 Thess", "1Thess", "1 Th", "I Thessalonians", "I Thess"],
    53: ["2 Thess", "2Thess", "2 Th", "II Thessalonians", "II Thess"],
    54: ["1 Tim", "1Tim", "1 Ti", "I Timothy", "I Tim"],
    55: ["2 Tim", "2Tim", "2 Ti", "II Timothy", "II Tim"],
    56: ["Tit", "Ti"],
    57: ["Phlm", "Phm", "Philem"],
    58: ["Heb"],
    59: ["Jas", "Jm", "Jam"],
    60: ["1 Pet", "1Pet", "1 Pe", "I Peter", "I Pet"],
    61: ["2 Pet", "2Pet", "2 Pe", "II Peter", "II Pet"],
    62: ["1 Jn", "1Jn", "1 Jo", "I John", "I Jn"],
    63: ["2 Jn", "2Jn", "2 Jo", "II John", "II Jn"],
    64: ["3 Jn", "3Jn", "3 Jo", "III John", "III Jn"],
    65: ["Jud"],
    66: ["Rev", "Re", "Rv"],
}

BY_NUMBER = {n: {"ko": ko, "en": en} for n, ko, en in BOOKS}


def normalize_alias(text: str) -> str:
    """Lowercase, drop periods, collapse spaces. Hangul is unchanged by lowercasing."""
    cleaned = text.replace(".", " ").lower()
    return " ".join(cleaned.split())


def _alias_keys(alias: str) -> set[str]:
    spaced = normalize_alias(alias)
    compact = spaced.replace(" ", "")
    return {spaced, compact}


def build_alias_index() -> list[tuple[str, int, str]]:
    """Return (alias, book number, language) longest alias first."""
    entries: dict[str, tuple[int, str]] = {}

    def add(alias: str, number: int, language: str) -> None:
        for key in _alias_keys(alias):
            if not key:
                continue
            previous = entries.get(key)
            if previous and previous != (number, language):
                raise RuntimeError(f"alias collision for {key!r}: {previous} vs {(number, language)}")
            entries[key] = (number, language)

    for number, ko, en in BOOKS:
        add(ko, number, "ko")
        add(KOREAN_SHORT[number], number, "ko")
        for extra in KOREAN_EXTRA.get(number, []):
            add(extra, number, "ko")
        add(en, number, "en")
        for alias in ENGLISH_ALIASES.get(number, []):
            add(alias, number, "en")
        # Numbered English display names without a space: "1John", "1Corinthians".
        if en[0].isdigit():
            add(en.replace(" ", ""), number, "en")

    indexed = [(alias, number, language) for alias, (number, language) in entries.items()]
    indexed.sort(key=lambda item: len(item[0]), reverse=True)
    return indexed


ALIAS_INDEX = build_alias_index()
