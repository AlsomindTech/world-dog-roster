"""One wording for ages, whatever language the shelter writes in: 2歲3個月, 5個月, 約3歲, or 幼犬 / 成犬 ... when it gives only a word.

The page writes this wording out in each of its languages, and other programs can count with it. A birthday becomes the age on
the day of the run. A text that is not understood stays as the shelter wrote it (the page then shows a machine translation).
"""
import datetime as dt
import re

from scraper.species import zh
from scraper.words import AGE_WORDS

YEARS = (r"years?(?:\(s\))?|yrs?|y/?o|jahre?n?|ans?|jaar|lat[a]?|roku?|años?|anos?|anni|anno|år|éves|év|aastat?|let|roky|歲|歳|才|살|세")
MONTHS = (r"months?(?:\(s\))?|mos?|monate?n?|mois|maand(?:en)?|miesi[ąa]c[ae]?|miesięcy|mies|meses|mes|mesi|mese|månader|månad|måneder|måned|mdr|hónapos|hónap|"
          r"個月|个月|か月|ヶ月|カ月|ヵ月|ケ月|개월")
WEEKS = r"weeks?|wks?|wochen?|semaines?|weken|week|tygodni\w*|tydzień|semanas?|settiman[ae]|veckor|vecka|uger|uge|hetes|hét|週|周|週間|주"
NUM = r"(\d{1,2}(?:[.,]\d)?)\s*"
SPAN = re.compile(rf"^(?:{NUM}(?:{YEARS})\.?)?[\s,&/]*(?:(?:and|und|et|en|y|e|i|og|och)\s+)?(?:{NUM}(?:{MONTHS})\.?)?[\s,&/]*(?:{NUM}(?:{WEEKS})\.?)?$", re.I)
RANGE = re.compile(rf"^(\d{{1,2}})\s*(?:({YEARS})|({MONTHS}))?\s*(?:-|–|~|〜|～|to|bis|à|a|do|tot)\s*(\d{{1,2}})\s*(?:({YEARS})|({MONTHS}))$", re.I)
UNDER = re.compile(r"^(?:under|less than|unter|moins d.|minder dan|poniżej|menos de|meno di)\s*(?:1|one|a|einem|un)\s*(?:year|jahr|an|jaar|rok\w*|año|anno)$|^1\s*(?:歲|歳|才)\s*未[満滿]$", re.I)
ABOUT = re.compile(r"^(?:about|approx\w*\.?|around|circa|ca\.?|c\.|etwa|ungefähr|environ|env\.?|ongeveer|około|ok\.|aprox\w*\.?|unos|推定|約|约|およそ|약)\s*|"
                   r"\s*(?:くらい|ぐらい|程度|位|前後|左右|頃|ごろ|以上|以下|以内|以降|過ぎ|old|alt|（推估）|（推定）|\(推定\)|\(推估\)|추정)$", re.I)
MONTH_NAMES = {m: i for i, row in enumerate((
    "january januar janvier januari styczeń stycznia enero gennaio", "february februar février fevrier februari luty lutego febrero febbraio", "march märz mars maart marzec marca marzo",
    "april avril kwiecień kwietnia abril aprile", "may mai mei maj maja mayo maggio", "june juni juin czerwiec czerwca junio giugno", "july juli juillet lipiec lipca julio luglio",
    "august août aout augustus sierpień sierpnia agosto", "september septembre wrzesień września septiembre settembre", "october oktober octobre październik października octubre ottobre",
    "november novembre listopad listopada noviembre", "december dezember décembre decembre grudzień grudnia diciembre dicembre"), 1) for m in row.split()}
MONTH_NAMES.update({m[:3]: i for m, i in list(MONTH_NAMES.items()) if m.isascii() and m[:3] not in ("mar", "mai", "maj", "jui")})
MONTH_NAMES.update({"mar": 3})


def write(years, months, about=False):
    years, months = years + months // 12, months % 12
    if not years and not months:
        months, about = 1, True  # a few weeks old
    return ("約" if about else "") + (f"{years}歲" if years else "") + (f"{months}個月" if months else "")


