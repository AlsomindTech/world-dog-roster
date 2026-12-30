"""Australia: Blacktown Animal Rehoming Centre (BARC), Blacktown City Council's own centre in Sydney: dogs, cats and other animals.

Read with opencities.py. The site asks programs not to open the animals' own pages (robots.txt); people can.
"""
from scraper import opencities

NAME = "Blacktown Animal Rehoming Centre（澳洲 雪梨布萊克敦市）"
URL = "https://www.thebarc.com.au/Adopt/Meet-our-animals-for-adoption"
COMPLETE = True
EXTRA = {}


def fetch(f):
    return opencities.read(f, URL, EXTRA, own="/Animals/", org="Blacktown Animal Rehoming Centre (Blacktown City Council)", place="Blacktown, New South Wales",
                           idp="au-blacktown", contact="02 5300 6000")
