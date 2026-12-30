"""Canada: City of Toronto Animal Services: the city's own shelters. (toronto_humane.py is the Toronto Humane Society, a charity.) Read with petconnect.py."""
from scraper import petconnect

NAME = "City of Toronto Animal Services（加拿大 多倫多市）"
PAGE = "TorontoAdoptablePets"
URL = petconnect.url(PAGE)
COMPLETE = True
EXTRA = {}


def fetch(f):
    return petconnect.read(f, PAGE, EXTRA, cc="CA", org="City of Toronto Animal Services", place="Toronto, Ontario", idp="ca-torontocity")
