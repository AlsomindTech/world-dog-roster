"""Shared reader for the animal lists of Australian councils whose websites are made with OpenCities.

A council's page lists every animal in its care, ten a page: a heading with the name or number, "Found on 17 December 2026", and
labelled lines (Council Reference Number, Breed, Colour, Sex, Desexed, Additional Info, Available for Adoption: Yes). Strays whose owner
is still being looked for are in the same list without that last line: they are counted and left out. The next page is asked for with the page's
own "Next" button (a form). This file is not a source itself: blacktown.py and au_councils.py say which councils' pages to read.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper import kinds
from scraper.common import clean, img_url
from scraper.species import CAT, OTHER, pick
from scraper.stories import age_in, breed_in, sex_in
from scraper.words import not_offered, story_note

MAX_PAGES = 40
MONTH = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
OURS = re.compile(pick(r"\b(?:dog|dogs|puppy|puppies)\b", r"\b(?:cat|cats|kitten|kittens)\b", r"."), re.I)
DOG_OR_CAT = re.compile(r"\b(?:dogs?|cats?|pupp(?:y|ies)|kittens?)\b", re.I)
CALLED = re.compile(r"\b(?:I\W?m|I am|[Mm]y name is|[Mm]eet)\s+((?:(?:Mr|Mrs|Ms|Miss|Lady|Sir|Little|Big|Old)\.?\s+)?[A-Z][\w'’-]+(?:\s+(?:and|&)\s+[A-Z][\w'’-]+)?)")
SHORT = {"am staff": "American Staffordshire Terrier", "amstaff": "American Staffordshire Terrier", "staffy": "Staffordshire Bull Terrier", "cattle": "Australian Cattle Dog",
         "bulldog (american)": "American Bulldog", "bulldog (australian)": "Australian Bulldog", "bulldog (british)": "English Bulldog"}  # how the councils write them
NOT_NAME = re.compile(r"^(?:a|an|the|very|so|not|looking|good|friendly|shy|male|female|restricted|dogs?|cats?|kittens?|pupp(?:y|ies)|your|our|just|still|currently|"
                      r"lost|found|missing|rego|imp|impound(?:ed)?|pound|surrender(?:ed)?|stray|unknown|na|n/a|no|yes)$", re.I)
STATUS = re.compile(r"adopt|available|ready|lost|missing|found|male\b|rego|impound|surrender|\bfor sale\b", re.I)


def age_of(text):
    """"Adult 4y-6y" -> "4-6 years", "Puppy 2m-6m" -> "2-6 months", "Senior" -> "senior"."""
    m = re.search(r"(\d{1,2})\s*([ym])?\w*\s*-\s*(\d{1,2})\s*([ym])", text, re.I)
    if m:
        a, b = {"y": "years", "m": "months"}[(m.group(2) or m.group(4)).lower()], {"y": "years", "m": "months"}[m.group(4).lower()]
        low, high = (m.group(3), m.group(1)) if a == b and int(m.group(1)) > int(m.group(3)) else (m.group(1), m.group(3))  # "12m-6m"
        return f"{low}{'' if a == b else ' ' + a}-{high} {b}"
    m = re.search(r"(\d{1,2})\s*([ym])(?:\b|\+)", text, re.I)
    if m:
        return f"{m.group(1)} {'years' if m.group(2).lower() == 'y' else 'months'}"
    m = re.match(r"\s*(puppy|kitten|juvenile|young|adult|mature|senior)", text, re.I)
    return {"mature": "senior", "juvenile": "young"}.get(m.group(1).lower(), m.group(1).lower()) if m else ""


def breed_of(breed, cross):
    """"Am-Staff" -> American Staffordshire Terrier; with the breed that it is crossed with, when the council gives it."""
    full = lambda x: SHORT.get(re.sub(r"[\s-]+", " ", x).strip().lower(), re.sub(r"(?<=\w)-(?=[\w(])", " ", x).strip())  # noqa: E731
    if not cross or cross.lower() in ("no", "n/a", "none", "unknown", breed.lower()):
        return full(breed)[:60]
    return (full(breed) + (" cross" if re.fullmatch(r"cross|x|yes|mix(?:ed)?", cross, re.I) else " x " + full(cross)))[:60]


def name_of(heading, text):
    """The animal's name: "#131 Boss" -> Boss, "Conney - ready for adoption - DSH, Male - 0751" -> Conney; "" when there is only a number."""
    for part in re.split(r"\s+[-–|]\s+|\s*\|\s*", re.sub(r"[“”\"]", "", heading)):
        part = re.sub(r"\s*\([A-Z]{2,4}\)", "", part)  # "Suki (SUR)", "Checkers (STR)": surrendered, stray
        part = re.sub(r"\bpound name\b|#?\b(?:[a-z]{1,5}-)?\w*\d[\w/-]*\b|#", " ", part, flags=re.I)
        words = [w for w in part.split() if not NOT_NAME.match(w)]
        name = " ".join(words).strip(" -–,:'’*")
        if len(name) > 1 and not STATUS.search(part):
            return name.title() if name.isupper() else name
    return next((m.group(1) for m in CALLED.finditer(text[:200]) if not NOT_NAME.match(m.group(1))), "")


