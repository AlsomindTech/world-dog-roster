"""US: Ventura County Animal Services, California: the county's own shelters (the county's site names this page). Read with petconnect.py; its cards show only
names, so every animal's own page is opened."""
from scraper import petconnect

NAME = "Ventura County Animal Services（美國 加州文圖拉郡）"
PAGE = "VNTRAdopt"
URL = petconnect.url(PAGE)
COMPLETE = True
EXTRA = {}


def fetch(f):
    return petconnect.read(f, PAGE, EXTRA, details=True, cc="US", org="Ventura County Animal Services", place="Ventura County, California", idp="us-ventura")
