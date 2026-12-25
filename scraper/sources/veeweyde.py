"""Belgium: SRPA Veeweyde, dogs for adoption at its Brussels and Tournai shelters.

Each card has the dog's own page, a photo, breed, sex, birth year and the day the dog came in.
"""
from scraper.sources import cardlist
from scraper.species import OTHER, pick

NAME = "Veeweyde（比利時 布魯塞爾、圖爾奈）"
URL = pick("https://www.veeweyde.be/nos-chiens/",
           "https://www.veeweyde.be/nos-chats/",
           "https://www.veeweyde.be/nos-rongeurs/")
COMPLETE = True
EXTRA = {}
HREF = r"veeweyde\.be/adoption/[^/]+/?$"
LISTS = (("Bruxelles", URL), ("Tournai", "https://www.veeweyde.be/le-refuge-de-veeweyde-tournai/" + pick("nos-chiens/", "nos-chats/", "")))
if OTHER:  # small animals are listed for Brussels only
    LISTS = LISTS[:1]


def fetch(f):
    recs, seen = [], set()
    for place, url in LISTS:
        part, _ = cardlist.read_pages(f, url, HREF, cc="BE", org="Veeweyde", place=place, idp="be-veeweyde", facts_from=r"\bRace\s*:")
        for r in part:
            if r["link"] not in seen:
                seen.add(r["link"])
                recs.append(r)
        EXTRA[place] = len(part)
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
