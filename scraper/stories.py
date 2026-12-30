"""What an English text about an animal says of its age, sex and breed: for shelters that write a story in place of a table."""
import re

from scraper.translate import breed_rows

NUMBER = {w: i for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen".split(), 1)}
AGE = re.compile(rf"(?:(?P<before>approx(?:imately)?\.?|aged?|around|about|est(?:imated)?\.?|roughly|just)\s*:?\s*)?"
                 rf"\b(?P<n>\d{{1,2}}(?:\.\d)?(?:\s*(?:-|–|to|or)\s*\d{{1,2}})?|{'|'.join(NUMBER)})(?P<half>[\s-]and[\s-]a[\s-]half)?[\s-]*"
                 r"(?P<unit>year|yr|y/?o\b|month|mth|week|wk)s?\b(?P<after>\s*-?\s*(?:old|young|of age))?", re.I)
NOT_AN_AGE = re.compile(r"\b(?:for|from|over|under|until|in|every|the last|the past)\s*$", re.I)  # "at the centre for 12 months", "desexing from 4 months old"
# breeds that are also written without a capital; words that can mean something else (pointer, setter, hound) are not here
PLAIN = re.compile(r"\b(cane corso|cattle dog|chow|staff(?:y|ie)|lurcher|whippet|greyhound|labrador|husky|malinois|dachshund|spaniel|collie|beagle|kelpie|rottweiler|poodle|pomeranian|"
                   r"chihuahua|terrier|corgi|mastiff|bulldog)\b")
SHE, HE = r"\b(?:female|girl|lady|mumma?|mama)\b", r"\b(?:male|boy|gentleman|gent|lad|fella)\b"


def age_in(text):
    """The age that a sentence gives: "a 3-year-old", "approx. 18 months of age" -> "18 months"; "at the centre for 12 months" is none."""
    for m in AGE.finditer(text):
        unit = m.group("unit").lower().replace("/", "")
        if NOT_AN_AGE.search(text[:m.start()]) or not (m.group("before") or m.group("after") or unit == "yo"):
            continue
        n = NUMBER.get(m.group("n").lower(), m.group("n"))
        if m.group("half") and str(n).isdigit():
            n = f"{n}.5"
        return f"{n} " + {"y": "years", "m": "months", "w": "weeks"}[unit[0]]
    return ""


def sex_in(text):
    """公 or 母 from the first word that says it (girl, boy ...), else from she / he where only one of them is used."""
    m = re.search(rf"(?P<she>{SHE})|(?P<he>{HE})", text, re.I)
    if m:
        return "母" if m.group("she") else "公"
    she, he = len(re.findall(r"\b(?:she|her)\b", text, re.I)), len(re.findall(r"\b(?:he|his|him)\b", text, re.I))
    return "母" if she and not he else "公" if he and not she else "未標示"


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
