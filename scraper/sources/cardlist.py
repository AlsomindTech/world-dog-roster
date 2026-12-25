"""Shared reader for shelters whose list page shows one card per animal: a link to the animal's own page and a
photo. A source file only says where the list is, how its dog links look, and who the shelter is.

Sex, age, breed and the day the dog came in are read from the card's own words in the shelter's language
(German, French, Polish, Spanish, Italian, Dutch, Swedish, Danish, Hungarian, Japanese, Korean, English). Cards that say cat (and not dog),
and cards the shelter marks as reserved or adopted, are left out.
This file is not a source itself (it has no URL); run.py only reads the names listed in SOURCES.
"""
import hashlib
import re
from urllib.parse import parse_qsl, urljoin, urlparse, unquote

from scraper import forms, kinds
from scraper.common import cards, clean
from scraper.species import CAT as CATS, OTHER
from scraper.words import DEAD, DEAD_LABEL, GONE  # the words for: adopted, reserved, promised, on trial, paused, dead

MALE = re.compile(r"\b(rüde|ruede|männlich|mâle|male|macho|maschio|samiec|reu|hane|han|kan|hím)\b|オス|♂|수컷|"
                  r"\bpies\s*\(on\)",
                  re.I)
FEMALE = re.compile(r"\b(hündin|huendin|weiblich|femelle|female|hembra|femmina|suczka|suka|samica|teef|tik|hona|tispe|"
                    r"nőstény|szuka)\b|"
                    r"メス|♀|암컷", re.I)
CAT = re.compile(r"\b(katze|kater|chat|chatte|chaton|gato|gata|gatto|gatta|kot|kotka|kocur|kat|cat|kitten|macska|cica)\b|"
                 r"猫|고양이", re.I)
DOG = re.compile(r"\b(hund|hündin|rüde|chien|chienne|perro|perra|cane|cagna|pies|suczka|hond|dog|puppy|welpe|chiot|"
                 r"cachorro|cucciolo|szczeni|kutya|kölyök)\w*|犬|개|강아지", re.I)
AGE = re.compile(r"(?<!\d)(?<!\d[.,])(\d{1,2}(?:[.,]\d)?)\s*(jahre?n?|ans?|años?|anni|anno|lat[a]?|rok|roku|years?|yrs?|jaar|år|éves|év)\b"
                 r"|(?<!\d)(\d{1,2})\s*(?:歳|才|歲|살|세)(?!\s*未)"  # "5才11ヶ月": no space after the unit
                 r"|(\d{1,2})\s*(monate?n?|mois|meses|mesi|miesi\w*|months?|maanden|månader|hónapos|hónap|か月|ヶ月|개월)",
                 re.I)
AND_MONTHS = re.compile(r"\s*(?:,|&|and|und|en|et|y|e|i|og|och)?\s*\d{1,2}\s*(?:months?|mos?|maand(?:en)?|mois|monate?n?|miesi\w+|mies|meses|mes|mesi|mese|"
                        r"måneder|måned|månader|månad|mdr)\b|\s*\d{1,2}\s*[かヶカヵケ]月|\s*\d{1,2}\s*개월", re.I)  # "3 jaar en 4 maand", "3 years, 4 months"
BORN = re.compile(r"(?:geb(?:oren|urtstag|urtsdatum)?\.?|\balter|né(?:e|\(e\))?(?:\s+(?:en|le))?|nacid[oa](?:\s+(?:en|el))?|nato|nata|ur\.|urodzon\w*|born)"
                  r"[\s:]*(?:am|le|el|il|w|in|ca\.?)?[\s:]*((?:\d{1,2}[./-])?(?:\d{1,2}[./-])?(?:19|20)\d\d)", re.I)
SINCE = re.compile(r"(?:im tierheim seit|bei uns seit|seit|au refuge depuis|depuis|w schronisku od|przyjęt\w* dnia|desde|"
                   r"in canile dal|dal|in het asiel sinds|sinds|in shelter since|since)\s*:?\s*"
                   r"(\d{4}-\d{2}-\d{2}|\d{1,2}[./]\d{1,2}[./]\d{4})", re.I)
