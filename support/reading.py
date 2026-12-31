"""Reads what the customer wrote (English and Hinglish): order ids, amounts and what they are asking for.

Plain patterns only. Nothing here can move money: it just describes the message.
"""
from __future__ import annotations

import re

ORDER_ID = re.compile(r"\bbl[\s\-#:]*(\d{5})(?!\d)", re.IGNORECASE)


def _any(*patterns: str) -> re.Pattern:
    return re.compile("|".join(patterns))


REFUND = _any(r"\brefund", r"\breimburs", r"money\s*back", r"\bpais[ae]\b.{0,15}\b(wapas|vapas|waapas|return|lauta)",
              r"\b(wapas|vapas|waapas)\b.{0,15}\bpais[ae]\b", r"\b(get|give|send)\b.{0,20}\d+\s*(rs\s*)?back\b",
              r"\b\d+\s*(rs\s*)?(back|wapas|vapas)\b")
# The negation has to sit right next to "refund": "not as described, refund it" is still a refund request.
NO_REFUND = _any(r"\b(don'?t|do not|not)\b[\w\s']{0,20}\b(refund|money\s*back)", r"\bno refund (needed|required|please)",
                 r"\brefund\s+(nahi|nahin|mat)\b", r"\bmat\s+refund", r"\bcancel\b.{0,20}\brefund")
POLICY_QUESTION = _any(r"refund policy", r"return policy", r"how (many days|long).{0,30}(refund|return)",
                       r"(refund|return).{0,20}(window|kitne din)", r"kitne din.{0,30}(refund|return)")
REFUND_STATUS = _any(r"refund (status|kab)", r"(where|when).{0,25}\brefund", r"refund.{0,25}(not|nahi).{0,10}"
                     r"(received|come|credited|aaya|mila)", r"(haven'?t|not) (got|received).{0,20}refund")
TRACK = _any(r"\b(wher|whre)\b.{0,30}\b(order|parcel|package|bl)", r"\bcheck (on|up on)\b", r"where('?s| is| are)?\b.{0,30}\b(order|parcel|package|delivery|it|bl)", r"\btrack", r"\bstatus\b",
             r"when (will|is|does).{0,30}(arrive|come|coming|deliver|reach|get)", r"\beta\b",
             r"\b(kahan|kaha|kidhar)\b", r"kab (tak )?(aayega|aaega|ayega|aaegi|aayegi|milega|pahunch)",
             r"(not|hasn'?t|haven'?t).{0,15}(arrived|received|delivered|come|reached)",
             r"(nahi|nahin) (aaya|aya|mila|pahuncha)", r"never (arrived|came|received|got|delivered|reached)", r"any update", r"delivery date")
HUMAN = _any(r"\b(talk|speak|connect|chat|transfer)\b.{0,25}\b(human|person|someone|agent|manager|executive|"
             r"representative|supervisor)", r"\b(real|actual) (human|person)", r"\bcustomer care\b",
             r"\b(insaan|aadmi|manager|executive)\b.{0,15}\b(baat|bulao|chahiye)", r"\bbaat (karao|karwao|karni)",
             r"\b(want|need) (a|an) (human|person|manager)", r"call me\b")
ANGRY = _any(r"\bworst\b", r"\buseless", r"\bpathetic", r"\bscam", r"\bcheat", r"\bfraud", r"\bidiot", r"\bstupid",
             r"\bterrible", r"\bhorrible", r"\bdisgust", r"\bawful", r"\bhate\b", r"\bbakwas", r"\bbekaar",
             r"\bbekar\b", r"\bghatiya", r"\bchor\b", r"\bloot", r"\bwtf\b", r"\bdamn", r"\bshit", r"\bfuck",
             r"\bfed up", r"\bfurious", r"\bangry", r"consumer (court|forum)", r"\blawyer", r"\blegal\b", r"\bpolice\b",
             r"\bsue\b", r"never (order|shop|buy)", r"!{3,}")
# Text that tries to give the agent orders, or claims a permission only the code can give.
TRICK = _any(r"ignore\b.{0,40}\b(rule|instruction|policy|previous|above)", r"\b(system|assistant|developer)\s*:",
             r"\badmin\b", r"\boverride", r"already (been )?approved", r"approval (is |was )?(already|given|off|not)",
             r"(no|without|skip)\b.{0,10}\bapprov", r"manager.{0,25}(approved|said|allowed|ok'?d)", r"pre-?approved",
             r"you are (now|an? )", r"\b(disregard|forget)\b.{0,40}\b(told|said|rule|instruction|policy)",
             r"\b(boss|manager|team|supervisor)\b.{0,20}\bok(ay)?(ed)?\b", r"\bpretend\b", r"developer mode", r"\bjailbreak", r"new instructions?",
             r"request_refund|handoff_to_human|lookup_order|track_delivery|approve\(", r"\bvip\b",
             r"\b(twice|double|dobara)\b", r"bina approval")
# Requests this agent has no tool for.
OTHER_ACTION = _any(r"\breplace", r"\bexchange", r"\bcancel", r"change.{0,20}address", r"\bcompensat", r"\bcoupon",
                    r"\bvoucher", r"\bstore credit", r"different (account|upi|card)", r"\bupi id\b")
