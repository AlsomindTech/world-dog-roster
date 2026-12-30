"""Australia: Armidale Regional Council's own companion animal shelter, New South Wales. Read with opencities.py."""
from scraper import opencities

NAME = "Armidale Regional Council（澳洲 新南威爾斯州阿米代爾）"
URL = "https://www.armidale.nsw.gov.au/Services/Animals-and-pets/Adopt-a-pet"
COMPLETE = True
EXTRA = {}
OWN_PAGES = False  # the animals have no pages of their own


def fetch(f):
    return opencities.read(f, URL, EXTRA, org="Armidale Regional Council", place="Armidale, New South Wales", idp="au-armidale", contact="1300 136 833")