DATE_ONLY = re.compile(r"^(\d{4}-\d{2}-\d{2}|\d{1,2}[./]\d{1,2}[./]\d{4})$")
BREED_LABEL = re.compile(r"^(rasse|race|rasa|raza|razza|ras|breed|犬種|품종)\s*[:：]?\s*(.*)$", re.I)
if CATS:  # words that say the sex only in a cat's case
    MALE = re.compile(MALE.pattern + r"|\b(kater|matou|kocur\w*|gatto|gato)\b|雄|男の子|\bhankatt", re.I)
    FEMALE = re.compile(FEMALE.pattern + r"|\b(kotka|kocica|chatte|gatta|gata|kätzin|poes)\b|雌|女の子|\bhonkatt", re.I)
    CAT_GONE = re.compile(r"卒業ねこ|\bbokad\b|\btingad\b", re.I)
SEARCH_FIELDS = "select, input[type=checkbox], input[type=radio], input[type=search], input[type=text]"
HEAD = ("h1", "h2", "h3", "h4", "h5", "h6", "strong", "b")
NAME_CLASS = re.compile(r"(^|[-_ ])(name|title|header|heading|nom|nazwa|nombre|nome|naam|hogoken_name)([-_ ]|$)", re.I)
SKIP_NAME = re.compile(r"^(mehr|weiterlesen|details?|voir|plus|ver|más|leggi|scopri|więcej|zobacz|詳細|자세히|adopt|"
                       r"read more|learn more|view|profil|profile|zum tier|race|rasse|rasa|raza|razza|sexe|geschlecht|"
                       r"płeć|sexo|sesso)\b", re.I)


PLACEHOLDER = re.compile(r"placeholder|spacer|blank\.|transparent|no[-_]?image|noimage|default[-_]?(dog|animal|image)|"
                         r"animal-icons|\.svg(\?|$)", re.I)
BG = re.compile(r"background(?:-image)?\s*:[^;]*?url\(\s*(?:'([^']+)'|\"([^\"]+)\"|([^'\")\s]+))", re.I)  # quoted: may hold ( )
NAME_PREFIX = re.compile(r"^(naam|name|nom|nombre|nome|imię|imie|名前|이름)\s*[:：]\s*", re.I)


def photo_of(c, base):
    """The card's picture: an <img>, or a picture set as the background of the card or a block in it."""
    img = c.get("img") or ""
    if img and not PLACEHOLDER.search(img):
        return img.replace(" ", "%20")
    node = c.get("node")
    if node is not None:
        for el in [node] + node.find_all(style=True) + [p for p in node.parents][:2]:
            m = BG.search(el.get("style") or "") if hasattr(el, "get") else None
            u = next((g for g in m.groups() if g), "") if m else ""
            if u and not PLACEHOLDER.search(u):
                return urljoin(base, u.strip()).replace(" ", "%20").replace("(", "%28").replace(")", "%29")
    return "" if PLACEHOLDER.search(img) else img


def iso(d):
    d = d.strip()
    m = re.match(r"(\d{1,2})[./](\d{1,2})[./](\d{4})$", d)
    return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}" if m else d[:10]


def pick_name(c):
    node = c.get("node")
    if node is not None:
        for el in node.find_all(class_=NAME_CLASS):
            t = clean(el.get_text(" "))
            if t and len(t) <= 60 and not SKIP_NAME.match(t):
                return t
        for tag in HEAD:
            for h in node.find_all(tag):
                t = clean(h.get_text(" "))
                if t and len(t) <= 60 and not SKIP_NAME.match(t) and not t.endswith(":"):
                    return t
    for anchor in c.get("anchors") or []:
        for t in anchor:
            if t and len(t) <= 60 and not SKIP_NAME.match(t):
                return t
    if node is not None:
        im = node.find("img")
        if im is not None and clean(im.get("alt")) and len(clean(im.get("alt"))) <= 60:
            return clean(im.get("alt"))
    last = unquote(urlparse(c["link"]).path.rstrip("/").rsplit("/", 1)[-1])
    return re.sub(r"[-_]+", " ", re.sub(r"\.\w+$", "", last)).strip().title()


