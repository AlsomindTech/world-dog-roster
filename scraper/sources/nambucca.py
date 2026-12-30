"""Australia: Nambucca Valley Council's own pound, New South Wales. Read with opencities.py."""
from scraper import opencities

NAME = "Nambucca Valley Council（澳洲 新南威爾斯州南巴卡谷）"
URL = "https://www.nambucca.nsw.gov.au/Residents/Animals-Pets/Nambucca-Valley-Pound"
COMPLETE = True
EXTRA = {}
OWN_PAGES = False  # the animals have no pages of their own


def fetch(f):
    return opencities.read(f, URL, EXTRA, org="Nambucca Valley Council Pound", place="Nambucca Valley, New South Wales", idp="au-nambucca", contact="02 6568 2555")
