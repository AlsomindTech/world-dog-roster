"""Spain: ANAA (Asociación Nacional Amigos de los Animales), Madrid, dogs for adoption.

All dogs on one list page; each card shows sex, weight and birth date.
The list also shows dogs whose own page the site has taken away: their address leads to the front page and their
photo address answers 404 (seen 4 December 2026 for 6 of 10 dogs tried). So each dog's own page is opened, and a
dog whose page does not show it any more is left out.
"""
from urllib.parse import urlparse

from scraper import kinds
from scraper.sources import cardlist
from scraper.species import OTHER, pick

NAME = "ANAA Asociación Nacional Amigos de los Animales（西班牙 馬德里）"
URL = pick("https://www.anaaweb.org/perros-en-adopcion",
           "https://www.anaaweb.org/gatos-en-adopcion",
           "https://www.anaaweb.org/otros-animales-en-adopcion")
COMPLETE = True
EXTRA = {}
HREF = r"anaaweb\.org/(?:[a-z]{2}/)?animales/\d+/?$"


def page_shows_dog(f, rec):
    """None when the page could not be asked; else whether the dog's address still opens the dog's own page."""
    try:
        r = f.get(rec["link"], timeout=40, retries=1)
    except Exception:
        return None
    shown = r.status_code == 200 and "/animales/" in urlparse(r.url).path
    if shown and OTHER:  # the page names the kind ("Especie Cabra"), the list does not
        rec["kind"] = kinds.from_page(r.text, rec["name"])[0]
    return shown


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="ES", org="ANAA", place="Madrid", idp="es-anaa")
    EXTRA["pages"] = pages
    if not recs:
        if OTHER:
            return recs
        raise RuntimeError("no dogs parsed")
    kept, gone, unknown = [], 0, 0
    for r in recs:
        ok = page_shows_dog(f, r)
        if ok:
            kept.append(r)
        elif ok is None:
            unknown += 1
        else:
            gone += 1
    EXTRA.update({"listed": len(recs), "page_gone": gone, "page_not_answered": unknown})
    if unknown > len(recs) * 0.3:
        raise RuntimeError(f"{unknown} of {len(recs)} dog pages did not answer")
    if not kept:
        raise RuntimeError("no dog page opened")
    return kept
