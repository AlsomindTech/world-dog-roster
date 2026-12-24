"""Spain: Protectora de Animales y Plantas de Málaga, dogs for adoption.

The list runs over several pages (perros-en-adopcion/1/, /2/ ...); each dog has its own page.
"""
import unicodedata

from scraper.sources import cardlist
from scraper.species import pick

NAME = "Protectora de Animales y Plantas de Málaga（西班牙 馬拉加）"
URL = pick("https://www.protectoramalaga.com/perros-en-adopcion/1/",
           "https://www.protectoramalaga.com/gatos-en-adopcion/1/")
COMPLETE = True
EXTRA = {}
HREF = r"protectoramalaga\.com/perro-en-adopcion/[^/]+/\d+/"  # cats have the same kind of address
PAGE = pick("https://www.protectoramalaga.com/perros-en-adopcion/{n}/",
            "https://www.protectoramalaga.com/gatos-en-adopcion/{n}/")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, max_pages=40, cc="ES", org="Protectora de Málaga",
                                      place="Málaga", idp="es-malaga")
    for r in recs:  # the dog's number is in its address: /perro-en-adopcion/toni/9108/1//
        parts = [p for p in r["link"].split("/perro-en-adopcion/")[1].split("/") if p]
        if len(parts) >= 2 and parts[1].isdigit():
            r["id"] = "es-malaga-" + parts[1]
        # the site answers "not found" when the name in the address has an accent; it only looks at the number
        r["link"] = unicodedata.normalize("NFKD", r["link"]).encode("ascii", "ignore").decode()
    EXTRA["pages"] = pages
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
