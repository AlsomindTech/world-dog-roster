"""Australia: Queanbeyan-Palerang Regional Council's own animal management facility, New South Wales. Read with opencities.py."""
from scraper import opencities

NAME = "Queanbeyan-Palerang Regional Council（澳洲 新南威爾斯州昆比恩）"
URL = "https://www.qprc.nsw.gov.au/Services/Animals/Find-Animals-For-Sale-Adoption-and-Lost-Pets"
COMPLETE = True
EXTRA = {}
OWN_PAGES = False  # the animals have no pages of their own


def fetch(f):
    return opencities.read(f, URL, EXTRA, org="Queanbeyan-Palerang Regional Council Animal Management Facility", place="Queanbeyan, New South Wales", idp="au-qprc", contact="02 6285 6269")