def kind_texts(c, name):
    """The texts of a card that may say which kind of animal it is, the most telling first: its short lines, the words
    of its address, the name, all of it."""
    words = unquote(c["link"]).rstrip("/").rsplit("/", 1)[-1]
    short = [x for x in c.get("strings") or [] if len(x) <= 80 and x not in name]
    return short + [re.sub(r"[-_+?=.]+", " ", words), name, c.get("text") or ""]


def facts(text, strings=(), date_is_since=False, date_is_born=False):
    """Sex, age, birth year, breed and the day the dog came in, as written on a card or a dog's page."""
    out = {}
    strings = list(strings)
    for i, x in enumerate(strings):
        m = BREED_LABEL.match(x)
        if m and not out.get("breed"):
            v = m.group(2).strip() or (strings[i + 1] if i + 1 < len(strings) else "")
            if v and len(v) <= 60 and not v.endswith(":"):
                out["breed"] = v
    s = SINCE.search(text)
    if s:
        out["since"] = iso(s.group(1))
    elif date_is_since:
        for x in strings:  # a card that only shows one date, e.g. "17.11.2026": the day it was put on the list
            if DATE_ONLY.match(x):
                out["since"] = iso(x)
                break
    if date_is_born:
        for x in strings:  # a card whose one date is the dog's birthday, e.g. "2020-06-06"
            if DATE_ONLY.match(x):
                out["born"] = iso(x)
                break
    m_f, m_m = FEMALE.search(text), MALE.search(text)
    if m_f and (not m_m or m_f.start() < m_m.start()):
        out["sex"] = "母"
    elif m_m:
        out["sex"] = "公"
    else:
        out["sex"] = "未標示"
    m = AGE.search(text)
    under = re.search(r"(?<!\d)\d{1,2}\s*[歳才]\s*未[満滿]", text)
    if m:
        first = re.search(r"(?<!\d)(\d{1,2})\s*[-–~〜～]\s*$", text[:m.start()])  # "1-3才", "2 - 3 Jahre"
        whole = first is not None and int(first.group(1)) < float(re.match(r"\d+", m.group(0)).group(0))
        more = AND_MONTHS.match(text[m.end():]) if m.group(1) or m.group(3) else None
        out["age"] = clean((first.group(0) if whole else "") + m.group(0) + (more.group(0) if more and not whole else ""))
    elif under:
        out["age"] = clean(under.group(0))
    b = BORN.search(text)
    if b and not out.get("born"):
        out["born"] = b.group(1)
    if out.get("born") and not out.get("age"):
        out["age"] = "born " + out["born"]
    return out


