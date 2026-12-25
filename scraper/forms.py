"""Shelters whose cards always have the same form and hold nothing but facts: name, number, sex, age, breed, dates, buttons.

The roster shows these facts in their own places. When a whole card fits its shelter's form, the breed (and what else the
form names) is read out of it and the text is left empty: nothing is said twice, and texts that change from day to day
("2 years 5 months 3 days", "has waited 77 days") do not have to be translated again and again. Labels that do say something
("only as a pair", "in a foster home") are written in fixed words that need no translation.
A card that does not fit, because a message stands on it, keeps its text.

In a form "@" is the animal's name. The key is the first part of the shelter's record ids.
"""
import datetime as dt
import re

KG = r"[\d.,]+ ?kg"
AGO = r"(?:\d+ (?:year|month|week|day)s?,? ?(?:and )?)+"

FORMS = {
    "at-tirol": r"@ (?:Hund|Katze|Kleintier)",
    "at-tsa": r"@ (?:(?:Männlich|Weiblich|Unbestimmt|Gemischt) )?(?:\d+ \w+ )?Rasse: (?P<breed>.+?) Kastriert: (?P<neutered>\w+) Tiernr\.: \S+(?: Lerne .+ kennen)?",
    "au-sdch": r"@",
    "be-sanscollier": r"@ (?P<breed>.+?) (?:Mâle|Femelle) - Né\(e\) le [\d/]+(?: En savoir plus)?",
    "be-veeweyde": r"(?:(?P<urgent>SOS)|Senior|(?P<expert>Adoptant expert)| )*@ Race : (?P<breed>.+?) (?:Âge : .+? )?Sexe : (?P<neutered>.+?) (?:Âge : .+? |(?:Née? en|Geboren in) : .+? )?"
                   r"(?:Numéro d'identification : [\d.]+ )?Au refuge depuis : .+? En savoir plus",
    "ca-calgary": r"@ Animal ID: \d+ (?:Age: .+? )?Sex: \w+ Breed: (?P<breed>.*)",
    "ca-mtlspca": r"(?P<foster>En famille d.accueil )?@ (?:Dog|Cat|Rabbit|Small&Furry|Bird|Other)(?: ● [\w ]+){0,4}",
    "ca-ths": r"@ Gender : \w+ Neutered : (?P<neutered>\w*) ?Breed : .+? On Hold : \w*",
    "ch-berner": r"@: (?P<breed>.+?)(?: \((?:(?P<foster>auf Pflegestelle)|[^)]*)\))? Berner Tierzentrum",
    "de-bremen": r"@ (?P<breed>.+?) Kennenlernen",
    "de-hhtsv": r"@ (?:(?:Rasse|Art): (?P<breed>.+?) )?Geschlecht: (?P<neutered>.+?) (?:Farbe|Schulterhöhe|Gewicht|Im Tierheim|Geburtsdatum|Alter|HTV).+",
    "de-karlsruhe": r"@ Steckbrief (?:Tierart (?P<breed>.+?) (?=Geschlecht|Anzahl|Geboren|Abgabegrund|Rasse))?.+? Weiter zur Beschreibung",
    "de-koelnzollstock": r"@ Rasse (?P<breed>.*?) ?Alter .*?Farbe .*?Geschlecht (?P<neutered>.*?) ?Details anzeigen",
    "de-thmuc": r"@ (?:\d+ )?(?P<pair>Vermittlung nur als Paar )?(?:Listenhund )?(?:Hunde|Katzen|Kleintiere|Bauernhoftiere), (?P<breed>.+?) Farben?: .+? "
                r"Geschlecht: .+? Kastriert: (?P<neutered>\w+)(?: Geburtstag: \S+| Geschätztes Alter: .+?)?(?: Größe: [\w ]+)?",
    "dk-dyrenes": r"@ Har ventet på nyt hjem \(dage\) (?P<days>\d+) Internat .+",
    "es-anaa": r"@ (?:.{1,25} )?(?:Male|Female)(?: \| [\d.,]+ kg)?(?: \| Nacido el: [\d/]+)? (?P<breed>[^|]+?) (?:¡Apadríname!|(?:Padrino|Madrina)s?: .+?) Ver más detalles",
    "es-malaga": r"@ (?P<breed>.+?) · (?:Hembra|Macho)",
    "fr-bardot": r"@(?: ?\((?:\d+ (?:ans?|mois|semaines?)|(?P<age>moins d.un an))\))? (?P<breed>.+)",
    "gb-bdh": r"@ (?P<breed>.+?) Age: .+? (?:Male|Female) .+? Centre(?: Find out more)?",
    "gb-manytears": rf"@ (?P<breed>.+?) {AGO}(?:Male|Female) (?:(?P<foster>In Foster).*|Many Tears.*)",
    "gb-uspca": r"@ (?:Age: [\w ]+? )?Sex: \w+",
    "hu-rex": r"@ [\d-]+ (?:hím|nőstény) További részletek",
    "il-spca": r"אני @ שלום! פרטים נוספים עלי",
    "mx-milagros": r"@",
    "nl-utrecht": r"Naam: @ Ras: (?P<breed>.+?) Leeftijd: \w* ?Geslacht: \w* ?Status: \w+",
    "nz-spca": rf"(?P<long>Long-stay resident )?@ (?:Male|Female|Unknown) (?P<breed>.+?) {AGO}old (?P<place>.+)",
    "pl-azyltorun": r"@ Wiek: .+? Poznaj mnie bliżej \w+",
    "pl-krakow": r"@ [\d.]+ (?:Pies|Kot)(?: Dowiedz się więcej)?",
    "pl-paluch": r"(?P<urgent>Do pilnej adopcji )?(?:@(?: – \d+/\d+)?|\d+/\d+)(?: Rasa: (?P<breed>.*?))?(?: Wiek: .+)?",
    "pl-poznan": rf"@ (?:\d+ )?(?:Wiek: .+? )?(?:Waga: {KG})?(?P<urgent> ?Do pilnej adopcji)?",
    "pl-wroclaw": r"(?:Możliwość wirtualnej adopcji )?@ Nr\. ewid\. (?:\S+ )?W schronisku od: [\d.\- ]*(?:r\. )?ZOBACZ",
    "se-hundstallet": r"(?:♥ )?(?:(?P<long>Har suttit länge) |Veckans vovve )?(?:Ev text till bild )?@ (?:Stamtavla )?(?P<neutered>Kastrerad )?(?:Stamtavla )?Ras: (?P<breed>.+?) Ålder: .+? Kön: [\w, ]+? "
                      r"Plats: (?P<place>.+?) Läs mer om .+",
    "us-apa": r"@ APA-A-\d+ Learn More (?:\d+ Years? ?)?(?:\d+ Months? ?)?(?:Male|Female|Unknown) (?P<breed>.+?)(?: (?:(?P<foster>(?:In )?Foster)|TLAC|Tarrytown|Sunset Valley|Transport Hub.*))?",
}
FORMS = {k: re.compile(v, re.I) for k, v in FORMS.items()}