def today():
    """The date in Taipei: the date of the run."""
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date().isoformat()


ERAS = {"令和": 2018, "平成": 1988, "昭和": 1925}


def western(text):
    """Years of the Japanese calendar as they are counted elsewhere: 令和8年 -> 2026年, 平成元年 -> 1989年, H30.7/12 -> 2018.7/12."""
    t = re.sub(r"(令和|平成|昭和)\s*(\d{1,2}|元)\s*年", lambda m: f"{ERAS[m.group(1)] + (1 if m.group(2) == '元' else int(m.group(2)))}年", str(text or ""))
    return re.sub(r"(?<![A-Za-z])([RHS])\s*(\d{1,2})(?=\s*[./年]\s*\d)", lambda m: str({"R": 2018, "H": 1988, "S": 1925}[m.group(1)] + int(m.group(2))), t)


def day(text):
    """The first full date in a Japanese text as 2026-12-19; "" when there is none."""
    m = re.search(r"(20\d\d)\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日", western(text))
    return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else ""


def since_then(text, then, today):
    """What an age has become: it was right on the day "then" ("推定1.5歳（令和8年12月16日現在）"), or in that year ("2～4歳（2026年）")."""
    now = plain(text, today)
    m = re.fullmatch(r"(約?)(?:(\d+)歲)?(?:(\d+)個月)?", now)
    d = re.fullmatch(r"((?:19|20)\d\d)(?:-(\d\d)(?:-(\d\d))?)?", then or "")
    if not m or not (m.group(2) or m.group(3)) or not d:
        return now
    t = dt.date.fromisoformat(today)
    passed = (t.year - int(d.group(1))) * 12
    if d.group(2):
        passed += t.month - int(d.group(2)) - (1 if d.group(3) and t.day < int(d.group(3)) else 0)
    return write(0, int(m.group(2) or 0) * 12 + int(m.group(3) or 0) + passed, bool(m.group(1))) if passed > 0 else now


def birth(text):
    """(year, month, day) of a birthday; month and day are 0 when they are not given. None when the text is no birthday."""
    t = re.sub(r"^(?:born|geb\w*\.?|né[e]?|nacid[oa]|nat[oa]|ur\.?|urodzon\w*|出生)\s*(?:on|in|am|im|le|en|el|il|dnia|w)?\s*[:：]?\s*", "", text.strip(), flags=re.I)
    named = t != text.strip()
    m = re.fullmatch(r"((?:19|20)\d\d)\s*年(?:\s*(\d{1,2})\s*月)?(?:\s*(\d{1,2})\s*日)?\s*(?:頃|ごろ)?\s*(?:生まれ|生|出生)?\s*(?:（推[估定]）|\(推[估定]\))?", t)
    if m or (m := re.fullmatch(r"((?:19|20)\d\d)\s*년\s*(?:(\d{1,2})\s*월)?\s*(?:(\d{1,2})\s*일)?\s*생?\s*(?:추정)?", t)):
        return tuple(int(x or 0) for x in m.groups())
    if not named:
        return None
    if m := re.fullmatch(r"((?:19|20)\d\d)(?:[-./](\d{1,2}))?(?:[-./](\d{1,2}))?", t):
        return tuple(int(x or 0) for x in m.groups())
    if m := re.fullmatch(r"(?:(\d{1,2})[-./])?(\d{1,2})[-./]((?:19|20)\d\d)", t):  # day first, as all the shelters read here write it
        d, mo, y = int(m.group(1) or 0), int(m.group(2)), int(m.group(3))
        return (y, d, mo) if mo > 12 >= d > 0 else (y, mo, d)
    if m := re.fullmatch(r"(?:(\d{1,2})(?:er|st|nd|rd|th|\.)?\s+)?([^\W\d]+)\.?\s+(?:(\d{1,2})(?:st|nd|rd|th)?,?\s+)?((?:19|20)\d\d)", t):
        mo = MONTH_NAMES.get(m.group(2).lower()) or MONTH_NAMES.get(m.group(2).lower()[:3])
        return (int(m.group(4)), mo, int(m.group(1) or m.group(3) or 0)) if mo else (int(m.group(4)), 0, 0)
    return None