def records(html_text, base, href_re, *, cc, org, place, idp, dogs_only_by_words=False, keep=None, name_fix=None,
            date_is_since=False, date_is_born=False, photo_from=None, key_from_query=False, given="", facts_from=None, name_from=None, all_dogs=False):
    """keep(card) -> False leaves a card out (a shelter's own sign that the dog is not offered any more); it may also take
    words out of the card's "text" and "strings" that every card of the list carries;
    name_fix(name) -> (name, ref) splits a name like "Pchełka – 0725/26".
    key_from_query: the dog pages differ only in the part after "?" (for example ?id=3312), so the id is made from it.
    given: other animals only, what the list is about (see species.lists).
    all_dogs: the list holds dogs only, so a card that speaks of a cat ("lives well with a cat") is a dog's card too.
    name_from: a pattern whose first group is the name in the card's text, where the headings do not hold it.
    facts_from: the word with which the facts of a card begin, for a list where other text of the page can stand before it."""
    out = []
    tag = re.search(r"<base[^>]+href=[\"']([^\"']+)[\"']", html_text[:20000], re.I)
    if tag:  # the page says which address its relative links start from
        base = urljoin(base, tag.group(1))
    for c in cards(html_text, base, href_re, stop_at=SEARCH_FIELDS if OTHER else "").values():
        if keep is not None and not keep(c):
            continue
        text = c.get("text") or ""
        # the dog run leaves out cards that say cat; the cat run reads lists that hold cats only (a dog word on a
        # cat's card usually says whether the cat lives well with dogs)
        if CAT.search(text) and not DOG.search(text) and not CATS and not OTHER and not all_dogs:
            continue
        if dogs_only_by_words and not OTHER and not (CAT if CATS else DOG).search(text):
            continue
        if GONE.search(text) or (CATS and CAT_GONE.search(text)):
            TAKEN.add(c["link"])
            continue  # the shelter's own card says reserved or adopted: not offered any more
        if DEAD.search(text) or any(DEAD_LABEL.match(x) for x in (c.get("strings") or []) if len(x) <= 25):
            continue  # the shelter's own card says the dog died
        named = re.search(name_from, text) if name_from else None
        name = NAME_PREFIX.sub("", named.group(1) if named else pick_name(c))
        ref = ""
        if name_fix is not None:
            name, ref = name_fix(name)
        begin = re.search(facts_from, text) if facts_from else None
        if begin and begin.start() > 80:  # words of the page, not of the card, stand before the animal's name
            text = text[max(text.rfind(name, 0, begin.start()), 0):]
        f = facts(text, c.get("strings") or [], date_is_since, date_is_born)
        key = re.sub(r"[^0-9A-Za-z]+", "-", unquote(urlparse(c["link"]).path.strip("/")).split("/")[-1])[:60].strip("-")
        if key_from_query and urlparse(c["link"]).query:
            key = re.sub(r"[^0-9A-Za-z]+", "-", "-".join(v for _, v in parse_qsl(urlparse(c["link"]).query)))[:60].strip("-")
        if not key or len(key) < 3:  # a page name in another script: a fixed short code made from the address
            key = hashlib.md5(urlparse(c["link"]).path.encode()).hexdigest()[:12]
        rec = {"id": f"{idp}-{key}", "cc": cc, "name": name[:60], "breed": f.get("breed", ""),
               "sex": f["sex"], "age": f.get("age", ""), "place": place, "org": org, "status": "listed",
               "photo": photo_of(c, base) or (photo_from(c) if photo_from else ""), "link": c["link"], "note": text[:100], "since": f.get("since", "")}
        if ref:
            rec["ref"] = ref
        forms.read(rec, idp, text)
        if OTHER:  # rabbit, parrot, tortoise ...; a card on a mixed list that only says dog or cat is left out
            rec["kind"] = kinds.kind_of(kind_texts(c, name), given, rec["breed"])
            if rec["kind"] in kinds.GENERAL and kinds.DOG_OR_CAT.search(text):
                continue
        out.append(rec)
    return out


TAKEN = set()  # the cards left out because they say reserved or adopted; a list of only such cards was read well


def read_pages(f, first_url, href_re, page_url=None, max_pages=30, step=0, **kw):
    """Read the first list page and, if page_url is given ({n} = page number, {m} = n-1 for lists counted from 0,
    {o} = (n-1)*step and {e} = n*step for lists that count rows), the next pages until one adds nothing new.

    first_url may be several lists of one shelter (species.lists, for other animals): they are read one after the other."""
    if getattr(first_url, "lists", None):
        recs, ids, pages = [], set(), 0
        for url, about, further in first_url.lists:
            part, n = read_pages(f, str(url), href_re, page_url=further, max_pages=max_pages, step=step, given=about, **kw)
            pages += n
            recs += [x for x in part if x["id"] not in ids]
            ids |= {x["id"] for x in part}
        return recs, pages
    seen, recs, n = set(), [], 1
    url = first_url
    while url and n <= max_pages:
        r = f.get(url, timeout=60)
        if r.status_code == 404 and n > 1:
            break
        r.raise_for_status()
        if (CATS or OTHER) and "charset" not in (r.headers.get("content-type") or "").lower() and b"utf-8" in r.content[:3000].lower():
            r.encoding = "utf-8"  # the server does not say it, the page does
        new = [x for x in records(r.text, r.url, href_re, **kw) if x["link"] not in seen]
        if not new:
            break
        for x in new:
            seen.add(x["link"])
            recs.append(x)
        n += 1
        url = page_url.format(n=n, m=n - 1, o=(n - 1) * step, e=n * step) if page_url else None
    return recs, n - 1


def absolute(base, href):
    return urljoin(base, href)