SAY = (("urgent", "緊急"), ("pair", "只能成對領養"), ("expert", "需要有經驗的飼主"), ("foster", "目前在寄養家庭"), ("long", "已等待很久"))
NEUTERED = re.compile(r"^(?:ja|yes|neutered|spayed|kastrerad)$|(?<!nicht )(?<!noch )(?<!un)kastriert|\bcastré|(?<!non )\bstérilisée?", re.I)
NOT_YET = re.compile(r"\bwird\b|\bnoch\b|\bnicht\b|\bnon\b", re.I)
NO_BREED = re.compile(r"(?:otro|otra|other|unknown|unbekannt|inconnue?|onbekend|nieznan\w*|brak danych|-|\?|n/a)", re.I)
TURNED = re.compile(r"^(Shepherd|Retriever|Terrier|Cattle Dog|Spaniel|Hound|Coonhound|Collie|Bulldog|Mastiff|Pointer|Setter|Poodle|Corgi|Schnauzer|Chihuahua|"
                    r"Dachshund|Pinscher|Mountain Dog|Water Dog|Eskimo Dog|Bull ?dog|Sheepdog|Cur|Pit Bull), (.+)$", re.I)


# the common house cat with its colour: "Européen Noir et blanc", "Común Europeo Negro"
HOUSE_CAT = re.compile(r"^(europ[ée]en(?:ne)?|com[uú]n europe[oa]|europe[oa] com[uú]n|europe[oa]|com[uú]n)\b(?! ?(?:x|et|y|croisé\w*|cruce|cruzad[oa]|mix)\b).*", re.I)


def breed_words(text):
    """The breed in plain order: "Shepherd / Retriever, Labrador" -> "Shepherd, Labrador Retriever"; capitals become small letters."""
    text, parts = HOUSE_CAT.sub(r"\1", text.strip()), []
    for part in re.split(r"\s*/\s*", text.strip(" ,·|-–*")):
        note = re.search(r"\s*\([^)]*\)$", part)
        part = part[:note.start()] if note else part  # "Cattle Dog, Australian (Blue Heeler)"
        part = TURNED.sub(r"\2 \1", part)
        if part and not NO_BREED.fullmatch(part) and part not in parts:
            parts.append(part)
    out = ", ".join(parts)
    if re.search(r"\bmix$", out, re.I) and len(parts) == 2 and parts[1].lower() == "mix":
        out = parts[0] + " mix"
    return (out.capitalize() if out.isupper() else out)[:60]


def read(rec, idp, text, today=None):
    """Reads the facts out of a card that fits its shelter's form and empties its text. Returns whether it fits."""
    form = FORMS.get(idp)
    if form is None:
        return False
    t = " ".join(text.replace("\u200b", " ").split())
    name = " ".join((rec.get("name") or "").split())
    i = t.lower().find(name.lower()) if name else -1
    if i >= 0:
        t = t[:i] + "@" + t[i + len(name):]
    m = form.fullmatch(t)
    if not m:
        return False
    got = {k: (v or "").strip() for k, v in m.groupdict().items()}
    if got.get("breed") and not rec.get("breed"):
        rec["breed"] = breed_words(got["breed"])
    if got.get("neutered") and NEUTERED.search(got["neutered"]) and not NOT_YET.search(got["neutered"]) and rec.get("sex") in ("公", "母"):
        rec["sex"] += "（已結紮）"
    if got.get("age") and not rec.get("age"):
        rec["age"] = got["age"]
    if got.get("place"):
        rec["place"] = got["place"][:60]
    if got.get("days") and not rec.get("since"):
        rec["since"] = ((today or dt.date.today()) - dt.timedelta(days=int(got["days"]))).isoformat()
    rec["note"] = "｜".join(zh for k, zh in SAY if got.get(k))
    return True
