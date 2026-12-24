"""Belgium (Flanders): adopteereendier.be, the Flemish government's register where every recognised Flemish
animal shelter puts the animals it has for adoption; dogs only.

The shelters enter their animals here themselves (it is their own listing system, not a copy of another site);
each dog has its own page here. Sixteen dogs a page (?page=2 ...).
"""
import re

from scraper import kinds
from scraper.sources import cardlist
from scraper.species import OTHER, lists, pick

NAME = "adopteereendier.be（比利時 法蘭德斯 政府登錄的收容所）"
URL = pick("https://www.adopteereendier.be/honden",
           "https://www.adopteereendier.be/katten",
           lists(("https://www.adopteereendier.be/konijnen-en-knaagdieren", "small", "https://www.adopteereendier.be/konijnen-en-knaagdieren?page={n}"),
                 ("https://www.adopteereendier.be/overigedieren", "", "https://www.adopteereendier.be/overigedieren?page={n}")))
COMPLETE = True
EXTRA = {}
HREF = pick(r"adopteereendier\.be/honden/\d+/[^/?#]+$",
            r"adopteereendier\.be/katten/\d+/[^/?#]+$",
            r"adopteereendier\.be/(?:konijnen-en-knaagdieren|overigedieren)/[^/]+/\d+/[^/?#]+$")
PAGE = pick("https://www.adopteereendier.be/honden?page={n}",
            "https://www.adopteereendier.be/katten?page={n}")


# "Huiskat Korthaar Kattin - 3 jaar en 2 maand", "Blanche - V - 4 jaar en 1 maand": Reu, Kater, M are male, Teef, Kattin, V female
SEX = re.compile(r"\b(Reu|Teef|Kater|Kattin|Poes) - \d|\s- ([MV])\b")


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, page_url=PAGE, max_pages=80, cc="BE",
                                      org="Vlaamse erkende dierenasielen", place="Vlaanderen", idp="be-adopteer")
    for r in recs:  # the dog's number is in its address: /honden/144308/blanche
        m = SEX.search(r["note"])
        if m:
            r["sex"] = "母" if (m.group(1) or m.group(2)) in ("Teef", "Kattin", "Poes", "V") else "公"
        if OTHER:  # /konijnen-en-knaagdieren/cavia/145303/tiramisu, /overigedieren/reptielen/145020/baardagaam
            about, num = r["link"].rstrip("/").split("/")[-3:-1]
            r["id"] = "be-adopteer-" + num
            r["kind"] = kinds.find(about) or r["kind"] or kinds.group_in(about)
            continue
        r["id"] = "be-adopteer-" + r["link"].rstrip("/").split(pick("/honden/", "/katten/"))[1].split("/")[0]
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
