"""Belgium: SRPA Veeweyde, dogs for adoption at its Brussels and Tournai shelters.

Each card has the dog's own page, a photo, breed, sex, birth year and the day the dog came in.
"""
from scraper.sources import cardlist
from scraper.species import pick

NAME = "Veeweyde（比利時 布魯塞爾、圖爾奈）"
URL = pick("https://www.veeweyde.be/nos-chiens/",
           "https://www.veeweyde.be/nos-chats/")
COMPLETE = True
EXTRA = {}
HREF = r"veeweyde\.be/adoption/[^/]+/?$"
LISTS = (("Bruxelles", URL), ("Tournai", "https://www.veeweyde.be/le-refuge-de-veeweyde-tournai/" + pick("nos-chiens/", "nos-chats/")))


def fetch(f):
    recs, seen = [], set()
    for place, url in LISTS:
        part, _ = cardlist.read_pages(f, url, HREF, cc="BE", org="Veeweyde", place=place, idp="be-veeweyde")
        for r in part:
            if r["link"] not in seen:
                seen.add(r["link"])
                recs.append(r)
        EXTRA[place] = len(part)
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
