"""Constrained bilingual extraction with a local classifier and optional chat model."""
import os
import re
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict
from sklearn.naive_bayes import MultinomialNB
from sklearn.feature_extraction.text import TfidfVectorizer
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.runnables import RunnableLambda
from config import SLOTS


class Details(BaseModel):
    model_config = ConfigDict(extra="forbid")
    intent: Literal["visit","away","urgent","question","stop","unclear"]
    problem: str | None
    landmark: str | None
    slot: Literal["09:00","11:00","14:00","16:00"] | None
    certainty: float = Field(ge=0,le=1)
    urgent: bool
    question: str | None
    do_not_call: bool


training = {
    "visit": ["fridge not cooling near bank 9 am", "washer leaks at school 11 am",
              "AC noisy near park 2 pm", "फ्रिज खराब है मंदिर के पास सुबह", "fan broken market"],
    "question": ["what is the price", "what are your hours", "कितना शुल्क है"],
    "away": ["I will be away", "I am unavailable", "कल नहीं आना"],
    "stop": ["remove my number", "unsubscribe me", "दोबारा मत करना"],
    "urgent": ["there is a fire", "electric shock", "आग लगी है"],
    "unclear": ["I am unsure", "later perhaps", "पता नहीं"]}
features = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
classifier = MultinomialNB(alpha=.15).fit(
    features.fit_transform([x for group in training.values() for x in group]),
    [label for label, group in training.items() for _ in group])


DANGER = (r"\bburning\b|\bsmok(?:e|ing)\b|\bspark(?:s|ing)?\b|on fire|electric shock|"
          r"जलने|जल रहा|धुआ|धुँआ|चिंगारी|आग लगी|करंट|jalne|jal raha|dhua")
STOP = (r"\b(?:do not|don['’]?t|never|stop|quit|no more)\s+(?:ever\s+)?"
        r"(?:call|ring|phone|phon|contact)(?:s|ing)?\b|unsubscribe|remove my number|"
        r"(?:take|remove) me (?:off|from) (?:your |the )?(?:call|contact|phone|mailing) list|"
        r"(?:कॉल|फोन|फ़ोन)\s+(?:मत|नहीं|न करें|न करना)|"
        r"(?:call|phone|ring)\s+(?:mat|nahi)|(?:mat|न करें)\s+(?:call|phone)")
AWAY = (r"not be (?:at )?home|won['’]?t be (?:at )?home|not at home|will be (?:away|out)|"
        r"i am unavailable|घर (?:पर|पे) नहीं|ghar (?:par|pe) nahi")
UNCLEAR = r"maybe|perhaps|sometime|शायद|pata nahi|or later|after lunch|not sure"
QUESTION = (r"\?|how much|what time|कितन|कब|क्या समय|kitna|kab aate|"
            r"\b(?:price|charge|fee|hours|cost|refund|warranty|discount)\b|शुल्क|कीमत")


def flag(pattern, text):
    return bool(re.search(pattern, text, re.I))


# Read an entire clock expression before checking whether it is a valid slot.
CLOCK = re.compile(
    r"(?<![\d:])(?P<hour>\d{1,2}|nine|eleven|two|four|नौ|ग्यारह|दो|चार)"
    r"(?::(?P<minute>\d\d))?\s*(?P<period>a\.?m\.?|p\.?m\.?|बजे|baje)?(?![\w:])", re.I)
HOURS = {"nine":9, "eleven":11, "two":2, "four":4, "नौ":9, "ग्यारह":11, "दो":2, "चार":4}


def time_field(text):
    times = [m for m in CLOCK.finditer(text) if m["period"] or m["minute"]]
    if len(times) != 1:
        return text, None
    m = times[0]
    prefix = text[:m.start()].strip()
    h = m["hour"].lower()
    hour = int(h) if h.isdigit() else HOURS[h]
    period = (m["period"] or "").lower().replace(".", "")
    if period in ("बजे", "baje"):
        if flag(r"रात|night|raat", prefix):
            return prefix, None
        period = "pm" if hour in (2,4) else "am"
    if period == "pm" and hour <= 12:
        hour += 12
    slot = f"{hour:02}:{m['minute'] or '00'}"
    if period == "am" and hour > 12:
        return prefix, None
    return prefix, slot if slot in SLOTS else None


