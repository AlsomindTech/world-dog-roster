"""US: Hitchcock Road Animal Services, California: the public shelter of Monterey County and the City of Salinas. Read with petconnect.py."""
from scraper import petconnect

NAME = "Hitchcock Road Animal Services（美國 加州蒙特雷郡）"
PAGE = "MontereyCountyAdoptablePets"
URL = petconnect.url(PAGE)
COMPLETE = True
EXTRA = {}


def fetch(f):
    return petconnect.read(f, PAGE, EXTRA, cc="US", org="Hitchcock Road Animal Services", place="Salinas, California", idp="us-monterey")
