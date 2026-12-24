"""US: Mickaboo Companion Bird Rescue (California), parrots and other birds in foster homes.

Four lists by size give name, sort and photo; the bird's own page gives its sex and health and says where it is
("Currently in Foster Care"). Birds in hospice care are not placed any more and are left out.
"""
import collections
import re

from bs4 import BeautifulSoup

from scraper import kinds
from scraper.common import clean
from scraper.words import TODAY, not_offered, story_note

NAME = "Mickaboo Companion Bird Rescue（美國 加州，鳥類救援）"
URL = "https://mickaboo.org/birds"
SIZES = ("x-large", "large", "medium", "small")
COMPLETE = True
EXTRA = {}
SEX = {"Male": "公", "Female": "母"}


def breed(species, sort):
    """"Cockatiel – Pied"; the rescue's own groups are written as the species they hold."""
    if species.startswith("Conures of"):  # a wild flock of San Francisco: "Cherry Head/hybrid: SF Flock"
        species, sort = "Conure", sort.split("/")[0]
    if species == "Parakeet" and "Budgie" in sort:
        species, sort = "Budgerigar", sort.replace("Budgie", "").strip()
    if species == "Finch/Canary":  # the kind says "canary / finch" already
        species, sort = ("Canary", "") if sort == "Canary" else ("", "" if sort == "Finch" else sort)
    if species == "Other Rare":
        species = ""
    return " – ".join(x for x in (species, "" if sort in ("Unclassified", "Standard", "Unknown") else sort) if x)


def list_birds(html_text):
    """{number: (name, sort, species, photo)} of one list page."""
    out = {}
    for row in BeautifulSoup(html_text, "lxml").select(".asm-birds-by-species"):
        a = row.select_one('.asm-birds-info a[href^="/bird/"]')
        if a is None:
            continue
        sort = row.select_one(".asm-birds-info span")
        img = row.find("img")
        src = (img.get("src") or "") if img is not None else ""
        out[a["href"].rsplit("/", 1)[1]] = (clean(a.get_text(" ")), clean(sort.get_text(" ")).lstrip("- ") if sort else "",
                                            clean(img.get("alt")) if img is not None else "", "" if "no-photo" in src else src)
    return out


def read_page(html_text):
    """(facts, where the bird is, its story) from the bird's own page; None when the page shows no bird."""
    soup = BeautifulSoup(html_text, "lxml")
    box = soup.select_one(".asm-birds-detail__quick-info")
    if box is None:
        return None
    facts, state = {}, []
    for div in box.find_all("div", recursive=False):
        label = div.find("strong")
        text = clean(div.get_text(" "))
        if label is not None:
            facts[clean(label.get_text(" ")).rstrip(":")] = text.split(":", 1)[-1].strip()
        elif div.find("a") is None and text:
            state.append(text)
    story = next((h.find_next_sibling("div") for h in soup.find_all("h3") if clean(h.get_text(" ")) == "Biography"), None)
    return facts, " ".join(state), clean(story.get_text(" ")).replace("`", "'") if story is not None else ""


def fetch(f):
    found = {}
    for size in SIZES:
        r = f.get(f"{URL}/{size}", timeout=60)
        r.raise_for_status()
        found.update(list_birds(r.text))
    r = f.get(f"{URL}/hospice", timeout=60)
    r.raise_for_status()
    hospice = set(list_birds(r.text))
    recs, states, failed = [], collections.Counter(), 0
    for num, (name, sort, species, photo) in found.items():
        if num in hospice:
            continue
        link = f"https://mickaboo.org/bird/{num}"
        try:
            r = f.get(link, timeout=40, retries=1)
            r.raise_for_status()
            page = read_page(r.text)
        except Exception:
            page = None
        if page is None:
            failed += 1  # not known whether it is offered: left out today
            continue
        facts, state, story = page
        states[state or "not written"] += 1
        if not_offered(name, state) or TODAY.search(story):  # "I'm not available for adoption at this time"
            continue
        health = facts.get("Health Status", "")
        recs.append({"id": f"us-mickaboo-{num}", "cc": "US", "name": name[:60], "breed": breed(species, sort),
                     "sex": SEX.get(facts.get("Sex", ""), "未標示"), "age": "", "place": "California", "org": "Mickaboo Companion Bird Rescue", "status": "listed",
                     "photo": "https://mickaboo.org" + photo.replace("/thumbs/", "/full/") if photo else "", "link": link, "ref": num,
                     "note": story_note(story, f"Health: {health}" if health else ""),
                     "kind": kinds.kind_of([species, sort, name], "bird", species)})
    EXTRA.update({"listed": len(found), "hospice": len(hospice), "states": dict(states.most_common(12)), "page_not_read": failed})
    if failed > len(found) * 0.3:
        raise RuntimeError(f"{failed} of {len(found)} pages were not read")
    if not recs:
        raise RuntimeError("no birds parsed")
    return recs
