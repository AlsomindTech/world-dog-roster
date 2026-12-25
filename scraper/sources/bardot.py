"""France: Fondation Brigitte Bardot, dogs for adoption in its refuges.

The adoption site groups the dogs by age (0-3 years, 4-9 years, over 9); each dog has its own page.
"""
import re

from scraper.sources import cardlist
from scraper.species import pick

NAME = "Fondation Brigitte Bardot（法國）"
URL = pick("https://adoption.fondationbrigittebardot.fr/adopter-un-chien.php?a=de_0_a_3_ans",
           "https://adoption.fondationbrigittebardot.fr/adopter-un-chat.php?a=de_0_a_3_ans")
COMPLETE = True
EXTRA = {}
HREF = pick(r"chien_a_adopter\.php\?a=[^&]+&id=\d+",
            r"chat_a_adopter\.php\?a=[^&]+&id=\d+")
GROUPS = ("de_0_a_3_ans", "de_4_a_9_ans", "de_plus_de_9_ans")


def without_age(name):
    """The name on the card holds the age: "ANA (12 ans)"."""
    return re.sub(r"\s*\((?:\d+\s*(?:ans?|mois|semaines?)|moins d.un an)\)\s*$", "", name, flags=re.I) or name, ""


def fetch(f):
    recs, seen = [], set()
    for g in GROUPS:
        url = f"https://adoption.fondationbrigittebardot.fr/adopter-un-{pick('chien', 'chat')}.php?a={g}"
        try:
            part, _ = cardlist.read_pages(f, url, HREF, cc="FR", org="Fondation Brigitte Bardot", place="France",
                                          idp="fr-bardot", name_fix=without_age)
        except Exception as e:  # one age group missing must not hide the others
            EXTRA[g] = f"{type(e).__name__}"
            continue
        for r in part:
            r["id"] = "fr-bardot-" + r["link"].rsplit("id=", 1)[-1]
            if r["link"] not in seen:
                seen.add(r["link"])
                recs.append(r)
        EXTRA[g] = len(part)
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
