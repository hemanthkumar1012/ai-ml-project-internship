"""Constrained bilingual extraction with a local classifier and optional chat model."""

import re
from typing import Literal

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel, ConfigDict, Field
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB

from backend.config import SLOTS
from backend.llm import MODEL, ask, chat_model


class Details(BaseModel):
    model_config = ConfigDict(extra="forbid")
    intent: Literal["visit", "away", "urgent", "question", "stop", "unclear"]
    problem: str | None
    landmark: str | None
    slot: Literal["09:00", "11:00", "14:00", "16:00"] | None
    certainty: float = Field(ge=0, le=1)
    urgent: bool
    question: str | None
    do_not_call: bool


training = {
    "visit": [
        "fridge not cooling near bank 9 am",
        "washer leaks at school 11 am",
        "AC noisy near park 2 pm",
        "फ्रिज खराब है मंदिर के पास सुबह",
        "fan broken market",
    ],
    "question": ["what is the price", "what are your hours", "कितना शुल्क है"],
    "away": ["I will be away", "I am unavailable", "कल नहीं आना"],
    "stop": ["remove my number", "unsubscribe me", "दोबारा मत करना"],
    "urgent": ["there is a fire", "electric shock", "आग लगी है"],
    "unclear": ["I am unsure", "later perhaps", "पता नहीं"],
}
features = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
classifier = MultinomialNB(alpha=0.15).fit(
    features.fit_transform([x for group in training.values() for x in group]),
    [label for label, group in training.items() for _ in group],
)


DANGER = (
    r"\bburning\b|\bsmok(?:e|ing)\b|\bspark(?:s|ing)?\b|on fire|electric shock|"
    r"जलने|जल रहा|धुआ|धुँआ|चिंगारी|आग लगी|करंट|jalne|jal raha|dhua"
)
STOP = (
    r"\b(?:do not|don['’]?t|never|stop|quit|no more)\s+(?:ever\s+)?"
    r"(?:call|ring|phone|phon|contact)(?:s|ing)?\b|unsubscribe|remove my number|"
    r"(?:take|remove) me (?:off|from) (?:your |the )?(?:call|contact|phone|mailing) list|"
    r"(?:कॉल|फोन|फ़ोन)\s+(?:मत|नहीं|न करें|न करना)|"
    r"(?:call|phone|ring)\s+(?:mat|nahi)|(?:mat|न करें)\s+(?:call|phone)"
)
AWAY = (
    r"(?:won['’]?t|cannot|can['’]?t|will not)(?: be able to)? be (?:at )?home|"
    r"not be (?:at )?home|won['’]?t be (?:at )?home|not at home|will be (?:away|out)|"
    r"i am unavailable|घर (?:पर|पे) नहीं|ghar (?:par|pe) nahi"
)
UNCLEAR = r"\bif\b|might|maybe|perhaps|sometime|शायद|pata nahi|or later|after lunch|not sure"
QUESTION = (
    r"\?|how much|what time|कितन|कब|क्या समय|kitna|kab aate|"
    r"\b(?:price|charge|fee|hours|cost|refund|warranty|discount)\b|शुल्क|कीमत"
)


def flag(pattern, text):
    return bool(re.search(pattern, text, re.IGNORECASE))


def temporary_request(text):
    """Keep restricted calling hours separate from permanent opt-outs."""
    if not flag(STOP, text) or flag(
        r"never|unsubscribe|remove my number|ever again|anymore|कभी भी", text
    ):
        return False
    return flag(
        r"\b(before|after|until|till|today|tonight|now|during|pehle|baad|abhi|aaj)\b|"
        r"पहले|बाद|आज|अभी|फिलहाल|सुबह|शाम|रात",
        text,
    )


def has_hazard(text):
    # Strip only explicitly denied symptoms, never the rest of a clause.
    symptom = r"(?:burning (?:smell|odou?r)|smoke|sparks?|fire|electric shock)"
    text = re.sub(
        rf"\b(?:no(?: sign of)?|without|not any) {symptom}(?: or {symptom})*\b",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"(?:जलने की (?:गंध|बू)|धुआ[ंँ]?|धुँआ|चिंगारी|jalne ki (?:smell|boo)|dhua|smoke|sparks?)"
        r"\s+(?:नहीं|नही|nahi|nahin)",
        "",
        text,
        flags=re.IGNORECASE,
    )
    return flag(DANGER, text)


