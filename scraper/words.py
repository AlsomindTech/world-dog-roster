"""Words with which shelters say that an animal is not offered (any more): adopted, reserved, promised to somebody,
on trial in a new home, recruitment stopped, or dead.

Used by the shared card reader (sources/cardlist.py) and, for every source, by run.py on each animal's name and card
text, so that a source with its own reader is checked with the same words. Only words that say this about the animal
itself are here: "he was found when his owner died" or "looking for someone interested" must not match.
"""
import re

# single words: on a card they are a label; inside a sentence they can mean something else ("a little reserved")
SINGLE = (
    r"\b(reserviert|vermittelt|adoptiert|adopté|adoptée|réservé|réservée|zarezerwowan\w*|adoptowan\w*|"
    r"adoptad[oa]|reservad[oa]|adottat[oa]|prenotat[oa]|gereserveerd|geadopteerd|geplaatst|adopted|reserved)\b|"
    r"\b(foglalt|örökbe\s*fogadták)\b|\bréservée?s\b|\breservée?s?\b|\breservees?\b|[(*]\s*r[ée]serv[ée]e?s?\s*[)*]")
# phrases that are also used in an animal's story ("he was adopted once and came back", "we hope that she finds a home")
PAST = (
    r"決定の報告|譲渡決定|里親決定|譲渡済|譲渡予定|(?:里親(?:さん|様|さま)?|家族|ご縁)が?(?:決まりました|決定)|商談中|입양\s*(?:완료|확정|예정|진행\s*중)|"
    r"(?:^|[\s【\[(（｜|：:])已(?:被)?(?:認養|領養|送養|出養)(?=$|[\s】\])）｜|！!])|(?:送養|領養|認養)成功|成功(?:送養|領養|認養)|已有人(?:認養|領養|預約|預定)|"
    r"^\W*re-?homed\b|\b(?:potential|new|forever)\s+home\s+(?:has\s+been\s+)?found\b|"
    # "has found a home / a family"
    r"\b(?:a|à|ai|ont)\s+trouv(?:é|e|er|ée|és|ées)\s+(?:sa|ma|leurs?|une|la)\s+(?:nouvelle\s+|belle\s+)?(?:famille(?!\s+d.accueil)|maison)\b|"
    r"\bfound\s+(?:his|her|their|its|my)\s+(?:new\s+|for?ever\s+|furever\s+)*(?:home|family)\b|(?<!kein\s)\bzuhause\s+gefunden\b|"
    r"\bheeft\s+(?:een|zijn|haar)\s+(?:nieuwe?\s+|warme?\s+|gouden\s+)?(?:thuis|mandje|gezin|familie)\s+gevonden\b|"
    r"\bha\s+encontrado\s+(?:un\s+|su\s+)?(?:hogar|familia)\b|\bya\s+tiene\s+(?:hogar|familia|casa)\b|\bha\s+trovato\s+(?:casa|famiglia)\b|"
    r"\bznalaz[łl]a?\s+(?:już\s+)?(?:nowy\s+|swój\s+|kochający\s+)?dom\b|\bw\s+nowym\s+domu\b|\bhar\s+(?:fundet|fået)\s+(?:et\s+)?(?:nyt\s+)?hjem\b|"
    r"\bhar\s+(?:hittat|fått)\s+(?:ett\s+)?(?:nytt\s+)?hem\b|gazdára\s+talált|(?:家族|お家|おうち|里親(?:さん|様|さま)?)が見つかりました|卒業(?:しました|決定)|"
    r"가족을\s*찾았|입양\s*갔|找到(?:了)?(?:新)?家了|已找到(?:新)?(?:家|主人)|"
    r"\bhas\s+(?:now\s+)?been\s+(?:adopted|re-?homed|reserved)\b|\b(?:wurde|ist)\s+(?:bereits\s+|schon\s+)?(?:vermittelt|reserviert)\s*[!.]|"
    r"\ba\s+été\s+(?:adoptée?|réservée?)\b|\bha\s+sido\s+adoptad[oa]\b|\bè\s+stat[oa]\s+adottat[oa]\b|\bzostał[ao]?\s+(?:już\s+)?adoptowan\w*|"
    # soon to be offered, being adopted (also: "will be discussed w trakcie adopcji", "spay coming soon")
    r"\bcoming\s+soon\b|\bw\s+trakcie\s+adopcji\b|"
    # on trial in a new home
    r"\bzur\s+probe\b|probewohn\w*|\bute\s+på\s+prov\b|\bpå\s+prøve\b|\bop\s+proef\b|\bproefplaatsing\b|"
    r"トライアル(?:中|予定|決定)|お試し(?:中|予定|飼育中)|お見合い予定|試養中")
