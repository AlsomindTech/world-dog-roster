"""What an animal's own page says about whether it is offered. Some shelters write "Reserved!" or "not for adoption" only
there, not on the list. Used by the daily check in run.py and by discover.py.

A page also tells the animal's story, and a story uses the same words in another sense ("a little reserved", "he was adopted
as a puppy and came back"). So a word or phrase about the past counts only as a label, a short text of its own near the
animal's name; a phrase about today counts at the beginning of any text. Links are left out: they lead to other animals.
"""
import re
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

from bs4 import BeautifulSoup
from bs4.element import PreformattedString  # comments and the like

from scraper.common import Fetcher
from scraper.words import DEAD, DEAD_LABEL, PAST, SINGLE, TODAY

FRAME = ("nav", "header", "footer", "form", "aside")
WORD = re.compile(SINGLE, re.I)
PAST_LABEL = re.compile(PAST, re.I | re.M)
RIGHTS = re.compile(r"rights?\s+reserved|droits?\s+r[ée]serv|derechos\s+reservados|diritti\s+riservati", re.I)
BEFORE, AFTER = 4, 420  # texts read before the name; characters read after it


def texts(html_text):
    """(title, [text, ...]) of a page: its texts in order, without the frame of the site and without links."""
    soup = BeautifulSoup(html_text, "lxml")
    title = " ".join(soup.title.get_text(" ").split()) if soup.title else ""
    for tag in soup(["script", "style", "noscript", "select", "template", "title", "option"]):
        tag.decompose()

    def pieces():
        for x in soup.find_all(string=True):
            t = " ".join(x.split())
            if not t or isinstance(x, PreformattedString):
                continue
            a = x.find_parent("a")
            if a is None or not a.get("href") or a["href"].startswith("#"):
                yield t
    whole = list(pieces())
    for tag in soup(FRAME):
        tag.decompose()
    main = list(pieces())
    return title, (main if sum(map(len, main)) >= 200 else whole)  # tags not closed: everything counts as the menu


def near_name(html_text, name):
    """The page's title and the texts around the animal's name (the first three places where it stands)."""
    title, parts = texts(html_text)
    short = re.split(r"\s*[(\[（【｜|]|\s[-–—]\s", name or "")[0].strip().lower() or (name or "").lower()
    out, end = [title], -1
    spots = [i for i, x in enumerate(parts) if len(short) > 1 and short in x.lower()][:3] or [0]
    for i in spots:
        if i < end:
            continue
        out += parts[max(0, i - BEFORE, end):i]
        n, end = 0, i
        while end < len(parts) and n < AFTER:
            out.append(parts[end])
            n += len(parts[end])
            end += 1
    return out


def says_taken(html_text, name):
    """The label or phrase with which the animal's own page says that it is not offered (any more), "" when there is none."""
    for x in near_name(html_text, name):
        if RIGHTS.search(x):
            continue
        m = WORD.search(x) or PAST_LABEL.search(x)
        if m and len(x) <= len(m.group(0)) + 14:
            return x
        m = TODAY.search(x[:140])
        if m:
            return " ".join(x[max(0, m.start() - 30):m.end() + 30].split())
        m = DEAD.search(x)  # a page also tells which of the brothers and sisters died: the name must stand just before
        if m and (len(x) <= len(m.group(0)) + 14 or name.lower() in x[max(0, m.start() - len(name) - 8):m.start()].lower()):
            return " ".join(x[max(0, m.start() - 30):m.end() + 30].split())
        if len(x) <= 25 and DEAD_LABEL.match(x):
            return x
    return ""


def to_front_page(link, final):
    """True when an animal's own address led to the site's front page: the site took the animal's page away."""
    a, b = urlparse(link).path.rstrip("/"), urlparse(final).path.rstrip("/")
    return a != b and (b == "" or re.fullmatch(r"/[a-z]{2}(?:[-_][A-Za-z]{2})?", b) is not None)


def read(response, link, name):
    """What an opened page means for the animal: "" = offered, words = not offered (any more), "page gone"."""
    if response.status_code in (404, 410) or (response.status_code == 200 and to_front_page(link, response.url)):
        return "page gone"
    if response.status_code != 200:
        return None
    if "charset" not in (response.headers.get("content-type") or "").lower() and b"utf-8" in response.content[:3000].lower():
        response.encoding = "utf-8"
    return says_taken(response.text, name)


def open_pages(rows, workers=16, seconds=1200):
    """rows: [(key, name, address)]. Opens every page, many sites side by side, the pages of one site one after another
    with the usual pause. Returns {key: "" | words | "page gone" | None when it could not be read}."""
    stop = time.time() + seconds
    sites = {}
    for row in rows:
        sites.setdefault(urlparse(row[2]).netloc, []).append(row)
    out = {}

    def one_site(part):
        f = Fetcher(delay=1.0, timeout=30)
        bad = 0
        for key, name, link in part:
            out[key] = None
            if time.time() > stop or bad >= 8:  # a site that stopped answering is left alone
                continue
            try:
                out[key] = read(f.get(link, retries=1), link, name)
            except PermissionError:  # robots.txt: the site does not want its pages opened by a program
                continue
            except Exception:
                pass
            bad = bad + 1 if out[key] is None else 0

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(one_site, sorted(sites.values(), key=len, reverse=True)))
    return out
