"""Help list: Save the Dogs and Other Animals (Cernavoda, Romania), dogs that need a long-distance adopter.

The group does not hand dogs to families itself (partners in other countries do); dogs that stay in its shelter can be
supported from afar. Its long-distance adoption site has one page per kind of animal; only the dogs page is read
(cats, horses and donkeys have their own pages and are never read). Each card shows the dog's photo, name and story,
and links to the dog's own sponsor page.
"""
import re

from scraper.sources import cardlist

NAME = "Save the Dogs and Other Animals（羅馬尼亞，遠距認養）"
URL = "https://adozioniadistanza.savethedogs.eu/cani-da-adottare-a-distanza/"
LIST = "help"
COMPLETE = True
EXTRA = {}
HREF = r"regolari\.savethedogs\.eu/iniziativa/adotta-[^/]+/?$"


def fetch(f):
    r = f.get(URL, timeout=60)
    r.raise_for_status()
    recs = cardlist.records(r.text, r.url, HREF, cc="RO", org="Save the Dogs and Other Animals", place="Cernavodă",
                            idp="ro-std")
    for x in recs:
        x["name"] = x["name"].title()  # the page writes names in capitals: ACHILLES
        x["status"], x["list"] = "help", "help"
        x["id"] = "ro-std-" + x["link"].rstrip("/").rsplit("adotta-", 1)[1]
        m = re.search(r"/uploads/(\d{4})/(\d{2})/", x.get("photo") or "")
        x["since"] = f"{m.group(1)}-{m.group(2)}" if m else ""  # month the photo was put on the site
    EXTRA["count"] = len(recs)
    if not recs:
        raise RuntimeError("no dogs parsed")
    return recs