def fields(prefix):
    # Remove scheduling language only at the end, preserving names such as City Mall.
    clean = re.sub(r"(?:[\s.,।]+(?:please|come|tomorrow|at|around|कल|सुबह|दोपहर|शाम|"
                   r"subah|kal|shaam|dopahar))+$", "", prefix.strip(" ,."), flags=re.I)
    clean = re.sub(r"\s+(?:के पास|ke paas)$", "", clean, flags=re.I)
    chunks = re.split(r"\s*[,;।]\s*|[. ]+(?:i live |i am |i'm |my house is )?"
                      r"(?:near|next to|opposite|beside|by|landmark:?)\s+", clean, flags=re.I)
    if len(chunks) == 1:
        # Hindi and Hinglish often put the landmark after a complete statement.
        chunks = re.split(r"(?<= है)\s+|(?<= हैं)\s+|(?<= hai)\s+", clean, maxsplit=1)
    issue = chunks[0].strip(" .") or None
    place = None
    if len(chunks) == 2:
        place = re.sub(r"^(?:near|opposite|beside|landmark:?)\s+", "",
                       chunks[1], flags=re.I).strip(" .") or None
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
    elif kind in ("stop", "away", "urgent"):
        # Low-evidence intent guesses must never change consent or release a booking.
        kind = "unclear"
    return Details(intent=kind, problem=problem, landmark=landmark, slot=slot,
                   certainty=.95 if slot and landmark else .55, urgent=False,
                   question=text if kind=="question" else None, do_not_call=False).model_dump_json()

parser = PydanticOutputParser(pydantic_object=Details)
prompt = ChatPromptTemplate.from_messages([
    ("system","Extract a repair visit from English, Hindi or Hinglish. Missing fields must be null. "
     "Respect opt-outs, danger, retractions and uncertain times. Never guess. {schema} "
     "Set urgent=false for routine appliance faults. Only immediate physical hazards like smoke, "
     "shock or burning are urgent. Set do_not_call=false unless explicitly asked to stop calls. "
     "Example: AC noisy, near School, 11 am => visit, AC noisy, School, 11:00, 0.95, false, null, false. "
     "Return JSON only."),
    ("human","{reply}")]).partial(schema=parser.get_format_instructions())
local = prompt | RunnableLambda(parse_local,name="IntentAndFields") | parser
model_name = os.getenv("VISIT_MODEL","local")
remote = None
if model_name!="local":
    from langchain_openai import ChatOpenAI
    remote = prompt | ChatOpenAI(model=model_name,temperature=0,timeout=25,max_retries=0) | parser



def extract(text):
    text = " ".join(text.split())
    local_data = local.invoke({"reply": text})
    d, source = local_data, "local"
    danger, stop = flag(DANGER,text), flag(STOP,text)
    away, question = flag(AWAY,text), flag(QUESTION,text)
    uncertain = not text or flag(UNCLEAR,text)
    if remote is not None and not (danger or stop or away or question or uncertain):
        try:
            proposed = remote.invoke({"reply":text})
            # An unsupported guess must not create a booking or a consent change.
            if proposed.urgent or proposed.intent=="urgent":
                d = proposed
            elif (proposed.intent == "visit" and proposed.slot == local_data.slot
                  and not proposed.do_not_call and all(
                      value and value.casefold() in text.casefold()
                      for value in (proposed.problem, proposed.landmark))):
                d = proposed
            else:
                d = local_data.model_copy(update={"intent":"unclear","certainty":.25})
            source = model_name
        except Exception:
            source = "local fallback"
    d.do_not_call = stop
    d.urgent = danger or d.urgent or d.intent=="urgent"
    if d.urgent:
        d.intent, d.problem = "urgent", text
    elif stop:
        d.intent = "stop"
    elif question or d.intent=="question":
        d.intent = "question"
    elif uncertain:
        d.intent, d.slot, d.certainty = "unclear", None, .25
    elif away:
        d.intent = "away"
    d.question = text if d.intent=="question" else None
    if d.intent in ("stop","question","away"):
        d.problem = d.landmark = d.slot = None
    if danger or stop or d.intent in ("question","away"):
        d.certainty = .99
    return d.model_dump(),source
