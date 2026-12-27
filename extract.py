"""Constrained bilingual extraction with a local classifier and optional chat model."""
import os
import json
import re
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict
from sklearn.naive_bayes import MultinomialNB
from sklearn.feature_extraction.text import TfidfVectorizer
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.runnables import RunnableLambda
from config import ROOT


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

DANGER = r"burning|smoke|spark|on fire|electric shock|जलने|जल रहा|धुआ|धुँआ|चिंगारी|आग लगी|करंट|jalne|jal raha|dhua"
STOP = r"do not call|don't call|don’t call|stop calling|never call|remove my number|कॉल मत|फोन मत|कॉल न करें|call mat|phone mat"
AWAY = r"not be home|won't be home|not at home|घर पर नहीं|घर पे नहीं|ghar par nahi|ghar pe nahi"
UNCLEAR = r"maybe|perhaps|sometime|शायद|pata nahi"
QUESTION = r"\?|how much|what time|कितन|कब|क्या समय|kitna|kab aate"


def flag(pattern,text):
    return bool(re.search(pattern,text,re.I))


def parse_local(prompt):
    text = prompt.messages[-1].content.strip()
    kind = str(classifier.predict(features.transform([text]))[0])
    times = []
    for hour, suffix, value in [(9,"am","09:00"),(11,"am","11:00"),(2,"pm","14:00"),(4,"pm","16:00")]:
        pattern = rf"(?<!\d)(?:0?{hour}(:00)?\s*(?:{suffix}\b|बजे|baje)|{value}(?!\d))"
        times.extend((m.start(),value) for m in re.finditer(pattern,text,re.I))
    slot = times[0][1] if len(times)==1 else None
    prefix = text[:min(times)[0]] if times else text
    prefix = re.sub(r"\s+(at|सुबह|दोपहर|शाम)\s*$","",prefix,flags=re.I)
    parts = [x.strip(" .") for x in re.split(r"[,;।]|\s+near\s+",prefix,flags=re.I) if x.strip()]
    landmark = re.sub(r"^near\s+| के पास$","",parts[1],flags=re.I) if len(parts)>1 else None
    if flag(UNCLEAR,text) or not text or len(times)>1:
        kind="unclear"
    elif slot and landmark:
        kind="visit"
    elif kind in ("stop","away") and not flag(STOP+"|"+AWAY+"|unsubscribe|unavailable|will be away|दोबारा मत",text):
        kind="unclear"
    problem = parts[0] if parts and kind in ("visit","urgent") else None
    return json.dumps(dict(intent=kind,problem=problem,landmark=landmark,slot=slot,
                     certainty=.95 if slot and landmark else .55,urgent=kind=="urgent",
                     question=text if kind=="question" else None,do_not_call=kind=="stop"))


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
    d = local.invoke({"reply":text})
    source = "local"
    danger, stop = flag(DANGER,text), flag(STOP,text)
    if remote is not None and not (danger or stop):
        try:
            d = remote.invoke({"reply":text})
            source = model_name
        except Exception:
            source = "local fallback"
    d.urgent |= danger
    d.do_not_call |= stop
    if d.urgent or d.intent=="urgent":
        d.intent,d.urgent = "urgent",True
    elif d.do_not_call or d.intent=="stop":
        d.intent,d.do_not_call = "stop",True
    elif flag(AWAY,text):
        d.intent="away"
    elif flag(QUESTION,text):
        d.intent,d.question="question",text
    elif flag(UNCLEAR,text) or not text:
        d.intent,d.slot,d.certainty="unclear",None,.25
    if d.intent in ("stop","question","away"):
        d.problem=d.landmark=d.slot=None
    if d.intent=="urgent":
        d.problem=text
    if danger or stop or flag(AWAY,text) or flag(QUESTION,text):
        d.certainty=.99
    return d.model_dump(),source
