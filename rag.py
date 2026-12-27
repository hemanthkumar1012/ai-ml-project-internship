"""Retrieve a bilingual policy and generate only from its approved answer field."""
import json
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda
from config import ROOT

faq = json.loads((ROOT/"faq.json").read_text(encoding="utf8"))
examples = [(q,row) for row in faq for q in row["questions"]]
vectorizer = TfidfVectorizer(analyzer="char_wb",ngram_range=(2,4))
index = vectorizer.fit_transform([q for q,_ in examples])
topics = {"P1":r"inspection|visit fee|visit charge|visit ka|जांच|जाँच|विजिट",
          "P2":r"cancel|रद्द|कैंसल","H1":r"hours|slots|time|बजे|समय|स्लॉट|baje"}


def retrieve(question):
    scores=(index @ vectorizer.transform([question]).T).toarray().ravel()
    best=int(scores.argmax())
    row=examples[best][1]
    if scores[best]<.37 or not re.search(topics[row["id"]],question,re.I):
        return None
    if re.search(r"repair cost|repair price|मरम्मत का खर्च|warranty|parts cost|after dispatch",question,re.I):
        return None
    return row


def ground(question):
    hindi=bool(re.search("[ऀ-ॿ]",question))
    row=retrieve(question)
    if not row:
        return dict(action="review",source="FAQ unavailable",fact=(
            "यह जानकारी उपलब्ध नहीं है। हमारी टीम मदद करेगी।" if hindi else
            "I don't have that information. A person will follow up."))
    return dict(action="answered",source=row["id"],fact=row["hi" if hindi else "en"])


template=PromptTemplate.from_template("{fact} [{source}]")


def render(record):
    return record["action"],template.invoke(record).to_string()


chain=RunnableLambda(ground) | RunnableLambda(render)


def answer(question):
    return chain.invoke(question)
