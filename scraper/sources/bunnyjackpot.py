"""UK: The Bunnyjackpot Foundation, rabbits, guinea pigs and hamsters.

Each card shows a photo, the state (Available, Reserved, Coming soon), the name and the kind of animal; only the available ones are kept.
Their own pages add breed, birth, sex and a text.
"""
import re

from bs4 import BeautifulSoup

from scraper import kinds
from scraper.common import clean

NAME = "The Bunnyjackpot Foundation（英國，兔子與小動物）"
URL = "https://bunnyjackpotfoundation.co.uk/adoption"
COMPLETE = True
EXTRA = {}
FACTS = ("Adoption status", "Species", "Breed", "Estimated Birth", "Date of Birth", "Sex", "Can live outside", "Are you right")


def list_cards(html_text):
    """[(state, name, kind of animal, address, photo)] of one list page."""
    out = []
    for a in BeautifulSoup(html_text, "lxml").select("a.ppd-animal-listing[href]"):
        lines = [clean(x.get_text(" ")) for x in a.select(".elementor-heading-title")]
        if len(lines) >= 3:
            photo = (a.img or {}).get("src") or ""
            out.append((lines[0], lines[1], lines[2], a["href"], "" if "photo-coming" in photo else photo))
    return out


def fact(text, label):
    """What stands after a label on the animal's page, up to the next label."""
    m = re.search(rf"\b{label}\s+(.{{1,60}}?)\s+(?:{'|'.join(FACTS)})\b", text)
    return m.group(1) if m else ""


def fetch(f):
    cards = {}
    for n in range(1, 31):
        r = f.get(URL if n == 1 else f"{URL}/page/{n}", timeout=60)
        if r.status_code == 404 and n > 1:
            break
        r.raise_for_status()
        new = {c[3]: c for c in list_cards(r.text) if c[3] not in cards}
        if not new:
            break
        cards.update(new)
    recs, failed = [], 0
    for state, name, what, link, photo in cards.values():
        if state.lower() != "available":
            continue
        try:
            r = f.get(link, timeout=40, retries=1)
            r.raise_for_status()
        except Exception:
            failed += 1
            continue
        soup = BeautifulSoup(r.text, "lxml")
        for tag in soup(["script", "style", "noscript", "nav", "header", "footer"]):
            tag.decompose()
        text = clean(soup.get_text(" "))
        if fact(text, "Adoption status").lower() not in ("available", ""):
            continue
        sex, born, breed = fact(text, "Sex"), fact(text, "(?:Estimated Birth|Date of Birth)"), fact(text, "Breed")
        story = re.search(rf"\bAbout {re.escape(name)}\s+(.+)", text)
        recs.append({"id": "uk-bunnyjackpot-" + link.rstrip("/").rsplit("/", 1)[1], "cc": "GB", "name": name[:60], "breed": "" if breed.lower() == "unknown" else breed,
                     "sex": {"male": "公", "female": "母"}.get(sex.lower(), "未標示"), "age": f"born {born}" if born else "", "place": "", "org": "The Bunnyjackpot Foundation",
                     "status": "listed", "photo": photo, "link": link, "note": story.group(1)[:140] if story else "",
                     "kind": kinds.kind_of([re.sub(r"^\d+\s*", "", what), name], "small")})
    EXTRA.update({"listed": len(cards), "page_not_read": failed})
    if not cards:
        raise RuntimeError("no animals parsed")
    return recs