def split_question(text):
    """Separate a factual question from a visit. Keep time proposals in the visit."""
    parts = re.split(
        r"(?<=[.!?।;])\s+|,\s+(?=how much|what is|कितन)", text, flags=re.IGNORECASE
    )
    visit, questions = [], []
    for part in parts:
        proposal = flag(
            r"how about|would .+ work|can you come|could you come|reschedule|क्या .+ आ सकते", part
        )
        factual = flag(QUESTION, part.replace("?", ""))
        if factual or ("?" in part and not (proposal and flag(r"\d", part))):
            questions.append(part)
        else:
            visit.append(part)
    return " ".join(visit), " ".join(questions) or None


# Read an entire clock expression before checking whether it is a valid slot.
CLOCK = re.compile(
    r"(?<![\w:])(?P<hour>\d{1,2}|nine|eleven|two|four|नौ|ग्यारह|दो|चार)"
    r"(?::(?P<minute>\d\d))?\s*(?P<period>a\.?m\.?|p\.?m\.?|बजे|baje)?(?![\w:])",
    re.IGNORECASE,
)
HOURS = {"nine": 9, "eleven": 11, "two": 2, "four": 4, "नौ": 9, "ग्यारह": 11, "दो": 2, "चार": 4}


def time_field(text):
    morning = r"morning|सुबह|subah"
    afternoon = r"afternoon|evening|शाम|दोपहर|shaam|dopahar"
    night = r"रात|night|raat"
    daypart = rf"(?:{morning}|{afternoon}|{night})"
    times = [
        m
        for m in CLOCK.finditer(text)
        if m["period"] or m["minute"] or flag(daypart, text[m.end() :])
    ]
    if len(times) != 1:
        return text, None
    m = times[0]
    prefix = text[: m.start()].strip()
    h = m["hour"].lower()
    hour = int(h) if h.isdigit() else HOURS[h]
    period = (m["period"] or "").lower().replace(".", "")
    context = prefix + " " + text[m.end() :]
    am, pm = flag(morning, context), flag(afternoon, context)
    if (
        flag(night, context)
        or (am and pm)
        or (am and period == "pm")
        or (pm and period == "am")
    ):
        return prefix, None
    if period in ("am", "pm") and hour > 12:
        return prefix, None
    if am and hour >= 12:
        return prefix, None
    inferred_pm = not am and period in ("बजे", "baje") and hour in (2, 4)
    if hour < 12 and (pm or period == "pm" or inferred_pm):
        hour += 12
    slot = f"{hour:02}:{int(m['minute'] or 0):02}"
    return prefix, slot if slot in SLOTS else None


def fields(prefix):
    # Remove scheduling language only at the end, preserving names such as City Mall.
    clean = re.sub(
        r"(?:[\s.,।]+(?:how about|would|can you|could you|to|please|come|tomorrow|at|around|कल|सुबह|दोपहर|शाम|"
        r"subah|kal|shaam|dopahar))+$",
        "",
        prefix.strip(" ,."),
        flags=re.IGNORECASE,
    )
    clean = re.sub(r"\s+(?:के पास|ke paas)$", "", clean, flags=re.IGNORECASE)
    chunks = re.split(
        r"\s*[,;।]\s*|[. ]+(?:i live |i am |i'm |my house is )?"
        r"(?:near|next to|opposite|beside|by|landmark:?)\s+",
        clean,
        flags=re.IGNORECASE,
    )
    if len(chunks) == 1:
        # Hindi and Hinglish often put the landmark after a complete statement.
        chunks = re.split(r"(?<= है)\s+|(?<= हैं)\s+|(?<= hai)\s+", clean, maxsplit=1)
    issue = chunks[0].strip(" .") or None
    place = None
    if len(chunks) == 2:
        place = (
            re.sub(
                r"^(?:near|opposite|beside|landmark:?)\s+", "", chunks[1], flags=re.IGNORECASE
            ).strip(" .")
            or None
        )
    return issue, place


