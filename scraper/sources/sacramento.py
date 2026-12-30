"""US: Sacramento County Animal Care Services (Bradshaw Animal Shelter), California: the county's own shelter. Read with petconnect.py."""
from scraper import petconnect

NAME = "Sacramento County Animal Care Services（美國 加州沙加緬度郡）"
PAGE = "SacramentoCountyAdoptablePets"
URL = petconnect.url(PAGE)
COMPLETE = True
EXTRA = {}


def fetch(f):
    return petconnect.read(f, PAGE, EXTRA, cc="US", org="Sacramento County Animal Care Services", place="Sacramento, California", idp="us-sacramento")