# phrases about today, wherever they stand
NOW = (
    r"\b(?:in\s+the\s+)?process\s+of\s+being\s+adopted\b|\bpre[- ]?adopted\b|\bpre[- ]?adopt\s+at\b|"
    # adoption in progress, promised to somebody
    r"\bon\s*hold\b(?!\s*:?\s*(no|false)\b)|\badopt(?:ion)?\s*pend(?:ing)?\b|\badoption\s+en\s+cours\b|en\s+cours\s+d.\s?adoption|"
    r"en\s+(?:proceso|tr[áa]mites?)\s+de\s+adopci[óo]n|in\s+(?:fase|corso)\s+di\s+adozione|\badopcja\s+w\s+toku\b|"
    r"\bunder\s+negotiation\b|\bpå\s+vej\s+til\s+nyt\s+hjem\b|\boptie\s+(?:tot\s+)?\d|\b(?:in|onder)\s+optie\b|"
    r"\b(?:feste|konkrete|ernsthafte)\s+interessent(?:en|in)?\b|\bhat\s+(?:bereits\s+|schon\s+)?(?:einen?\s+)?interessent(?:en|in)?\b|"
    r"\binteressent(?:en|in)?\s+vorhanden\b|\b(?:anfrage|bewerbungs?)n?[-\s]*stopp\b|\b(?:voldoende|genoeg)\s+(?:kandidaten|aanvragen|reacties)\b|\bnicht\s+(?:mehr\s+)?bewerben\b|\b(?:nicht|keine)\s+(?:anfragen\s+|bewerbungen\s+)?mehr\s+anfragen\b|"
    r"\bfoster\s+likely\s+to\s+adopt\b|\bapplications?\s+(?:are\s+)?(?:now\s+)?closed\b|"
    # the shelter does not offer it, or has stopped looking for a home for now
    r"募集(?:を|は)?(?:一旦|一時)?(?:停止|終了|中止)|(?:応募|受付)(?:を|は)?(?:一旦|一時)?(?:停止|終了)|新規のご?希望は受け付けておりません|譲渡希望者あり|"
    r"未開放(?:認養|領養|送養)|(?:暫停|停止)(?:開放)?(?:認養|送養|領養)|不開放(?:認養|送養|領養)|不送養|입양\s*불가|"
    r"\bnicht\s+(?:mehr\s+)?(?:frei\s+)?zur\s+vermittlung\b|\bnicht\s+(?:mehr\s+)?(?:zu\s+vermitteln|vermittelbar)\b|\bvermittlungsstopp\b|"
    r"[(\[]\s*en\s+attente\b(?!\s+d.(?:une?\s+)?(?:famille|adoption|foyer))|[(\[]\s*en\s+famille\s*[)\]]|\bbient[oô]t\s+[àa]\s+l.adoption\b|"
    r"(?<!spay\s)(?<!neuter\s)(?<!surgery\s)\bis\s+coming\s+soon\b|\bcoming\s+soon\W{1,5}(?:will\s+be\s+)?available\b|"
    r"\bbald\s+(?:zur\s+vermittlung|vermittelbar)\b|\bbinnenkort\s+(?:ter\s+adoptie|beschikbaar|adopteerbaar)\b|\bwkrótce\s+do\s+adopcji\b|"
    r"\bpróximamente\s+en\s+adopci[óo]n\b|\bprossimamente\s+in\s+adozione\b|(?:まもなく|近日)(?:中に)?募集|"
    r"\bno\s+longer\s+available\b|\bnot\s+(?:yet\s+|currently\s+)?(?:available|ready)\s+for\s+adoption\b|\bnot\s+(?:yet|currently)\s+available\b|"
    r"\b(?:plus|pas\s+encore|pas)\s+(?:disponible|adoptable|à\s+l.adoption)\b|\bnon\s+(?:disponible|adoptable)\b|"
    r"\bnie\s+do\s+adopcji\b|dożywotni\w*\s+(?:dt\b|dom\w*\s+tymczasow)|\bddt\b|"
    r"\bniet\s+(?:meer\s+)?(?:beschikbaar|adopteerbaar|ter\s+adoptie)\b|\bnog\s+niet\s+(?:beschikbaar|adopteerbaar)\b|"
    r"\bno\s+(?:est[áa]\s+)?(?:disponible|adoptable|en\s+adopci[óo]n)\b|\bnon\s+(?:ancora\s+|più\s+)?(?:adottabile|disponibile|in\s+adozione)\b")
TODAY = re.compile(NOW, re.I | re.M)
GONE = re.compile("|".join((SINGLE, PAST, NOW)), re.I | re.M)
# the shelter looks only for people who pay for the animal's care, not for a new home (often because it has one, and only the
# medical costs go on): it goes to the help list
SPONSOR = re.compile(r"\bnur\s+pat(?:\*|:|_)?(?:innen|en)\b|\bfreut\s+sich\s+weiterhin\s+über\s+pat", re.I)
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


