"""Austria: Tierschutz Austria (Wiener Tierschutzverein, Vösendorf), dogs for adoption.

The dog list (animalGroup=Hund) shows every dog with its own page, photo, sex, age, breed and number.
"""
from scraper.sources import cardlist
from scraper.species import pick

NAME = "Tierschutz Austria（奧地利 維也納）"
URL = pick("https://www.tierschutz-austria.at/tiervermittlung/unsere-tiere/?animalGroup=Hund&animalFrom=0&animalTo=25",
           "https://www.tierschutz-austria.at/tiervermittlung/unsere-tiere/?animalGroup=Katze&animalFrom=0&animalTo=25")
COMPLETE = True
EXTRA = {}
HREF = r"tierschutz-austria\.at/tiervermittlung/unsere-tiere/[^/?#]+/?$"
PAGE = pick("https://www.tierschutz-austria.at/tiervermittlung/unsere-tiere/?animalGroup=Hund&animalFrom={o}&animalTo={e}",
            "https://www.tierschutz-austria.at/tiervermittlung/unsere-tiere/?animalGroup=Katze&animalFrom={o}&animalTo={e}")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, step=25, max_pages=30, cc="AT",
                                      org="Tierschutz Austria", place="Wien", idp="at-tsa")
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
