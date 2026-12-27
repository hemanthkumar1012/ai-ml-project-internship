"""Retrieve a bilingual policy and generate only from its approved answer field."""

import json
import re

from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda
from sklearn.feature_extraction.text import TfidfVectorizer

from backend.config import BACKEND

faq = json.loads((BACKEND / "faq.json").read_text(encoding="utf8"))
examples = [(q, row) for row in faq for q in row["questions"]]
vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
index = vectorizer.fit_transform([q for q, _ in examples])
topics = {
    "P1": r"inspection|visit (fee|charge|ka)|जांच|जाँच|विजिट",
    "P2": r"cancel|रद्द|कैंसल",
    "H1": r"hours|slots|बजे|समय|स्लॉट|baje",
}


def words(text):
    return set(re.findall(r"[a-z0-9]+|[\u0900-\u097f]+", text.casefold().replace("।", " ")))


# Retrieval finds a likely topic. Verify that the policy covers the whole question.
# Unseen qualifiers carry meaning, so hand off instead of guessing.
fillers = words(
    "please tell me you your do is are does how what the a an for much "
    "का की है हैं आप होगा होगी मुझे बताएं कितना क्या ka ki hai"
)
terms = {row["id"]: words(" ".join(row["questions"])) | fillers for row in faq}
terms["P1"].update(words("charge cost fee charges fees price checking शुल्क kitni"))
terms["P2"].update(words("charge fee cost charges price"))


def retrieve(question):
    scores = (index @ vectorizer.transform([question]).T).toarray().ravel()
    best = int(scores.argmax())
    row = examples[best][1]
    if scores[best] < 0.37 or not re.search(topics[row["id"]], question, re.IGNORECASE):
        return None
    if words(question) - terms[row["id"]]:
        return None
    return row


def ground(question):
    hindi = bool(re.search("[ऀ-ॿ]", question))
    row = retrieve(question)
    if not row:
        return {
            "action": "review",
            "source": "FAQ unavailable",
            "fact": (
                "यह जानकारी उपलब्ध नहीं है। हमारी टीम मदद करेगी।"
                if hindi
                else "I don't have that information. A person will follow up."
            ),
        }
    return {"action": "answered", "source": row["id"], "fact": row["hi" if hindi else "en"]}


template = PromptTemplate.from_template("{fact} [{source}]")


def render(record):
    return record["action"], template.invoke(record).to_string()


chain = RunnableLambda(ground) | RunnableLambda(render)


def answer(question):
    return chain.invoke(question)