def parse(html_text, base, who, own=""):
    """(records of this run's animals, how many entries of all kinds the page has, how many the site says there are)."""
    soup, out, n = BeautifulSoup(html_text, "lxml"), [], 0
    for item in soup.select(".list-item"):
        if item.select_one("h2") is None or item.select_one(".list-item-details, .published-on") is None:
            continue
        n += 1
        facts = {}
        for li in item.select("li"):
            label, value = li.select_one(".field-label"), li.select_one(".field-value")
            if label is not None and value is not None:
                facts[clean(label.get_text()).lower()] = value
        plain = {k: clean(v.get_text(" ")) for k, v in facts.items()}
        tags = item.select_one(".tagged-as-list")
        heading, kind = clean(item.select_one("h2").get_text()), plain.get("type", "") + " " + (clean(tags.get_text(" ")).replace("Tagged as:", "") if tags is not None else "")
        if not kind.strip(" ,") or (DOG_OR_CAT.search(kind) if OTHER else not OURS.search(kind)):
            continue
        lines = [clean(x) for x in facts["additional info"].stripped_strings] if "additional info" in facts else []
        text = re.sub(r"^Description e\.g\.? .{0,60}?Max \d+ characters\s*(?:\(letters\)\s*)?", "", " ".join(lines), flags=re.I)  # the hint of the council's own form
        offered = next((v for k, v in plain.items() if "adopt" in k), "")  # "Available for Adoption", "Enquire about adopting by calling 6566 3200"
        if offered.lower() != "yes" or not_offered(heading, text[:300]):
            continue
        name = name_of(heading, text)
        after = lambda label: next((lines[i + 1].strip(" :") for i, x in enumerate(lines[:-1]) if re.fullmatch(label + r"\s*:?", x, re.I)), "")  # noqa: E731
        ref = plain.get("council reference number") or next(iter(re.findall(r"#?\d{2,}", heading)), "")
        breed, cross = plain.get("breed", ""), after("Crossbreed")
        came = re.search(r"\b(\d{1,2})\s+(\w{3})\w*\s+(20\d\d)", clean((item.select_one(".published-on") or item).get_text(" ")), re.I)
        since = f"{came.group(3)}-{MONTH.get(came.group(2).lower(), 1):02d}-{int(came.group(1)):02d}" if came else ""
        img = item.select_one("img.thumbnail-image") or item.find("img")
        about = [x.strip(" -") for x in lines if x.startswith("-") and len(x) > 4]
        sex = {"male": "公", "female": "母"}.get(plain.get("sex", "").lower().split(" ")[0]) or sex_in(f"{heading}. {text}")
        if sex != "未標示" and plain.get("desexed", "").lower().startswith("yes"):
            sex += "（已結紮）"
        slug = re.sub(r"[^a-z0-9]+", "-", ref.lower()).strip("-")
        if not own:  # these numbers start again every year, and one number can stand for two animals
            slug = "-".join(x for x in (slug, re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"), since.replace("-", "")) if x)
        rec = {"id": f"{who['idp']}-{slug}", "cc": "AU", "name": (name or ref or heading)[:40],
               "breed": breed_of(breed, cross) or ("" if CAT or OTHER else breed_in(text[:300])), "sex": sex,
               "age": age_of(after("Age")) or age_in(f"{heading}. {text}"), "color": plain.get("colour", "")[:40], "place": who["place"], "org": who["org"], "status": "available",
               "photo": img_url(img, base) if img is not None else "", "link": urljoin(base, own + ref) if own else base, "ref": ref,
               "note": ", ".join(about[:4])[:100] or story_note(text), "since": since}
        if not own:
            rec["link_kind"], rec["contact"] = "shelter", who["contact"]
        if not name:
            rec["name_placeholder"] = True
        if OTHER:
            rec["kind"] = kinds.kind_of([breed, kind, text[:200]])
        out.append(rec)
    said = re.search(r"(\d+)\s*Result\(s\) Found", clean(soup.get_text(" ")), re.I)
    return out, n, int(said.group(1)) if said else 0


def next_form(html_text, base):
    """(address, fields) that the page's "Next" button sends; None on the last page."""
    soup = BeautifulSoup(html_text, "lxml")
    button = soup.select_one("input[type=submit][title='Next page']")
    form = button.find_parent("form") if button is not None else None
    if form is None or button.has_attr("disabled"):
        return None
    fields = {i["name"]: i.get("value", "") for i in form.find_all("input", attrs={"type": ["hidden", "text"]}) if i.get("name")}
    for s in form.find_all("select"):
        chosen = s.find("option", selected=True) or s.find("option")
        if s.get("name") and chosen is not None:
            fields[s["name"]] = chosen.get("value", "")
    fields[button["name"]] = button.get("value", "")
    return urljoin(base, form.get("action") or base), fields


def pages(f, url, extra, parse_page):
    """The records of all pages. parse_page(html, address) gives (records, entries on the page, entries that the site says it has)."""
    r = f.get(url, timeout=60)
    r.raise_for_status()
    recs, ids, read, said, n_pages = [], set(), 0, 0, 0
    while True:
        part, n, said = parse_page(r.text, r.url)
        n_pages, read = n_pages + 1, read + n
        recs += [x for x in part if x["id"] not in ids]
        ids |= {x["id"] for x in part}
        more = next_form(r.text, r.url) if n and n_pages < MAX_PAGES else None
        if more is None:
            break
        r = f.post(*more)
        r.raise_for_status()
    extra.update(pages=n_pages, read=read, said=said)
    if read < said:
        raise RuntimeError(f"{read} of {said} animals read")
    if not read:  # with entries but none of this run's animals, the list was read well
        raise RuntimeError(pick("no dogs parsed", "no cats parsed", "no animals parsed"))
    return recs


def read(f, url, extra, own="", **who):
    """All animals of a council's page that are for adoption. own: the start of the animals' own addresses, where they have any."""
    return pages(f, url, extra, lambda t, base: parse(t, base, who, own))
