"""What an animal's own page says next to its name. Some shelters write "reserved" or "not for adoption yet" only there,
not on the list. Used by the daily spot check (run.py) and by discover.py."""
import re

from bs4 import BeautifulSoup

from scraper.words import DEAD, GONE

FRAME = ("nav", "header", "footer", "form", "aside")
RIGHTS = re.compile(r"(?:all\s+)?rights?\s+reserved|droits?\s+r[ée]serv[ée]s?|derechos\s+reservados|diritti\s+riservati|reserved\s+rights", re.I)
AFTER = 260  # characters read after the name: the label, the facts, the first words of the story
BEFORE = 70  # characters read before it: a label above the name


def near_name(html_text, name):
    """The stretches of the page around the animal's name (its title first), without the frame of the site."""
    soup = BeautifulSoup(html_text, "lxml")
    title = " ".join(soup.title.get_text(" ").split()) if soup.title else ""
    for tag in soup(["script", "style", "noscript", "select", "template", "title"]):
        tag.decompose()
    whole = " ".join(" ".join(x.split()) for x in soup.stripped_strings)
    for tag in soup(FRAME):
        tag.decompose()
    text = " ".join(" ".join(x.split()) for x in soup.stripped_strings)
    if len(text) < 200:  # a page whose tags are not closed: everything counts as its menu
        text = whole
    short = re.split(r"\s*[(\[（【｜|]|\s[-–—]\s", name or "")[0].strip() or (name or "")
    spots = [m.start() for m in re.finditer(re.escape(short), text, re.I)][:3] if len(short) > 1 else []
    out, end = [title], -1
    for a in spots:
        if a < end:
            continue
        end = a + len(short) + AFTER
        out.append(text[max(0, a - BEFORE):end])
    if not spots:
        out.append(text[:AFTER])
    return out


def says_taken(html_text, name):
    """The words next to the animal's name on its own page that say it is not offered (any more), "" when there are none."""
    for part in near_name(html_text, name):
        part = RIGHTS.sub(" ", part)
        m = GONE.search(part) or DEAD.search(part)
        if m:
            return " ".join(part[max(0, m.start() - 30):m.end() + 30].split())
    return ""