def story_note(story, instead=""):
    """The start of an animal's story, for the note. A story also tells the past ("I was adopted in 2009 and came back");
    when its start would be read as "taken", the note is the other text. What a story says about today is judged by TODAY."""
    note = (story or "")[:140]
    return instead if not_offered("", note) else note


# ages that a shelter gives as one word, in the wording of the dog list (species.zh() turns it into this run's wording)
AGE_WORDS = {
    **dict.fromkeys(("baby", "puppy", "kitten", "pup", "welpe", "jungtier", "kätzchen", "bébé", "chiot", "chaton", "szczeniak", "kociak",
                     "cachorro", "cucciolo", "gattino"), "幼犬"),
    **dict.fromkeys(("young", "young adult", "jung", "jeune", "młody", "młoda", "joven", "giovane"), "青年犬"),
    **dict.fromkeys(("adult", "adulte", "erwachsen", "dorosły", "dorosła", "adulto", "adulta"), "成犬"),
    **dict.fromkeys(("senior", "sénior", "mayor", "anziano", "anziana"), "老犬"),
    **dict.fromkeys(("unknown", "unbekannt", "inconnu", "noage", "no age", "不明", "age unknown"), ""),
    **dict.fromkeys(("子犬", "仔犬", "子猫", "仔猫", "幼齢", "幼獣"), "幼犬"),
    **dict.fromkeys(("若齢", "若犬", "若い"), "青年犬"),
    **dict.fromkeys(("成齢", "成犬", "成猫", "成熟", "中齢"), "成犬"),
    **dict.fromkeys(("老齢", "高齢", "老犬", "老猫", "シニア", "シニア犬", "シニア猫", "middle aged to senior"), "老犬"),
    **dict.fromkeys(("middle aged", "middle-aged"), "成犬"),
}


ANIMALS = r"動物|animals?|pets?|tiere?|animaux|animales|animali|zwierząt|dieren|djur|dyr|동물"
KIND = {"dog": r"犬|狗|dogs?|pupp(?:y|ies)|hunde?|chiens?|perros?|cani|psów|psa|honden|hundar|개|강아지",
        "cat": r"猫|貓|cats?|kittens?|katzen?|chats?|gatos?|gatti|kotów|kota|katten|poezen|katter|katte|고양이", "other": r"rabbits?|birds?|kaninchen|kleintiere?|lapins?|konijnen|うさぎ|鳥"}


def says_none(text, species):
    """Whether a list page says in words that it has no such animals now ("現在、譲渡している猫はいません")."""
    a = f"(?:{ANIMALS}|{KIND[species]})"
    now_de = r"(?:derzeit|momentan|zurzeit|zur\s+zeit|aktuell|im\s+moment)"
    return re.search(
        rf"現在[^。]{{0,25}}{a}[はが][^。]{{0,12}}(?:いません|おりません|ありません|ございません)|{a}[はが]現在[^。]{{0,8}}(?:いません|おりません|ありません|ございません)|"
        rf"(?:目前|現在|暫時)[^。]{{0,12}}(?:沒有|没有|無)[^。]{{0,12}}{a}|(?:현재|등록된)[^.]{{0,15}}{a}[^.]{{0,10}}없습니다|"
        rf"\bno\s+{a}\s+(?:are\s+)?(?:currently|at\s+(?:the|this)\s+moment|at\s+present|right\s+now|available|(?:looking\s+)?for\s+adoption)|"
        rf"(?<![\d,.])0\s+results?(?:\(s\))?\s+found\b|\bwe\s+have\s+(?:0|no)\s+{a}\s+available|"
        rf"\bcurrently\s+(?:have\s+)?no\s+{a}\b|\b{now_de}\b[^.]{{0,40}}\bkeine?\s+{a}\b|\bkeine?\s+{a}\s+(?:in\s+der\s+vermittlung|zur\s+vermittlung)|"
        rf"\baucune?\s+{a}\s+(?:n.est|disponible|à\s+l.adoption|pour\s+le\s+moment|actuellement)|\bpas\s+de\s+{a}\s+(?:à\s+l.adoption\s+)?(?:pour\s+le\s+moment|actuellement)|"
        rf"\b(?:momenteel|op\s+dit\s+moment)\b[^.]{{0,30}}\bgeen\s+{a}\b|\bno\s+hay\s+{a}\b[^.]{{0,30}}(?:momento|actualmente|disponibles|adopci[óo]n)|"
        rf"\b(?:al\s+momento|attualmente)\s+(?:non\s+ci\s+sono|nessun)\s+{a}\b|\b(?:obecnie|aktualnie|chwilowo)\b[^.]{{0,30}}\b(?:brak|nie\s+ma|nie\s+mamy)\b[^.]{{0,20}}\b{a}",
        text or "", re.I) is not None
