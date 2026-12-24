"""Poland: Stowarzyszenie Pomocy Królikom (rabbit aid association), rabbits for adoption in its foster homes.

All rabbits are on one page. Each card says how far the adoption is: "Aktywne" and "Długo czeka na dom" (waiting for a
long time) are offered; "Adopcja w toku" (adoption in progress) and "Zarezerwowany" (reserved) are left out.
"""
from scraper.sources import cardlist

NAME = "Stowarzyszenie Pomocy Królikom（波蘭，兔子救援協會）"
URL = "https://www.kroliki.net/pl/adopcje/lista/"
COMPLETE = True
EXTRA = {}
HREF = r"kroliki\.net/pl/adopcje/lista/\d+-[^/?]+$"
OPEN = ("Aktywne", "Długo czeka na dom")
WORDS = {}


def offered(card):
    """Keeps the cards whose own status line says the rabbit is offered; the card's class names tell region and sex."""
    node = card.get("node")
    col = None if node is None else node if "card-col" in (node.get("class") or []) else node.find_parent(class_="card-col")
    if col is None:
        return False
    WORDS[card["link"]] = col.get("class") or []
    foot = col.select_one(".card-footer")
    return foot is not None and any(x in foot.get_text(" ") for x in OPEN)


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="PL", org="Stowarzyszenie Pomocy Królikom", place="Polska",
                                      idp="pl-kroliki", keep=offered, given="rabbit")
    for r in recs:
        words = WORDS.get(r["link"], [])
        r["sex"] = "母" if "samica" in words else "公" if "samiec" in words else r["sex"]
        r["id"] = "pl-kroliki-" + r["link"].rsplit("/", 1)[1].split("-")[0]
        region = next((w for w in words if w.endswith(("skie", "ckie"))), "")
        if region:
            r["place"] = "woj. " + region
        if "kastracja" in words or "sterylizacja" in words:
            r["neutered"] = True
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no rabbits parsed")
    return recs
