"""RAG over a bilingual FAQ and price list. No matching entry means a person answers."""

import json
import re

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
from langchain_core.retrievers import BaseRetriever
from langchain_core.runnables import RunnableLambda
from sklearn.feature_extraction.text import TfidfVectorizer

from backend.config import BACKEND
from backend.llm import ask, chat_model

faq = json.loads((BACKEND / "faq.json").read_text(encoding="utf8"))
examples = [(q, row) for row in faq for q in row["questions"]]
vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
index = vectorizer.fit_transform([q for q, _ in examples])
topics = {
    "P1": r"inspection|visit (fee|charge|ka)|जांच|जाँच|विजिट",
    "P2": r"cancel|रद्द|कैंसल",
    "H1": r"hours|slots|बजे|समय|स्लॉट|baje",
    "S1": r"\bac\b|एसी",
    "S2": r"wash|वॉशिंग",
    "A1": r"appliances|उपकरण",
    "T1": r"how long|कितनी देर",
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


class FaqRetriever(BaseRetriever):
    """Expose the lookup as a LangChain retriever, so LangSmith shows the source used."""

    def _get_relevant_documents(self, query, *, run_manager):
        row = retrieve(query)
        if not row:
            return []
        fact = row["hi" if re.search("[ऀ-ॿ]", query) else "en"]
        return [Document(page_content=fact, metadata={"id": row["id"]})]


retriever = FaqRetriever()
chat = chat_model()
writer = (
    ChatPromptTemplate.from_messages(
        [
            (
                "system",
                (
                    "You answer a customer of an appliance repair service. Use only this approved "
                    "fact: {fact} Reply in the language of the question, in at most two short "
                    "sentences. Keep every price, time and condition. Add nothing else."
                ),
            ),
            ("human", "{question}"),
        ]
    )
    | chat
    | StrOutputParser()
    if chat
    else None
)


def numbers(text):
    return sorted(set(re.findall(r"\d+", text)))


def write(question, fact):
    """Let the model phrase the fact. Reject the wording if any number changed."""
    text = ask(writer, {"fact": fact, "question": question}) if writer else None
    return text.strip() if text and numbers(text) == numbers(fact) else fact


def ground(question):
    found = retriever.invoke(question)
    if not found:
        return {
            "action": "review",
            "source": "FAQ unavailable",
            "fact": (
                "यह जानकारी उपलब्ध नहीं है। हमारी टीम मदद करेगी।"
                if re.search("[ऀ-ॿ]", question)
                else "I don't have that information. A person will follow up."
            ),
        }
    fact = write(question, found[0].page_content)
    return {"action": "answered", "source": found[0].metadata["id"], "fact": fact}


template = PromptTemplate.from_template("{fact} [{source}]")


def render(record):
    return record["action"], template.invoke(record).to_string()


chain = RunnableLambda(ground) | RunnableLambda(render)


def answer(question):
    return chain.invoke(question)
