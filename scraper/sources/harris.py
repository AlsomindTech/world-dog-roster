"""US: Harris County Pets, Texas: the county's own shelter. Read with petconnect.py."""
from scraper import petconnect

NAME = "Harris County Pets（美國 德州哈里斯郡）"
PAGE = "HarrisCountyAdoptablePets"
URL = petconnect.url(PAGE)
COMPLETE = True
EXTRA = {}


def fetch(f):
    return petconnect.read(f, PAGE, EXTRA, cc="US", org="Harris County Pets", place="Houston, Texas", idp="us-harris")
