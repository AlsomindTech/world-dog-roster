"""Words with which shelters say that an animal is not offered (any more): adopted, reserved, promised to somebody,
on trial in a new home, recruitment stopped, or dead.

Used by the shared card reader (sources/cardlist.py) and, for every source, by run.py on each animal's name and card
text, so that a source with its own reader is checked with the same words. Only words that say this about the animal
itself are here: "he was found when his owner died" or "looking for someone interested" must not match.
"""
import re

GONE = re.compile(
    # adopted / reserved
    r"\b(reserviert|vermittelt|adoptiert|adopté|adoptée|réservé|réservée|zarezerwowan\w*|adoptowan\w*|"
    r"adoptad[oa]|reservad[oa]|adottat[oa]|prenotat[oa]|gereserveerd|geadopteerd|geplaatst|adopted|reserved)\b|"
    r"\b(foglalt|örökbe\s*fogadták)\b|\bréservée?s\b|\breservée?s?\b|\breservees?\b|[(*]\s*r[ée]serv[ée]e?s?\s*[)*]|"
    r"決定の報告|譲渡決定|里親決定|譲渡済|입양\s*(?:완료|확정|예정)|"
    r"(?:^|[\s【\[(（｜|：:])已(?:被)?(?:認養|領養|送養|出養)(?=$|[\s】\])）｜|！!])|(?:送養|領養|認養)成功|成功(?:送養|領養|認養)|"
    # adoption in progress, promised to somebody
    r"\bon\s*hold\b(?!\s*:?\s*(no|false)\b)|\badopt(?:ion)?\s*pend(?:ing)?\b|\badoption\s+en\s+cours\b|en\s+cours\s+d.\s?adoption|"
    r"en\s+(?:proceso|tr[áa]mites?)\s+de\s+adopci[óo]n|in\s+(?:fase|corso)\s+di\s+adozione|\bw\s+trakcie\s+adopcji\b|\badopcja\s+w\s+toku\b|"
    r"\bunder\s+negotiation\b|\bpå\s+vej\s+til\s+nyt\s+hjem\b|\boptie\s+(?:tot\s+)?\d|\b(?:in|onder)\s+optie\b|"
    r"\b(?:feste|konkrete|ernsthafte)\s+interessent(?:en|in)?\b|\bhat\s+(?:bereits\s+|schon\s+)?(?:einen?\s+)?interessent(?:en|in)?\b|"
    r"\binteressent(?:en|in)?\s+vorhanden\b|\b(?:nicht|keine)\s+(?:anfragen\s+|bewerbungen\s+)?mehr\s+(?:bewerben|anfragen)\b|"
    # on trial in a new home
    r"\bzur\s+probe\b|probewohn\w*|\bute\s+på\s+prov\b|\bpå\s+prøve\b|\bop\s+proef\b|\bproefplaatsing\b|"
    r"トライアル(?:中|予定|決定)|お試し(?:中|予定|飼育中)|お見合い予定|試養中|"
    # the shelter has stopped looking for a home for now
    r"募集(?:を|は)?(?:一旦|一時)?(?:停止|終了|中止)|受付を(?:一旦|一時)?停止|新規のご?希望は受け付けておりません|譲渡希望者あり|"
    r"未開放(?:認養|領養|送養)|(?:暫停|停止)(?:開放)?(?:認養|送養|領養)|不開放(?:認養|送養|領養)|不送養", re.I | re.M)
# an animal that died: words that only mean that, anywhere on the card; or a short label that says only "died"
# (a whole sentence is not used for single words, because "his owner died" is a common reason an animal comes in)
DEAD = re.compile(r"regenbogenbrücke|rainbow\s+bridge|pont\s+de\s+l'arc-en-ciel|tęczow\w*\s+most|虹の橋|永眠|"
                  r"무지개\s*다리|\bR\.\s?I\.\s?P\b|[†✝]", re.I)
DEAD_LABEL = re.compile(r"^\W*(verstorben|gestorben|décédée?|zmarł[ao]?|nie żyje|fallecid[oa]|decedut[oa]|overleden|död|død|"
                        r"elhunyt|deceased|died|passed away|in memoriam|死亡|亡くなりました|사망)\W*$", re.I)


CUT = 100  # card texts kept in the data are cut to this many characters (some sources keep a little more)


def not_offered(name, card=""):
    """True when the animal's name or card says it is taken, promised, on trial, paused or dead.

    A card text of CUT characters or more may be cut in the middle of a sentence ("On Hold :" for "On Hold : No"), so
    words at its very end are not used; the card reader has checked the whole text already."""
    name, card = name or "", card or ""
    if GONE.search(name) or DEAD.search(name):
        return True
    end = len(card) - 12 if len(card) >= CUT else len(card)
    return any(m.end() <= end for rx in (GONE, DEAD) for m in rx.finditer(card))