def since_birth(born, today):
    """The age today of an animal born then."""
    y, mo, d = born
    y += 2000 if y < 100 else 0  # a year typed as 0013
    now = dt.date.fromisoformat(today)
    if not 1 <= mo <= 12:
        years = now.year - y
        return "" if years < 0 or years > 60 else zh("幼犬") if years == 0 else f"約{years}歲"
    months = (now.year - y) * 12 + now.month - mo - (1 if d and now.day < d else 0)
    return "" if months < 0 or months > 60 * 12 else write(0, months)


def plain(text, today):
    """The age in the one wording; the text itself when it is not understood; "" when it says nothing."""
    t = " ".join(western(text).replace("，", ",").split())
    t = re.sub(r"生後\s*(?=[\d約])|(?<=[歳才月週])齢$", "", t)  # "生後3ヶ月", "2ヶ月齢"
    if not t or re.fullmatch(r"\W*|(?:約|约)?\s*[?？]\s*(?:歲|岁|歳)?|n/?a|none", t, re.I):
        return ""
    word = AGE_WORDS.get(t.lower())
    if word is None and re.match(r"[^\W\d]+\s*[,(]", t):  # "Young, under 1 year"
        word = AGE_WORDS.get(re.match(r"[^\W\d]+", t).group(0).lower())
    if word is not None:
        return zh(word)
    born = birth(re.sub(r"^(?:推定|約|约)\s*", "", t))
    if m := re.fullmatch(rf"(?:ca?\.?|circa|ok\.?|około|env\.?)?\s*((?:19|20)\d\d)\s*(?:{YEARS})", t, re.I):  # "2013 años": the year of birth in the place of the age
        born = (int(m.group(1)), 0, 0)
    if born:
        return since_birth(born, today) or t
    if UNDER.match(t):
        return zh("幼犬")
    about = False
    while True:
        cut = ABOUT.sub("", t).strip()
        if cut == t or not cut:
            break
        t, about = cut, True
    m = RANGE.match(t)
    if m:  # "2-3 years", "4〜5ヶ月", "6か月～1歳": the middle
        high = int(m.group(4)) * (12 if m.group(5) else 1)
        low = int(m.group(1)) * (12 if m.group(2) or (m.group(5) and not m.group(3)) else 1)
        if low < high:
            return write(0, (low + high) // 2, True)
    m = SPAN.match(t)
    if not m or not any(m.groups()):
        return str(text)
    y, mo, w = (float((x or "0").replace(",", ".")) for x in m.groups())
    if y > 60:
        return str(text)
    if not y and not mo and not w:  # "0 years"
        return zh("幼犬")
    return write(int(y), int(round((y - int(y)) * 12)) + int(mo) + int(w / 4.345), about)


OLDEST = {"dog": 25, "cat": 30, "rabbit": 16, "guinea_pig": 10, "hamster": 5, "songbird": 25, "parrot": 90, "turtle": 130, "horse": 45}
YOUNG = re.compile(r"仔犬|子犬|仔猫|子猫|강아지|\b(?:pupp(?:y|ies)|kittens?|welpen?|chiots?|chatons?|cachorr[oa]s?|cuccioli?|gattin[oi])\b|\bszczeni", re.I)


def believable(age, kind, words=""):
    """The age, or "" when it cannot be right: more years than this kind of animal lives, or a very old dog or cat on a card
    that speaks of a puppy or kitten (a birthday typed with the wrong year)."""
    m = re.match(r"約?(\d+)歲", age or "")
    years = int(m.group(1)) if m else 0
    if years > OLDEST.get(kind, 150) or (years >= 18 and kind in ("dog", "cat") and YOUNG.search(words or "")):
        return ""
    return age