def parse_local(prompt):
    text = prompt.messages[-1].content.strip()
    prefix, slot = time_field(text)
    problem, landmark = fields(prefix)
    kind = str(classifier.predict(features.transform([text]))[0])
    if not text or flag(UNCLEAR, text):
        kind = "unclear"
    elif problem and slot and landmark:
        kind = "visit"
    elif kind in ("stop", "away", "urgent", "question"):
        # Low-evidence intent guesses must never change consent or release a booking.
        kind = "unclear"
    return Details(
        intent=kind,
        problem=problem,
        landmark=landmark,
        slot=slot,
        certainty=0.95 if slot and landmark else 0.55,
        urgent=False,
        question=text if kind == "question" else None,
        do_not_call=False,
    ).model_dump_json()


parser = PydanticOutputParser(pydantic_object=Details)
prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            (
                "Extract a repair visit from English, Hindi or Hinglish. Missing fields must be null. "
                "Respect opt-outs, danger, retractions and uncertain times. Never guess. {schema} "
                "Copy problem and landmark word for word from the reply. Do not translate them. "
                "Set urgent=false for routine appliance faults. Only immediate physical hazards like smoke, "
                "shock or burning are urgent. Set do_not_call=false unless explicitly asked to stop calls. "
                "Example: AC noisy, near School, 11 am => visit, AC noisy, School, 11:00, 0.95, false, null, false. "
                "Return JSON only."
            ),
        ),
        ("human", "{reply}"),
    ]
).partial(schema=parser.get_format_instructions())
local = prompt | RunnableLambda(parse_local, name="IntentAndFields") | parser
chat = chat_model()
remote = prompt | chat.with_structured_output(Details) if chat else None


def grounded_visit(proposed, parsed, text):
    """Only accept a suggested booking when its details appear in the reply."""
    return (
        proposed.intent == "visit"
        and proposed.slot == parsed.slot
        and not proposed.do_not_call
        and all(
            value and value.casefold() in text.casefold()
            for value in (proposed.problem, proposed.landmark)
        )
    )


def extract(text):
    text = " ".join(text.split())
    visit, question = split_question(text)
    local_data = local.invoke({"reply": visit or text})
    details, source = local_data, "local"
    hold = temporary_request(text)
    danger, stop = has_hazard(text), flag(STOP, text) and not hold
    away = flag(AWAY, text)
    # A correction can reverse a previous withdrawal. Never free a disputed slot.
    reversal = away and flag(
        r"(?:actually|but|however|now|instead)[, ]+(?:i )?(?:can|will|i['’]ll) be (?:at )?home",
        text,
    )
    uncertain = (
        not text
        or reversal
        or hold
        or flag(UNCLEAR, text)
        or (not danger and flag(DANGER, text))
    )
    if remote is not None and text:
        # The model reads every reply. Fixed rules keep the final word on safety and consent.
        proposed = ask(remote, {"reply": text})
        source = MODEL if proposed else "local fallback"
        settled = danger or stop or away or question or uncertain
        if proposed and (proposed.urgent or proposed.intent == "urgent"):
            details = proposed
        elif proposed and not settled:
            if grounded_visit(proposed, local_data, text):
                details = proposed
            else:
                details = local_data.model_copy(update={"intent": "unclear", "certainty": 0.25})
    details.do_not_call = stop
    details.urgent = danger or details.urgent or details.intent == "urgent"
    if details.urgent:
        details.intent, details.problem = "urgent", text
    elif stop:
        details.intent = "stop"
    elif question and not visit:
        details.intent = "question"
    elif uncertain:
        details.intent, details.slot, details.certainty = "unclear", None, 0.25
    elif away:
        details.intent = "away"
    elif question and details.intent != "visit":
        details.intent = "unclear"
    details.question = question if details.intent in ("visit", "question", "unclear") else None
    if details.intent in ("stop", "question", "away"):
        details.problem = details.landmark = details.slot = None
    if danger or stop or details.intent in ("question", "away"):
        details.certainty = 0.99
    return details.model_dump(), source
