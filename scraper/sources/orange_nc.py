"""US: Orange County Animal Services, North Carolina: the county's own shelter. Read with petconnect.py."""
from scraper import petconnect

NAME = "Orange County Animal Services（美國 北卡羅來納州橙郡）"
PAGE = "ORNCAdopt"
URL = petconnect.url(PAGE)
COMPLETE = True
EXTRA = {}


def fetch(f):
    return petconnect.read(f, PAGE, EXTRA, cc="US", org="Orange County Animal Services", place="Chapel Hill, North Carolina", idp="us-orangenc")
