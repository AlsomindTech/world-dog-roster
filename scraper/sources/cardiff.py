"""UK: Cardiff Dogs Home, Cardiff Council's own home for stray dogs (Wales).

The list shows only names and photos; what is known about a dog stands on its own page ("Hello, I'm Fifi", "I'm a young
adult girl", then its story), so every page is opened. A dog that has been matched is marked "Reserved" on the list.
"""
import re

from bs4 import BeautifulSoup

from scraper import ownpage
from scraper.common import clean, img_url
from scraper.headings import NOT_ANIMAL
from scraper.sources import cardlist
from scraper.translate import breed_rows
from scraper.words import story_note

NAME = "Cardiff Dogs Home（英國 威爾斯卡地夫市）"
URL = "https://www.cardiffdogshome.co.uk/give-a-dog-a-home/dogs-available-for-rehoming/"
COMPLETE = True
EXTRA = {}
OWN_PAGES = False  # they are all opened here
HREF = r"cardiffdogshome\.co\.uk/20\d\d/\d\d/[^/]+/?$"
HELLO = re.compile(r"^(?:hello|hi)\b.{0,6}\b(?:i.?m|i am|we.?re|we are|my name)\b", re.I)
NUMBER = {w: i for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen".split(), 1)}
AGE = re.compile(rf"(?:(approx(?:imately)?\.?|aged?|around|about|just)\s+)?\b(\d{{1,2}}(?:\s*(?:-|–|to|or)\s*\d{{1,2}})?|{'|'.join(NUMBER)})[\s-]*(year|month|week)s?\b(\s*-?\s*(?:old|young|of age))?", re.I)
STAGE = re.compile(r"\b(puppy|young adult|young|middle aged|adult|senior|older|elderly)\b", re.I)
WISH = re.compile(r"^I(?:'m|’m|\s)\s*(?:am |need|prefer|would|may|do|don.?t|can|not)", re.I)  # "I need an active home, ...": what a home must have
PLAIN = re.compile(r"\b(cane corso|chow|staff(?:y|ie)|lurcher|whippet|greyhound|labrador|husky|malinois|dachshund|spaniel|collie|beagle|rottweiler|poodle|pomeranian|chihuahua|terrier|corgi|mastiff|bulldog)\b")
MONTH = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}


def breed_in(text):
    """The first breed of the table that a story names, with " cross" when the story says so."""
    words = re.findall(r"[A-Za-z][A-Za-z'’-]*", text)
    for i in range(len(words)):
        if not (words[i][0].isupper() or (i and words[i - 1].lower() == "old")):
            continue
        for n in (4, 3, 2, 1):
            name = " ".join(words[i:i + n])
            rows = breed_rows(name)[0]
            if rows and rows[0][1] != "Mixed breed" and i + n <= len(words):
                return name + (" cross" if i + n < len(words) and re.fullmatch(r"cross|x|mix|crossbreed", words[i + n], re.I) else "")
    said = PLAIN.search(text[:160])  # "our beautiful chow Miss Red": written without a capital
    return said.group(1).title() if said else ""


def details(html_text, base, rec):
    """The facts of a dog's own page, written into rec; False when the page is not a dog's page (the site's news look the same)."""
    soup = BeautifulSoup(html_text, "lxml")
    meta = soup.find("meta", attrs={"property": "og:image"})
    for x in soup(["script", "style", "noscript", "nav", "form", "footer"]):
        x.decompose()
    texts = [clean(x) for x in soup.stripped_strings]
    start = next((i for i, x in enumerate(texts) if HELLO.search(x)), None)
    if start is None:
        return False
    before, texts = texts[max(0, start - 2):start], texts[start:]
    said = " ".join(texts)[:1500]
    line = next((x for x in texts[:15] if re.search(r"\b(?:girl|boy)s?\b", x, re.I)), "")
    sex = re.search(r"\b(?:(girls?|females?)|(boys?|males?))\b", line or said, re.I)
    rec["sex"] = "未標示" if not sex else "母" if sex.group(1) else "公"
    story = next((x for x in texts[1:] if len(x) > 60 and not WISH.match(x)), "")
    tale = " ".join(x for x in texts[1:] if len(x) > 40 and not WISH.match(x))[:400]
    size = next((m.group(1).lower() for x in texts[1:8] if (m := re.match(r"(small|medium|large)\b.{0,12}\bsized$", x, re.I))), "")
    if size:
        rec["size"] = size[0].upper()
    # "3-year-old", "approximately 13 years young"; not "at the centre for 12 months"
    age, stage = next((m for m in AGE.finditer(tale) if m.group(1) or m.group(4)), None), STAGE.search(line)
    if age:
        rec["age"] = f"{NUMBER.get(age.group(2).lower(), age.group(2))} {age.group(3).lower()}s"
    elif stage:
        rec["age"] = {"older": "senior", "elderly": "senior", "middle aged": "adult"}.get(stage.group(1).lower(), stage.group(1).lower())
    rec["breed"] = breed_in(tale)
    rec["note"] = story_note(story)
    day = re.search(rf"\b({'|'.join(MONTH)})[a-z]*\.?\s+(\d{{1,2}})\b", " ".join(before), re.I)  # the day the page was put up
    year = re.search(r"/(20\d\d)/(\d\d)/", rec["link"])
    if day and year and MONTH[day.group(1).lower()] == int(year.group(2)):
        rec["since"] = f"{year.group(1)}-{year.group(2)}-{int(day.group(2)):02d}"
    photos = [x for x in (img_url(i, base) for i in soup.find_all("img")) if "/wp-content/uploads/" in x and re.search(r"\.(?:jpe?g|webp)(?:\?|$)", x, re.I)
              and not NOT_ANIMAL.search(x.split("?")[0])]
    rec["photo"] = (photos + ([meta["content"]] if meta is not None and meta.get("content") else []) + [rec.get("photo") or ""])[0]
    return True


def keep(card):
    """A dog that has been matched with somebody: "Reserved" stands on its card, as a word or as the name of a picture laid over it."""
    return not re.search(r"reserved|re-?homed", str(card.get("node") or ""), re.I)


def fetch(f):
    recs, pages = cardlist.read_pages(f, URL, HREF, cc="GB", org="Cardiff Dogs Home (Cardiff Council)", place="Cardiff, Wales", idp="gb-cardiff", keep=keep, all_dogs=True)
    out, other, unread = [], 0, 0
    for r in recs:
        try:
            g = f.get(r["link"], timeout=60)
        except PermissionError:
            raise
        except Exception:
            unread += 1
            continue
        if ownpage.read(g, r["link"], r["name"]) != "" or not details(g.text, g.url, r):
            other += 1
            continue
        if r["name"].islower():
            r["name"] = r["name"].title()
        out.append(r)
    EXTRA.update(pages=pages, cards=len(recs), not_a_dog_or_taken=other, not_read=unread)
    if recs and unread > len(recs) * 0.25:
        raise RuntimeError(f"{unread} of {len(recs)} dogs' pages could not be read")
    if not out:
        raise RuntimeError("no dogs parsed")
    return out
