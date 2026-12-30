"""24PetConnect (24petconnect.com): the adoption pages of many county and city shelters in the United States and Canada, all in
one form. A source file only names the shelter's page there (see sources/sacramento.py).

Every card holds a picture marked "Image_<number>" and lines such as "Name: MYNX (A1052430)", "Gender: Spayed Female",
"Breed: American Bulldog mix", "Animal type: Dog", "Age: 2 years, 9 months old", "Brought to the shelter: 2026.12.04". A list page shows
30 animals and says how many there are ("Animals: 1 - 30 of 493"). When fewer are read than it says, the reading counts as failed:
a list is never taken for complete when it is not. The animal's own page is /<page>/Details/<shelter>/<number>; one shelter's cards
show only names, so its animals' own pages are opened (details=True).
"""
import datetime as dt
import re

from bs4 import BeautifulSoup

from scraper import headings, kinds
from scraper.common import clean, img_url
from scraper.species import OTHER, pick
from scraper.translate import breed_rows
from scraper.words import not_offered

SITE = "https://24petconnect.com/"
MAX_PAGES = 40
LABELS = ("Name", "Gender", "Sex", "Breed", "Animal type", "Age", "Weight", "Color", "Brought to the shelter", "Intake Date", "Located at", "Location", "Shelter",
          "Availability", "Status", "ViewType", "Animal ID", "Intake Type", "Days in Care", "Days Out", "Kennel Substatus", "Comments", "Description", "More Info")
MARK = re.compile(r"Image_([A-Za-z]*\d+)$")
OPEN = re.compile(r"Details\(\s*'([^']+)'\s*,\s*'([^']+)'\s*,\s*'([^']+)'\s*\)")  # Details('VNTRAdopt', 'VNTR', 'A889480'): page, shelter, number
COUNT = re.compile(r"Animals?\s*:\s*(\d+)\s*-\s*(\d+)\s*of\s*(\d+)", re.I)
OFFERED = re.compile(r"^available\b", re.I)


def url(page):
    """The list of this run's animals."""
    return SITE + page + pick("?at=DOG", "?at=CAT", "?at=OTHER")


def _mark(img):
    return next((m.group(1) for a in ("alt", "id", "title", "name") if (m := MARK.match((img.get(a) or "").strip()))), "")


def _cards(soup):
    """[(number, the block of the card, its picture)]: the block is the biggest one round the picture that holds no other animal's."""
    out = []
    for img in soup.find_all("img"):
        ref = _mark(img)
        if not ref or any(ref == x[0] for x in out):
            continue
        node = img
        while node.parent is not None and node.parent.name not in ("body", "html", "[document]"):
            up = node.parent
            if any(_mark(x) not in ("", ref) for x in up.find_all("img")) or len(clean(up.get_text(" "))) > 1500:
                break
            node = up
        out.append((ref, node, img))
    return out


def _day(text):
    for form in ("%Y.%m.%d", "%Y-%m-%d", "%b %d, %Y", "%B %d, %Y", "%m/%d/%Y"):
        try:
            return dt.datetime.strptime(text.strip(), form).date().isoformat()
        except ValueError:
            pass
    return ""


def _sex(text):
    t = text.lower()
    sex = "母" if "female" in t else "公" if "male" in t else "未標示"
    return sex + "（已結紮）" if sex != "未標示" and re.search(r"spay|neuter", t) else sex


def _breed(text):
    """"Chihuahua - Smooth Coated and Dachshund mix" -> "Chihuahua, Dachshund mix": the coat is left out, two breeds are told apart."""
    out = []
    for part in re.split(r"\s+and\s+", text.strip()):
        m = re.match(r"(.+?)\s+-\s+(.+?)(\s+mix)?$", part, re.I)
        if m:
            other = f"{m.group(2)} {m.group(1)}"  # "Poodle - Standard" -> "Standard Poodle", when that is a breed of the table
            part = (other if breed_rows(other)[0] else m.group(1)) + (m.group(3) or "")
        out.append(part)
    return ", ".join(dict.fromkeys(out))[:60]


