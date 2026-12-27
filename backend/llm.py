"""Create the LangChain chat model named in VISIT_MODEL. "local" needs no key."""

import logging
import os

import backend.config  # noqa: F401  Loads .env before the settings are read.

log = logging.getLogger("visitdesk")
MODEL = os.getenv("VISIT_MODEL", "local")


def chat_model(name=MODEL):
    if name == "local":
        return None
    if name.startswith("gemini"):
        if not (os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")):
            raise RuntimeError("Set GOOGLE_API_KEY in .env, or use VISIT_MODEL=local")
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(model=name, timeout=25, max_retries=1)
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(model=name, temperature=0, timeout=25, max_retries=1)


def ask(chain, data):
    """Return None if the provider fails, so a call can continue on local rules."""
    try:
        return chain.invoke(data)
    except Exception as exc:  # noqa: BLE001  Providers raise different types for quota, network and bad JSON.
        log.warning("Model call failed (%s). Using local rules.", type(exc).__name__)
        return None
