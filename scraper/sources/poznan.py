"""Poland: Poznań animal shelter (Schronisko dla zwierząt w Poznaniu), dogs for adoption.

All dogs on one list page; each card shows the dog's number, age and weight.
"""
from scraper.sources import cardlist
from scraper.species import OTHER, pick

NAME = "Schronisko dla zwierząt w Poznaniu（波蘭 波茲南）"
URL = pick("https://schronisko.com/zwierzeta/?_f=1&_gatunek=pies",
           "https://schronisko.com/zwierzeta/?_f=1&_gatunek=kot",
           "https://schronisko.com/zwierzeta/?_f=1&_gatunek=inny")
COMPLETE = True
EXTRA = {}
HREF = r"schronisko\.com/zwierze/[^/?]+/?$"


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="PL", org="Schronisko w Poznaniu", place="Poznań", idp="pl-poznan")
    EXTRA["pages"] = pages
    if not recs and not OTHER:  # a list of other animals may be empty for a time
        raise RuntimeError("no dogs parsed")
    return recs
