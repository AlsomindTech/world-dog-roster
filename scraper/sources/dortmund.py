"""Germany: Tierschutzzentrum Dortmund, the City of Dortmund's own animal home: dogs looking for a home.

The city's overview builds its list in the visitor's browser. An animal's own page has the name and breed as its heading, labelled facts
(Geburtsdatum, Geschlecht, Größe, Im Tierschutzzentrum seit dem) and small cards of the other animals that are looking for a home, with
"reserviert" on the ones that are promised to somebody. So one page leads to all others: the reading starts from the pages that were on
our list the day before, or from START.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper import kinds
from scraper.common import clean, img_url
from scraper.species import CAT, OTHER
from scraper.words import not_offered, story_note

NAME = "Tierschutzzentrum Dortmund（德國 多特蒙德市）"
URL = "https://www.dortmund.de/themen/tiere/tierschutzzentrum/tiervermittlung/"
START = ["mr-bo-3", "venus", "crusty-2", "gabby-3", "chico-4", "bernd-5", "ben-3", "kruemel-2", "mila-2", "thor-2", "findus", "angel-2", "erna"]
COMPLETE = True
EXTRA = {}
OWN_PAGES = False  # they are all opened here
MAX_PAGES = 120
OWN = re.compile(r"https://www\.dortmund\.de/themen/tiere/tierschutzzentrum/tiervermittlung/[\w-]+\.html")
FEMALE, MALE = re.compile(r"\bweiblich\b", re.I), re.compile(r"\bmännlich\b", re.I)


def day(text):
    m = re.search(r"(\d{1,2})\.(\d{1,2})\.((?:19|20)\d\d)", text or "")
    return (int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None


def record(name, breed, born, sex, photo, link, kind):
    b = day(born)
    s = "母" if FEMALE.search(sex) else "公" if MALE.search(sex) else "未標示"
    if s != "未標示" and re.search(r"kastriert|sterilisiert", sex, re.I):
        s += "（已結紮）"
    slug = link.rsplit("/", 1)[-1].removesuffix(".html")
    rec = {"id": "de-dortmund-" + slug, "cc": "DE", "name": name[:40], "breed": breed[:60], "sex": s, "age": f"born {b[2]}.{b[1]}.{b[0]}" if b else "", "place": "Dortmund",
           "org": "Tierschutzzentrum Dortmund (Stadt Dortmund)", "status": "listed", "photo": photo, "link": link, "ref": "", "note": "", "since": ""}
    if OTHER:
        rec["kind"] = kinds.kind_of([kind, breed])
    return rec


def ours(kind):
    """Is this the kind of animal that this run lists? kind: the site's own word (Hund, Katze, Kaninchen ...)."""
    k = "dog" if kind.lower().startswith("hund") else "cat" if kind.lower().startswith("katze") else "other" if kind else ""
    return k == ("other" if OTHER else "cat" if CAT else "dog")


def heading(text):
    """"Mr Bo, Schnauzer-Heideterrier-Mix" -> name, breed."""
    name, _, breed = text.partition(",")
    return name.strip(), breed.strip()


def parse(html_text, base):
    """({address: record or None (reserved)} of the page's own animal and of the cards of other animals)."""
    soup, found = BeautifulSoup(html_text, "lxml"), {}
    for card in soup.select("dtm-teaser"):
        a, badge = card.select_one("a[href]"), card.select_one("dtm-category-badge")
        link = urljoin(base, a["href"]) if a is not None else ""
        if not OWN.fullmatch(link) or badge is None or not ours(badge.get("label") or ""):
            continue
        if any(not_offered("", clean(t.get_text())) for t in card.select("dtm-tag")):
            found[link] = None
            continue
        facts = dict(x.split(":", 1) for li in card.select("li") if ":" in (x := clean(li.get_text(" "))))
        name, breed = heading(clean(card.select_one("[slot=headline]").get_text(" ")))
        img = card.find("img")
        found[link] = record(name, breed, facts.get("Geburtsdatum"), facts.get("Geschlecht", ""), img_url(img, base) if img is not None else "", link, badge.get("label") or "")
        card.decompose()
    for card in soup.select("dtm-teaser"):
        card.decompose()
    head = soup.select_one("main h1") or soup.find("h1")
    texts = [clean(x) for x in soup.stripped_strings]
    after = lambda label: next((texts[i + 1] for i, x in enumerate(texts[:-1]) if x == label), "")  # noqa: E731
    kind = after("Schlagwörter")
    if head is not None and ours(kind) and after("Geschlecht"):
        name, breed = heading(clean(head.get_text(" ")))
        photo = next((u for i in soup.find_all("img") if "/import-bilder-tiervermittlung/" in (u := img_url(i, base) or "")), "")
        rec = record(name, breed, after("Geburtsdatum"), after("Geschlecht"), photo, base, kind)
        came = day(after("Im Tierschutzzentrum seit dem"))
        rec["since"] = f"{came[0]}-{came[1]:02d}-{came[2]:02d}" if came else ""
        rec["note"] = story_note(after("Allgemeines Verhalten"))
        taken = any(not_offered("", clean(t.get_text())) for t in soup.select("dtm-tag")) or not_offered(name)
        found[base] = None if taken else rec
    return found


def fetch(f):
    queue = [u for u in getattr(f, "known", []) if OWN.fullmatch(u)] + [f"{URL}{x}.html" for x in START]
    recs, taken, opened, unread = {}, set(), 0, 0
    asked = set()
    while queue and opened < MAX_PAGES:
        link = queue.pop(0)
        if link in asked:
            continue
        asked.add(link)
        try:
            r = f.get(link, timeout=60, retries=1)
            if r.status_code in (404, 410):  # it has found a home
                continue
            r.raise_for_status()
        except PermissionError:
            raise
        except Exception:
            unread += 1
            continue
        opened += 1
        for address, rec in parse(r.text, r.url).items():
            if address not in asked:
                queue.append(address)
            if rec is None:
                taken.add(address)
            elif address not in recs or address == r.url:  # the animal's own page says more than its card
                recs[address] = rec
    EXTRA.update(own_pages=opened, not_read=unread, taken=len(taken))
    if unread > max(3, opened * 0.25):
        raise RuntimeError(f"{unread} of {opened + unread} animals' pages could not be read")
    out = [r for a, r in recs.items() if a not in taken]
    if not out:
        raise RuntimeError("no dogs parsed")
    return out
