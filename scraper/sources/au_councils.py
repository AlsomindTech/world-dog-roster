"""Australia: the pounds and shelters that smaller councils run themselves, in New South Wales and Victoria. Read with opencities.py.

Every council has a page with all animals in its care; only the ones that it marks as available for adoption are taken. The animals have no
pages of their own: people ask the council with the number. A council whose page does not open is left out for the day.
Not used: Fairfield (its dogs are at Blacktown's centre, blacktown.py), Federation Council (its page has test entries).
"""
import re

from bs4 import BeautifulSoup

from scraper import opencities
from scraper.species import pick

NAME = "澳洲各地方政府的收容所（新南威爾斯州、維多利亞州）"
COUNCILS = [  # code, council, place, page
    ("qprc", "Queanbeyan-Palerang Regional Council", "Queanbeyan, New South Wales", "https://www.qprc.nsw.gov.au/Services/Animals/Find-Animals-For-Sale-Adoption-and-Lost-Pets"),
    ("griffith", "Griffith City Council", "Griffith, New South Wales", "https://www.griffith.nsw.gov.au/Residents/Pets-and-animals/Adopt-a-pet"),
    ("nambucca", "Nambucca Valley Council", "Nambucca Valley, New South Wales", "https://www.nambucca.nsw.gov.au/Residents/Animals-Pets/Nambucca-Valley-Pound"),
    ("armidale", "Armidale Regional Council", "Armidale, New South Wales", "https://www.armidale.nsw.gov.au/Services/Animals-and-pets/Adopt-a-pet"),
    ("bathurst", "Bathurst Regional Council", "Bathurst, New South Wales", "https://www.bathurst.nsw.gov.au/Services/Animals-for-Adoption"),
    ("wingecarribee", "Wingecarribee Shire Council", "Wingecarribee, New South Wales", "https://www.wsc.nsw.gov.au/facilities/animal-shelter/animals-available-for-adoption"),
    ("midwestern", "Mid-Western Regional Council", "Mudgee, New South Wales", "https://www.midwestern.nsw.gov.au/Services/Pets-and-animals/Pets-in-the-pound"),
    ("kempsey", "Kempsey Shire Council", "Kempsey, New South Wales", "https://www.kempsey.nsw.gov.au/Residents/Animals-pets/Animals-in-care"),
    ("warrumbungle", "Warrumbungle Shire Council", "Coonabarabran, New South Wales", "https://www.warrumbungle.nsw.gov.au/Residents-Services/Pets-and-Animals/Lost-AnimalsAnimals-for-Adoption"),
    ("sthgrampians", "Southern Grampians Shire Council", "Hamilton, Victoria", "https://www.sthgrampians.vic.gov.au/Our-Services/Pets-Animals/Animals-for-Adoption"),
    ("bawbaw", "Baw Baw Shire Council", "Baw Baw, Victoria", "https://www.bawbawshire.vic.gov.au/Resident-Information/Animals/Animals-for-Adoption"),
]
URL = COUNCILS[0][3]
COMPLETE = True
EXTRA = {}
OWN_PAGES = False  # the animals have no pages of their own
SHARED = True  # the same pages for dogs, cats and other animals
PHONE = re.compile(r"(?<![\d$])(?:\(0\d\)\s?\d{4}\s?\d{4}|0\d\s\d{4}\s\d{4}|1[38]00\s?\d{3}\s?\d{3})(?!\d)")


def phone(html_text):
    """The telephone number that the page gives, first the one in the text about its animals."""
    soup = BeautifulSoup(html_text, "lxml")
    for x in soup(["script", "style", "noscript"]):
        x.decompose()
    for part in (soup.select_one("main, [role=main]"), soup):
        found = PHONE.findall(part.get_text(" ")) if part is not None else []
        local = [x for x in found if not x.startswith("1")]  # the pound's own number before the council's
        if found:
            return (local or found)[0].replace("(", "").replace(")", "")
    return ""


def fetch(f):
    global COMPLETE
    recs, failed, read = [], {}, {}
    for code, council, place, url in COUNCILS:
        extra = {}
        try:
            part = opencities.read(f, url, extra, org=council, place=place, idp="au-" + code, contact="")
        except RuntimeError as e:
            if extra.get("read") == 0 and re.search(r"(?<!\d)0\s+Result", f.page.text if f.page is not None else ""):
                part = []  # the council has no animals now
            else:
                failed[code] = str(e)[:80]
                continue
        except Exception as e:
            failed[code] = f"{type(e).__name__}: {e}"[:80]
            continue
        number = phone(f.get(url, timeout=60).text) if part else ""
        for r in part:
            r["contact"] = number or r.get("contact", "")
        read[code] = f"{len(part)} of {extra.get('read')}"
        recs += part
    COMPLETE = not failed
    EXTRA.update(read=read, failed=failed)
    if len(failed) > len(COUNCILS) / 3:
        raise RuntimeError(f"{len(failed)} of {len(COUNCILS)} councils could not be read: {failed}")
    return recs
