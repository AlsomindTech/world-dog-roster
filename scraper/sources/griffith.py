"""Australia: Griffith City Council's own pound, New South Wales. Read with opencities.py."""
from scraper import opencities

NAME = "Griffith City Council（澳洲 新南威爾斯州格里菲斯市）"
URL = "https://www.griffith.nsw.gov.au/Residents/Pets-and-animals/Adopt-a-pet"
COMPLETE = True
EXTRA = {}
OWN_PAGES = False  # the animals have no pages of their own


def fetch(f):
    return opencities.read(f, URL, EXTRA, org="Griffith City Council", place="Griffith, New South Wales", idp="au-griffith", contact="1300 176 077")
