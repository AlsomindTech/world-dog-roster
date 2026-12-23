"""Which animal this run is about. One program keeps two separate sets of data:

  SPECIES=dog (default)  site/data, site/state          the dog list, read by the page and by other programs
  SPECIES=cat            site/cat/data, site/cat/state  the cat list, with its own page at /cat/

A source file says what differs with pick(dog, cat); everything else (robots.txt, delays, comparing with the day
before, spot checks, levels, files for other programs) is the same code for both.
"""
import os

SPECIES = os.environ.get("SPECIES") or "dog"
if SPECIES not in ("dog", "cat"):
    raise SystemExit(f"unknown SPECIES {SPECIES!r}")
CAT = SPECIES == "cat"


def pick(dog, cat):
    return cat if CAT else dog


def zh(text):
    """The Chinese wording of the data files, for the animal of this run."""
    return text.replace("狗", "貓").replace("幼犬", "幼貓").replace("成犬", "成貓").replace("老犬", "老貓") if CAT else text


def site_dir(site):
    """Where this run's data live inside the published site folder."""
    return os.path.join(site, "cat") if CAT else site