def parse(html_text, base, page, *, cc, org, place, idp):
    """(records, first, last, total) of one list page; first, last and total are the page's own numbers (0 when it has none)."""
    soup = BeautifulSoup(html_text, "lxml")
    for x in soup(["script", "style", "noscript", "select"]):
        x.decompose()
    out = []
    for ref, node, img in _cards(soup):
        texts = list(node.stripped_strings)
        facts = headings.labelled([clean(x) for x in texts], LABELS)
        kind = facts.get("animal type", "").lower()
        if kind and ((kind in ("dog", "cat")) if OTHER else (kind != pick("dog", "cat"))):
            continue
        state = facts.get("availability") or facts.get("status") or ""
        if (state and not OFFERED.match(state)) or facts.get("viewtype", "adopt").lower() not in ("adopt", "") or not_offered(facts.get("name"), state):
            continue
        name = re.sub(r"\s*\(?\s*#?\s*" + re.escape(ref) + r"\s*\)?\s*$", "", facts.get("name", "")).strip(" *\"'.-")
        opened = OPEN.search(str(node)) or OPEN.search(str((node.parent.attrs if node.parent is not None else {}).get("onclick") or ""))
        photo = img_url(img, base)
        name = re.sub(r"\s*\(.*$", "", name).strip() or name  # "Royce (Hidden Gem)": remarks of the shelter
        rec = {"id": f"{idp}-{ref}", "cc": cc, "name": (name.title() if name.isupper() else name)[:60] or ref, "breed": "", "sex": "未標示", "age": "", "place": place, "org": org, "status": "available", "photo": "" if re.search(r"no[-_]?(?:image|photo)", photo, re.I) else photo,
               "link": f"{SITE}{opened.group(1)}/Details/{opened.group(2)}/{opened.group(3)}" if opened else base, "ref": ref, "note": "", "since": ""}
        facts_of(facts, rec)
        if not opened:
            rec["link_kind"] = "shelter"  # no page for this animal was found: people ask with its number
        if not name:
            rec["name_placeholder"] = True
        if OTHER:
            rec["kind"] = kinds.kind_of([facts.get("breed", ""), kind])
        out.append(rec)
    m = COUNT.search(clean(soup.get_text(" ")))
    first, last, total = (int(x) for x in m.groups()) if m else (0, 0, 0)
    return out, first, last, total


def facts_of(facts, rec):
    """Writes the facts that a card or an own page gives (labelled lines) into a record."""
    if facts.get("breed"):
        rec["breed"] = _breed(facts["breed"])
    if _sex(facts.get("gender") or facts.get("sex") or "") != "未標示":
        rec["sex"] = _sex(facts.get("gender") or facts["sex"])
    age = re.sub(r"\s*\bold\b|^age unknown$|^unknown$", "", facts.get("age", ""), flags=re.I).strip()
    if age:
        rec["age"] = age
    if facts.get("color"):
        rec["color"] = facts["color"][:40]
    came = _day(facts.get("brought to the shelter") or facts.get("intake date") or "")
    if came:
        rec["since"] = came


def open_details(f, recs, extra):
    """Fills in the facts from every animal's own page; the ones whose page says that they are gone are left out."""
    out, unread = [], 0
    for r in recs:
        try:
            g = f.get(r["link"], timeout=40, retries=1)
            if g.status_code == 404:
                continue
            g.raise_for_status()
        except PermissionError:
            raise
        except Exception:
            unread += 1
            out.append(r)
            continue
        soup = BeautifulSoup(g.text, "lxml")
        for x in soup(["script", "style", "noscript", "nav", "footer", "select"]):
            x.decompose()
        facts_of(headings.labelled([clean(x) for x in soup.stripped_strings], LABELS + ("Kennel", "City Found", "Bio")), r)
        if OTHER:
            r["kind"] = kinds.kind_of([r["breed"]])
        out.append(r)
    extra["own_pages_not_read"] = unread
    return out


def read(f, page, extra, details=False, **who):
    """All animals of a shelter's page. extra: the source's EXTRA, for the report."""
    first_url = url(page)
    recs, ids, last, total, n = [], set(), 0, 0, 0
    while n < MAX_PAGES:
        r = f.get(first_url + (f"&index={last}" if n else ""), timeout=60)
        r.raise_for_status()
        part, start, end, total = parse(r.text, first_url, page, **who)
        n += 1
        if n > 1 and start != last + 1:
            raise RuntimeError(f"page {n} starts with animal {start}, not {last + 1}: the further pages have another address")
        recs += [x for x in part if x["id"] not in ids]
        ids |= {x["id"] for x in part}
        last = end
        if not end or end >= total:
            break
    extra.update(pages=n, said=total)
    if not total and len(ids) >= 25:
        raise RuntimeError("the page does not say how many animals there are")
    if total and last < total:
        raise RuntimeError(f"{last} of {total} animals read")
    if not recs and not OTHER:
        raise RuntimeError(pick("no dogs parsed", "no cats parsed"))
    return open_details(f, recs, extra) if details else recs
