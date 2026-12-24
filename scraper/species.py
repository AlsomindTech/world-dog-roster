"""Which animals this run is about: dogs (the default), cats, or all other animals.

There is one program and one daily run. It is called once for the dogs (SPECIES not set), once for the cats
(SPECIES=cat) and once for the other animals (SPECIES=other: rabbits, small animals, birds, reptiles, fish, horses and
farm animals). The lists are stored apart: dogs in site/data and site/state, cats in site/cat/data and site/cat/state,
other animals in site/other/data and site/other/state. A source file that also has cats or other animals says what is
different for them with pick(dog, cat, other).
"""
import os

SPECIES = os.environ.get("SPECIES") or "dog"
if SPECIES not in ("dog", "cat", "other"):
    raise SystemExit(f"unknown SPECIES {SPECIES!r}: use dog, cat or other")
CAT = SPECIES == "cat"
OTHER = SPECIES == "other"


def pick(dog, cat, other=None):
    """The value for this run."""
    return other if OTHER else cat if CAT else dog


class Lists(str):
    """The address of a source's first list; .lists holds all its lists (see lists())."""
    lists = ()


def lists(*rows):
    """A source's lists of other animals. Each row: (address, what the list is about, address of its further pages).

    What the list is about is a kind from kinds.py ("rabbit": every animal on it is a rabbit), a group ("bird",
    "small", "reptile", "fish", "horse", "farm": the card says which) or "" (all other animals). The last two may be left out;
    the address of the further pages is written as for cardlist.read_pages.
    """
    out = Lists(rows[0] if isinstance(rows[0], str) else rows[0][0])
    out.lists = []
    for r in rows:
        r = (r,) if isinstance(r, str) else tuple(r)
        out.lists.append(r + ("", None)[len(r) - 1:])
    return out


def zh(text):
    """The Chinese wording written for the dog list, for this run's animals."""
    if CAT:
        return text.replace("狗", "貓").replace("幼犬", "幼貓").replace("成犬", "成貓").replace("老犬", "老貓").replace("青年犬", "年輕")
    if OTHER:
        return text.replace("狗", "動物").replace("幼犬", "幼年").replace("成犬", "成年").replace("老犬", "老年").replace("青年犬", "年輕")
    return text


def site_dir(site):
    """Where this run's list is kept: the site folder for dogs, its cat/ or other/ folder for the others."""
    return site if SPECIES == "dog" else os.path.join(site, SPECIES)
