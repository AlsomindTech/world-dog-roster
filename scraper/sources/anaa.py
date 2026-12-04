"""Spain: ANAA (Asociación Nacional Amigos de los Animales), Madrid, dogs for adoption.

All dogs on one list page; each card shows sex, weight and birth date.
"""
from scraper.sources import cardlist

NAME = "ANAA Asociación Nacional Amigos de los Animales（西班牙 馬德里）"
URL = "https://www.anaaweb.org/perros-en-adopcion"
COMPLETE = True
EXTRA = {}
HREF = r"anaaweb\.org/(?:[a-z]{2}/)?animales/\d+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="ES", org="ANAA", place="Madrid", idp="es-anaa")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
