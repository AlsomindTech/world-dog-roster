"""US: Multnomah County Animal Services (Portland, Oregon): the county's own shelter, dogs and cats.

One list for all animals, 24 a page; the site asks programs to read only the first page (robots.txt), so the list is never complete.
A card has the name, what the shelter asks of the new home ("No Cats", "OK with Kids 12+"),
the breed, the sex, the age and where the animal lives. The breed is the only word that says which kind of animal it is
("American Shelter Dog", "Domestic Cat"); an animal whose breed says neither is left out and named in the report.
"""
import re

from scraper.sources import cardlist
from scraper.species import pick
from scraper.translate import breed_info

NAME = "Multnomah County Animal Services（美國 奧勒岡州波特蘭）"
URL = "https://www.multcopets.org/adoptables"
COMPLETE = False
EXTRA = {}
SHARED = True  # dogs and cats are on the same pages: read once for both
HREF = r"multcopets\.org/adoptable/\d+/?$"
SEX = re.compile(r"(?:neutered |spayed |intact |unaltered )?(?:male|female|unknown)(?: sex)?", re.I)
RULE = re.compile(r"(?:no|ok|good|not|only|needs?|adults?|kids?|children|dogs?|cats?)\b.{0,40}", re.I)
OTHER_KIND = re.compile(pick(r"\bcat\b|domestic\s+\w+hair|\bkitten\b|rabbit|guinea|hamster|bird|parrot|snake|lizard|turtle|tortoise|chicken|rooster|pig\b|goat",
                             r"\bdog\b|\bpuppy\b|rabbit|guinea|hamster|bird|parrot|snake|lizard|turtle|tortoise|chicken|rooster|pig\b|goat"), re.I)
OURS = re.compile(pick(r"\bdog\b|\bpuppy\b|\bpit ?bull|shepherd|terrier|retriever|hound", r"\bcat\b|domestic\s+\w+hair|\bkitten\b"), re.I)
CARDS = {}


def keep(card):
    texts = [x for x in card.get("strings") or [] if x]
    i = next((i for i, x in enumerate(texts) if SEX.fullmatch(x)), 0)
    breed = texts[i - 1] if i else ""
    if OTHER_KIND.search(breed) and not OURS.search(breed):
        return False
    if not OURS.search(breed) and not any(breed_info(breed)):
        EXTRA["kind_not_clear"].append(breed or " ".join(texts)[:60])
        return False
    CARDS[card["link"]] = {"breed": "" if re.fullmatch(r"american shelter dog|domestic cat", breed, re.I) else breed,
                           "note": ", ".join(x for x in texts[:i - 1] if RULE.fullmatch(x)) or ("目前在寄養家庭" if "In Foster" in texts else "")}
    return True


def fetch(f):
    CARDS.clear()
    EXTRA["kind_not_clear"] = []
    recs, _ = cardlist.read_pages(f, URL, HREF, cc="US", org="Multnomah County Animal Services", place="Troutdale, Oregon", idp="us-multnomah", keep=keep, all_dogs=True)
    for r in recs:
        r.update(CARDS.get(r["link"], {}))
        r["ref"] = r["link"].rstrip("/").rsplit("/", 1)[-1]
    if not recs:
        raise RuntimeError(pick("no dogs parsed", "no cats parsed"))
    return recs
