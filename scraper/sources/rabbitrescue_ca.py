"""Canada: Rabbit Rescue Inc. (Ontario), rabbits and other small animals in foster homes.

One list page with photo and name; the animal's own page gives age, sex and a text.
"""
import re

from bs4 import BeautifulSoup

from scraper import kinds
from scraper.common import clean
from scraper.words import TODAY, not_offered, story_note

NAME = "Rabbit Rescue Inc.（加拿大 安大略，兔子救援）"
URL = "https://rabbitrescue.ca/adopt/"
COMPLETE = True
EXTRA = {}


def fetch(f):
    r = f.get(URL, timeout=60)
    r.raise_for_status()
    cards = BeautifulSoup(r.text, "lxml").select(".rabbit-item")
    recs, failed = [], 0
    for card in cards:
        a = card.find("a", href=True)
        name = re.sub(r"\s*More Info$", "", clean(card.get_text(" ")))
        if a is None or not name or not_offered(name):
            continue
        try:
            r = f.get(a["href"], timeout=40, retries=1)
            r.raise_for_status()
        except Exception:
            failed += 1
            continue
        soup = BeautifulSoup(r.text, "lxml")
        facts = next((clean(p.get_text(" ")) for p in soup.find_all("p") if "Intake:" in p.get_text()), "")
        story = soup.select_one(".single-rabbit-content")
        story = clean(story.get_text(" ")) if story is not None else ""
        if not_offered("", facts) or TODAY.search(story):
            continue
        m = {k: (re.search(rf"{k}:\s*(.+?)(?=\s+(?:Intake|Age|Gender|Spayed/Neutered|Breed|Weight):|$)", facts) or [None, ""])[1] for k in ("Age", "Gender", "Breed", "Spayed/Neutered")}
        rec = {"id": "ca-rabbitrescue-" + a["href"].rstrip("/").rsplit("/", 1)[1], "cc": "CA", "name": name[:60], "breed": m["Breed"],
               "sex": {"male": "公", "female": "母"}.get(m["Gender"].lower(), "未標示"), "age": m["Age"], "place": "Ontario", "org": "Rabbit Rescue Inc.", "status": "listed",
               "photo": (card.img or {}).get("src") or "", "link": a["href"], "note": story_note(story),
               "kind": kinds.kind_of([story[:300]], "small") if re.search(r"hamster|guinea|gerbil|\brats?\b", story[:300], re.I) else "rabbit"}
        if m["Spayed/Neutered"].lower() in ("yes", "no"):
            rec["neutered"] = m["Spayed/Neutered"].lower() == "yes"
        recs.append(rec)
    EXTRA.update({"listed": len(cards), "page_not_read": failed})
    if not recs:
        raise RuntimeError("no animals parsed")
    return recs
