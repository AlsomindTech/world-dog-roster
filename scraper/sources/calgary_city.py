"""Canada: City of Calgary Animal Services: the city's own shelter (the city's adoption page names this list). Read with petconnect.py."""
from scraper import petconnect

NAME = "City of Calgary Animal Services（加拿大 卡加利市）"
PAGE = "CalgaryAdopt"
URL = petconnect.url(PAGE)
COMPLETE = True
EXTRA = {}


def fetch(f):
    return petconnect.read(f, PAGE, EXTRA, cc="CA", org="City of Calgary Animal Services", place="Calgary, Alberta", idp="ca-calgarycity")