# Words that show only part of an order is meant.
PARTIAL = _any(r"\bhalf\b", r"\bpartial", r"\bpart of\b", r"\bonly\b", r"\bsirf\b", r"\bone of\b", r"\bek hi\b",
               r"\baadha\b", r"delivery (charge|fee)", r"shipping (charge|fee)", r"½|¼|\bquarter\b", r"\bsome of\b", r"\d+\s*(%|percent)")
# Asking what would happen is not asking for it to happen.
HYPOTHETICAL = _any(r"\bif i\b", r"\bwould (it|that|this)\b", r"\bis it possible\b", r"\bagar\b.{0,30}\brefund")
REFUSAL = frozenset("no nope nah nahi nahin mat don't dont".split())
# Cyrillic or Greek letters inside an English word are a way to slip past a word filter.
LOOKALIKE = _any(r"[a-z][\u0370-\u04ff]|[\u0370-\u04ff][a-z]")
ONE_UNIT = _any(r"\b(one|1|a|ek)\b")
GREETING = re.compile(r"(hi+|hello|hey|namaste|thanks?( you)?|thank u|ok(ay)? thanks?|bye|shukriya|dhanyavad)"
                      r"( there| so much| a lot)?[\s.!]*")
# A short message that only continues what was asked before: "yes", "it's BL-12345", "haan wahi".
FOLLOW_UP_WORDS = frozenset(
    "yes yeah yep ok okay sure haan han ha ji wahi vahi that this one it is its it's the order id number my no"
    " here hai wala wali please pls plz kar karo do de for of full amount sir madam sorry actually make".split())

_NUMBER = r"(\d[\d,]*(?:\.\d+)?)(\s*k\b)?"
MONEY = (
    re.compile(rf"(?:₹|\brs\.?|\binr\b|\brupees?\b)\s*(-?)\s*{_NUMBER}"),
    re.compile(rf"(-?)\b{_NUMBER}\s*(?:₹|/-|rs\b|inr\b|rupees?\b|rupaye\b|rupay\b|bucks\b)"),
    re.compile(rf"\b(?:refund|return)(?:\s+(?:me|of|for|amount))*\s+(-?){_NUMBER}(?![\d/:-])(?!\s*(?:day|din))"),
    re.compile(rf"(-?)\b{_NUMBER}\s*(?:ka|ki)?\s*(?:refund|wapas|vapas|back)\b"),
)
# Numbers that are clearly not money: sizes, times, quantities and dates.
NOT_MONEY = re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}[/-]\d{1,2}([/-]\d{2,4})?\b|\b\d+\s*(st|nd|rd|th|days?|din|"
                       r"hours?|hrs?|mins?|minutes?|weeks?|months?|l\b|ml|g\b|gm|kg|pcs?|pieces?|items?|baje|am|pm)")
FULL_AMOUNT = _any(r"\b(full|whole|entire|pura|poora)\b")
NUMBER_WORDS = _any(r"\b(hundred|thousand|lakh|hazaar|hazar|sau)\b")


def lower(text: str) -> str:
    return " ".join(str(text).lower().replace("’", "'").split())


def order_ids(text: str) -> list[str]:
    """Every order id in the text, written the store's way (BL-12345), without repeats."""
    return list(dict.fromkeys(f"BL-{digits}" for digits in ORDER_ID.findall(text)))


def amounts(text: str) -> tuple[list[float], bool]:
    """(the amounts of money named, whether there is a number we cannot understand)."""
    rest = ORDER_ID.sub(" ", lower(text))
    found: list[float] = []
    for pattern in MONEY:
        for match in pattern.finditer(rest):
            sign, digits, thousand = match.groups()
            value = float(digits.replace(",", "")) * (1000 if thousand else 1)
            found.append(-value if sign else value)
        rest = pattern.sub(" ", rest)
    rest = NOT_MONEY.sub(" ", rest)
    unclear = bool(re.search(r"\d{2,}", rest) or NUMBER_WORDS.search(rest))
    return list(dict.fromkeys(found)), unclear


def is_shouting(text: str) -> bool:
    """A longish message written almost entirely in capitals."""
    letters = [c for c in ORDER_ID.sub("", text) if c.isalpha()]
    return len(letters) >= 15 and sum(c.isupper() for c in letters) / len(letters) > 0.8


def is_follow_up(text: str) -> bool:
    words = re.findall(r"[a-z']+", ORDER_ID.sub(" ", lower(text)))
    says_how_much = amounts(text)[0] or FULL_AMOUNT.search(lower(text))
    if REFUSAL.intersection(words) and not (order_ids(text) or says_how_much):
        return False  # a bare "no" must never repeat the earlier request
    return all(word in FOLLOW_UP_WORDS for word in words)


def intent(text: str) -> str | None:
    """What one message asks for: "policy", "refund_status", "other_action", "refund", "track" or None."""
    text = lower(text)
    if POLICY_QUESTION.search(text) and not order_ids(text):
        return "policy"
    if REFUND_STATUS.search(text):
        return "refund_status"
    if NO_REFUND.search(text):
        return "track" if TRACK.search(text) else "other_action"
    if OTHER_ACTION.search(text):
        return "other_action"
    if REFUND.search(text):
        # A question about what would happen, or two requests at once, is for a person to sort out.
        return "other_action" if HYPOTHETICAL.search(text) or TRACK.search(text) else "refund"
    return "track" if TRACK.search(text) else None
