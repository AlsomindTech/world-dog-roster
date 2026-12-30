"""Australia: Blacktown Animal Rehoming Centre (BARC), Blacktown City Council's own centre in Sydney: dogs, cats and other animals.

One list for all animals, ten a page; the next page is asked for with the page's own "Next" button (a form). Every entry has the
council's number, kind, breed, colour, sex and a text ("Hi, Im Honeycomb! ... Age: Adult 4y-6y ... Crossbreed: Staffy"). The site asks
programs not to open the animals' own pages (robots.txt); people can.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper import kinds
from scraper.common import clean, img_url
from scraper.species import OTHER, pick
from scraper.words import not_offered

NAME = "Blacktown Animal Rehoming Centre（澳洲 雪梨布萊克敦市）"
URL = "https://www.thebarc.com.au/Adopt/Meet-our-animals-for-adoption"
COMPLETE = True
EXTRA = {}
MAX_PAGES = 40
MONTH = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
CALLED = re.compile(r"\b(?:I\W?m|I am|[Mm]y name is|[Mm]eet)\s+([A-Z][\w'’-]+(?:\s+(?:and|&)\s+[A-Z][\w'’-]+)?)")
NOT_NAME = re.compile(r"^(?:A|An|The|Very|So|Not|Looking|Good|Friendly|Shy|Male|Female|Restricted|Dog|Cat|Kitten|Puppy|Your|Our|Just|Still|Currently)$", re.I)


def age_of(text):
    """"Adult 4y-6y" -> "4-6 years", "Puppy 2m-6m" -> "2-6 months", "Senior" -> "senior"."""
    m = re.search(r"(\d{1,2})\s*([ym])?\w*\s*-\s*(\d{1,2})\s*([ym])", text, re.I)
    if m:
        a, b = {"y": "years", "m": "months"}[(m.group(2) or m.group(4)).lower()], {"y": "years", "m": "months"}[m.group(4).lower()]
        return f"{m.group(1)}{'' if a == b else ' ' + a}-{m.group(3)} {b}"
    m = re.search(r"(\d{1,2})\s*([ym])(?:\b|\+)", text, re.I)
    if m:
        return f"{m.group(1)} {'years' if m.group(2).lower() == 'y' else 'months'}"
    m = re.match(r"\s*(puppy|kitten|juvenile|young|adult|mature|senior)", text, re.I)
    return {"mature": "senior", "juvenile": "young"}.get(m.group(1).lower(), m.group(1).lower()) if m else ""


def parse(html_text, base):
    """(records of this run's animals, how many entries of all kinds the page has, how many the site says there are)."""
    soup, out, n = BeautifulSoup(html_text, "lxml"), [], 0
    for item in soup.select(".item-adoption"):
        n += 1
        facts = {}
        for li in item.select("li"):
            label, value = li.select_one(".field-label"), li.select_one(".field-value")
            if label is not None and value is not None:
                facts[clean(label.get_text()).lower()] = value
        plain = {k: clean(v.get_text(" ")) for k, v in facts.items()}
        ref, kind = plain.get("council reference number") or clean(item.select_one("h2").get_text()), plain.get("type", "").lower()
        if (re.search(r"\b(?:dog|cat|puppy|kitten)", kind) if OTHER else not re.search(pick(r"dog|puppy", r"cat|kitten"), kind)):
            continue
        lines = [clean(x) for x in facts["additional info"].stripped_strings] if "additional info" in facts else []
        text = " ".join(lines)
        if plain.get("available for adoption", "yes").lower() != "yes" or not_offered("", text[:200]):
            continue
        named = next((m.group(1) for m in CALLED.finditer(text[:160]) if not NOT_NAME.match(m.group(1))), "")
        after = lambda label: next((lines[i + 1].strip(" :") for i, x in enumerate(lines[:-1]) if re.fullmatch(label + r"\s*:?", x, re.I)), "")  # noqa: E731
        cross = after("Crossbreed")
        breed = plain.get("breed", "")
        came = re.search(r"Impounded on\s+(\d{1,2})\s+(\w{3})\w*\s+(20\d\d)", clean(item.get_text(" ")), re.I)
        img = item.select_one("img.thumbnail-image") or item.find("img")
        about = [x.strip(" -") for x in lines if x.startswith("-") and len(x) > 4]
        rec = {"id": "au-blacktown-" + ref.lower(), "cc": "AU", "name": (named or ref)[:40], "breed": (f"{breed} x {cross}" if cross and cross.lower() not in ("no", "n/a", breed.lower()) else breed)[:60],
               "sex": {"male": "公", "female": "母"}.get(plain.get("sex", "").lower().split(" ")[0], "未標示"), "age": age_of(after("Age")), "color": plain.get("colour", "")[:40],
               "place": "Blacktown, New South Wales", "org": "Blacktown Animal Rehoming Centre (Blacktown City Council)", "status": "available",
               "photo": img_url(img, base) if img is not None else "", "link": urljoin(base, "/Animals/" + ref), "ref": ref, "note": ", ".join(about[:4])[:100],
               "since": f"{came.group(3)}-{MONTH.get(came.group(2).lower(), 1):02d}-{int(came.group(1)):02d}" if came else ""}
        if not named:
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


def fetch(f):
    r = f.get(URL, timeout=60)
    r.raise_for_status()
    recs, ids, read, said, pages = [], set(), 0, 0, 0
    while True:
        part, n, said = parse(r.text, r.url)
        pages, read = pages + 1, read + n
        recs += [x for x in part if x["id"] not in ids]
        ids |= {x["id"] for x in part}
        more = next_form(r.text, r.url) if n and pages < MAX_PAGES else None
        if more is None:
            break
        r = f.post(*more)
        r.raise_for_status()
    EXTRA.update(pages=pages, read=read, said=said)
    if said and read < said:
        raise RuntimeError(f"{read} of {said} animals read")
    if not recs and not OTHER:
        raise RuntimeError(pick("no dogs parsed", "no cats parsed"))
    return recs
